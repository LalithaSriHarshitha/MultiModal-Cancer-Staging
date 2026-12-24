"""Read the Aperio MPP / AppMag of a GDC .svs via HTTP range requests (TIFF header -> IFD0 -> ImageDescription)."""
import re, struct, urllib.request

GDC_DATA = "https://api.gdc.cancer.gov/data/{fid}"


def _range(fid, a, b, timeout=40):
    req = urllib.request.Request(GDC_DATA.format(fid=fid), headers={"User-Agent": "Mozilla/5.0", "Range": f"bytes={a}-{b}"})
    return urllib.request.urlopen(req, timeout=timeout).read()


def slide_mpp(fid):
    """Return (mpp_um_per_px, appmag) of the full-resolution level, or (None, None)."""
    h = _range(fid, 0, 15)
    bo = "<" if h[:2] == b"II" else ">"
    magic = struct.unpack(bo + "H", h[2:4])[0]
    if magic == 42:                                   # classic TIFF
        off = struct.unpack(bo + "I", h[4:8])[0]
        n = struct.unpack(bo + "H", _range(fid, off, off + 1))[0]
        ent = _range(fid, off + 2, off + 1 + 12 * n)
        for i in range(n):
            tag, typ, cnt, val = struct.unpack(bo + "HHII", ent[12 * i:12 * i + 12])
            if tag == 270 and typ == 2:
                txt = (ent[12 * i + 8:12 * i + 8 + cnt] if cnt <= 4 else _range(fid, val, val + cnt - 1)).decode("latin1")
                break
        else:
            return None, None
    elif magic == 43:                                 # BigTIFF
        off = struct.unpack(bo + "Q", h[8:16])[0]
        n = struct.unpack(bo + "Q", _range(fid, off, off + 7))[0]
        ent = _range(fid, off + 8, off + 7 + 20 * n)
        for i in range(n):
            tag, typ, cnt, val = struct.unpack(bo + "HHQQ", ent[20 * i:20 * i + 20])
            if tag == 270 and typ == 2:
                txt = _range(fid, val, val + cnt - 1).decode("latin1")
                break
        else:
            return None, None
    else:
        return None, None
    m = re.search(r"MPP\s*=\s*([0-9.]+)", txt); a = re.search(r"AppMag\s*=\s*([0-9.]+)", txt)
    return (float(m.group(1)) if m else None), (float(a.group(1)) if a else None)

"""WSI feature extractor v2: 150 slide-level features (paper Sec. V-B) from TCGA diagnostic slides via the GDC tile API.

Fixes over the team's v1 script (kaggle_extract_wsi_gdc.py):
  * constant physical resolution (TARGET_MPP um/px): the slide's MPP is read from the SVS header and the DeepZoom
    level is chosen per slide.  v1 always used level 16, i.e. 0.25 / 0.5 / 1.0 um/px depending on slide size
    (mean nucleus area correlated -0.52 with the DeepZoom depth).
  * many randomly chosen tissue tiles per slide (default 40) instead of the 8 darkest ones.
  * hematoxylin channel (colour deconvolution) + watershed split of touching nuclei.
  * features in micrometres; histograms on FIXED edges (comparable across slides), not per-slide min/max.
Layout is the paper's / v1's: for each of 10 cell-level features: a 10-bin normalised histogram followed by
mean, std, skewness, kurtosis, entropy  -> 10 x 15 = 150.
"""
import argparse, io, json, math, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, stats
from scipy.spatial import Delaunay
from skimage.color import rgb2hed
from skimage.feature import peak_local_max
from skimage.filters import gaussian, threshold_otsu
from skimage.measure import regionprops
from skimage.morphology import remove_small_objects
from skimage.segmentation import watershed


GDC_FILES = "https://api.gdc.cancer.gov/files"
GDC_TILE = "https://portal.gdc.cancer.gov/auth/api/v0/tile/{fid}"
TARGET_MPP = 0.5          # um per pixel at which nuclei are analysed (20x equivalent)
TILE = 512
# fixed histogram edges per cell-level feature (micrometre units); values are clipped into the range
EDGES = [(0, 300), (0, 40), (0, 25), (1, 4), (0, 40), (0, 80), (0, 25), (0, 255), (0, 255), (0, 255)]
FEATS = ["area", "major", "minor", "ratio", "nn_mean", "nn_max", "nn_min", "R", "G", "B"]


def _get(url, timeout=30, tries=4):
    last = None
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=timeout).read()
        except Exception as e:
            last = e; time.sleep(0.6 * (k + 1))
    raise last


def query_slides(cohort):
    """{patient_key_15: file_id} preferring diagnostic (DX) slides, primary tumour only."""
    f = {"op": "and", "content": [
        {"op": "in", "content": {"field": "cases.project.project_id", "value": [f"TCGA-{cohort.upper()}"]}},
        {"op": "in", "content": {"field": "files.data_type", "value": ["Slide Image"]}},
        {"op": "in", "content": {"field": "files.access", "value": ["open"]}}]}
    raw = _get(f"{GDC_FILES}?" + urllib.parse.urlencode({"filters": json.dumps(f), "fields": "file_id,file_name", "size": "5000"}), 90)
    out = {}
    for h in json.loads(raw)["data"]["hits"]:
        fn = h["file_name"]
        p = fn.upper().split("-")
        if not fn.lower().endswith(".svs") or len(p) < 4 or not p[3].startswith("01"):
            continue
        key = f"{p[0]}-{p[1]}-{p[2]}-01"
        dx = "DX" in fn.upper()
        if key not in out or dx:
            out[key] = (h["file_id"], dx)
    return out


def tile_rgb(fid, level, tx, ty):
    try:
        data = _get(f"{GDC_TILE.format(fid=fid)}?level={level}&x={tx}&y={ty}", timeout=25, tries=3)
        return np.asarray(Image.open(io.BytesIO(data)).convert("RGB"), dtype=np.uint8)
    except Exception:
        return None


def segment(rgb, mpp):
    """Nuclei mask + labels from the hematoxylin channel; returns label image."""
    gray = rgb.mean(2)
    tissue = gray < 215
    if tissue.mean() < 0.25:
        return None
    hed = rgb2hed(rgb)[..., 0]
    h = gaussian(hed, sigma=1.0)
    th = threshold_otsu(h[tissue]) if tissue.sum() > 200 else h.mean()
    bw = (h > th) & tissue
    bw = ndimage.binary_opening(bw, structure=np.ones((3, 3), bool))
    bw = ndimage.binary_fill_holes(bw)
    min_px = int(round(12.0 / (mpp * mpp)))               # >= 12 um^2
    bw = remove_small_objects(bw, min_size=min_px)
    if not bw.any():
        return None
    dist = ndimage.distance_transform_edt(bw)
    pk = peak_local_max(gaussian(dist, 1.0), min_distance=max(3, int(round(3.0 / mpp))), labels=ndimage.label(bw)[0], exclude_border=False)
    markers = np.zeros(bw.shape, np.int32)
    for i, (r, c) in enumerate(pk, 1):
        markers[r, c] = i
    return watershed(-dist, markers, mask=bw)


def cell_features(rgb, mpp):
    lab = segment(rgb, mpp)
    if lab is None:
        return None
    rows, cents = [], []
    max_px = 450.0 / (mpp * mpp)                          # <= 450 um^2
    min_px = 12.0 / (mpp * mpp)
    for rp in regionprops(lab):
        a = rp.area
        if a < min_px or a > max_px:
            continue
        minor = max(rp.minor_axis_length, 1e-3)
        cc = rp.coords
        px = rgb[cc[:, 0], cc[:, 1]]
        rows.append([a * mpp * mpp, rp.major_axis_length * mpp, minor * mpp, rp.major_axis_length / minor, 0, 0, 0,
                     px[:, 0].mean(), px[:, 1].mean(), px[:, 2].mean()])
        cents.append(rp.centroid)
    if len(rows) < 8:
        return None
    arr = np.asarray(rows, np.float64); pts = np.asarray(cents, np.float64)
    adj = [[] for _ in range(len(pts))]
    try:
        for s in Delaunay(pts).simplices:
            for a, b in ((0, 1), (1, 2), (0, 2)):
                u, v = int(s[a]), int(s[b]); d = float(np.linalg.norm(pts[u] - pts[v])) * mpp
                adj[u].append(d); adj[v].append(d)
        for i, l in enumerate(adj):
            if l:
                arr[i, 4], arr[i, 5], arr[i, 6] = np.mean(l), np.max(l), np.min(l)
    except Exception:
        return None
    return arr


def slide_vector(cells):
    """cells: (N,10) -> 150-vector (per feature: 10-bin fixed-edge histogram fractions + mean,std,skew,kurt,entropy)."""
    out = []
    for j, (lo, hi) in enumerate(EDGES):
        x = np.clip(cells[:, j], lo, hi)
        hist, _ = np.histogram(x, bins=10, range=(lo, hi))
        p = hist / max(hist.sum(), 1)
        ent = float(-(p[p > 0] * np.log(p[p > 0])).sum())
        v = cells[:, j]
        out += list(p) + [float(v.mean()), float(v.std()), float(stats.skew(v)), float(stats.kurtosis(v)), ent]
    return np.asarray(out, np.float32)


def extract_slide(fid, n_tiles=40, seed=0):
    mpp0, mag = None, None
    for _ in range(4):
        try:
            mpp0, mag = slide_mpp(fid)
            break
        except Exception:
            time.sleep(1.0)
    if mpp0 is None:
        mpp0 = 0.25                                         # TCGA diagnostic default (40x) when the header is unreadable
    meta = json.loads(_get(f"https://portal.gdc.cancer.gov/auth/api/v0/tile/metadata/{fid}"))
    W, H = int(meta["Width"]), int(meta["Height"])
    maxL = math.ceil(math.log2(max(W, H)))
    ds = max(0, int(round(math.log2(TARGET_MPP / mpp0))))   # extra downsampling factor 2^ds
    lvl = maxL - ds
    mpp = mpp0 * (2 ** ds)
    # overview (whole slide in <= 512 px)
    ov_l = maxL - int(math.ceil(math.log2(max(W, H) / TILE)))
    ov = tile_rgb(fid, ov_l, 0, 0)
    if ov is None:
        raise RuntimeError("no overview")
    scale = 2 ** (lvl - ov_l)                                # target px per overview px
    wl, hl = math.ceil(W / 2 ** (maxL - lvl)), math.ceil(H / 2 ** (maxL - lvl))
    nx, ny = wl // TILE, hl // TILE                          # only full tiles
    fp = max(1, int(round(TILE / scale)))                    # footprint of a tile in overview px
    gray = ov.mean(2)
    cand = []
    for ty in range(ny):
        for tx in range(nx):
            y0, x0 = int(ty * TILE / scale), int(tx * TILE / scale)
            patch = gray[y0:y0 + fp, x0:x0 + fp]
            if patch.size and float((patch < 215).mean()) > 0.6:
                cand.append((tx, ty))
    if not cand:
        raise RuntimeError("no tissue tiles")
    rng = np.random.RandomState(abs(hash(fid)) % (2 ** 31) + seed)
    order = rng.permutation(len(cand))
    cells, used, tried = [], 0, 0
    for k in order:
        if used >= n_tiles or tried >= n_tiles * 3:
            break
        tried += 1
        rgb = tile_rgb(fid, lvl, *cand[k])
        if rgb is None or rgb.shape[0] < TILE or rgb.shape[1] < TILE:
            continue
        c = cell_features(rgb, mpp)
        if c is not None:
            cells.append(c); used += 1
    if used < 3:
        raise RuntimeError(f"only {used} usable tiles")
    allc = np.concatenate(cells)
    return slide_vector(allc), dict(mpp=mpp0, lvl_mpp=mpp, tiles=used, nuclei=len(allc), maxL=maxL)


def run(cohort, ids, out_dir, n_tiles, workers, limit=None, log=print):
    slides = query_slides(cohort)
    todo = [(p, slides[p][0]) for p in ids if p in slides]
    if limit:
        todo = todo[:limit]
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{cohort}_wsi_v2.npz"
    done = {}
    if path.exists():
        z = np.load(path, allow_pickle=True)
        done = {str(p): (f, m) for p, f, m in zip(z["patient_ids"], z["features"], z["info"])}
    todo = [(p, f) for p, f in todo if p not in done]
    log(f"[{cohort}] slides to do {len(todo)} (already {len(done)})")
    t0 = time.time(); n = 0

    def save():
        pids = sorted(done)
        np.savez(path, patient_ids=np.asarray(pids), features=np.stack([done[p][0] for p in pids]),
                 info=np.asarray([done[p][1] for p in pids], dtype=object))

    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(extract_slide, f, n_tiles): p for p, f in todo}
        for fu in as_completed(futs):
            p = futs[fu]; n += 1
            try:
                done[p] = fu.result()
            except Exception as e:
                log(f"[{cohort}] skip {p}: {str(e)[:80]}")
            if n % 25 == 0:
                save(); log(f"[{cohort}] {n}/{len(todo)}  {time.time()-t0:.0f}s  kept {len(done)}")
    save(); log(f"[{cohort}] saved {path} ({len(done)} patients)")




if __name__ == "__main__":
    import sys
    sys.argv = ["x"]
    IDS = ["TCGA-AN-A0FN-01", "TCGA-BH-A0B0-01", "TCGA-AR-A1AX-01", "TCGA-E2-A15F-01", "TCGA-AC-A8OP-01", "TCGA-A2-A0EO-01", "TCGA-B6-A0I2-01", "TCGA-E2-A14Z-01", "TCGA-EW-A1J6-01", "TCGA-AR-A24S-01", "TCGA-C8-A3M8-01", "TCGA-B6-A402-01", "TCGA-E2-A152-01", "TCGA-E2-A1IJ-01", "TCGA-BH-A0B8-01", "TCGA-LL-A440-01", "TCGA-AO-A0J4-01", "TCGA-E2-A1II-01", "TCGA-AR-A2LR-01", "TCGA-E9-A1R4-01", "TCGA-GM-A2DO-01", "TCGA-A2-A0EP-01", "TCGA-GM-A2D9-01", "TCGA-BH-A0BL-01", "TCGA-E2-A15C-01", "TCGA-OL-A5RX-01", "TCGA-BH-A201-01", "TCGA-BH-A0BQ-01", "TCGA-BH-A18G-01", "TCGA-D8-A1JP-01", "TCGA-A2-A259-01", "TCGA-A7-A0DC-01", "TCGA-E9-A22B-01", "TCGA-D8-A1XA-01", "TCGA-A7-A3J1-01", "TCGA-BH-A0HW-01", "TCGA-D8-A27M-01", "TCGA-D8-A27P-01", "TCGA-D8-A1J9-01", "TCGA-AN-A0FS-01", "TCGA-E2-A154-01", "TCGA-EW-A1PF-01", "TCGA-D8-A1JU-01", "TCGA-A7-A0CD-01", "TCGA-BH-A0BP-01", "TCGA-AO-A03U-01", "TCGA-BH-A0H3-01", "TCGA-BH-A0BO-01", "TCGA-A2-A04Q-01", "TCGA-GM-A2DI-01", "TCGA-AR-A2LE-01", "TCGA-BH-A0DO-01", "TCGA-A2-A0EU-01", "TCGA-OL-A6VR-01", "TCGA-E9-A1R5-01", "TCGA-LL-A73Y-01", "TCGA-GM-A2DK-01", "TCGA-BH-A0BR-01", "TCGA-E2-A570-01", "TCGA-BH-A8FZ-01", "TCGA-GM-A2DH-01", "TCGA-D8-A1JS-01", "TCGA-E9-A229-01", "TCGA-BH-A0H6-01", "TCGA-S3-AA14-01", "TCGA-E2-A1IN-01", "TCGA-B6-A1KI-01", "TCGA-D8-A1JH-01", "TCGA-BH-A0BW-01", "TCGA-D8-A1XM-01", "TCGA-D8-A27E-01", "TCGA-BH-A0EB-01", "TCGA-B6-A0X0-01", "TCGA-B6-A0RU-01", "TCGA-A2-A0T3-01", "TCGA-E2-A1LH-01", "TCGA-E2-A156-01", "TCGA-A7-A26F-01", "TCGA-A2-A0YI-01", "TCGA-BH-A0HN-01", "TCGA-B6-A40B-01", "TCGA-BH-A0HF-01", "TCGA-A2-A04R-01", "TCGA-Z7-A8R6-01", "TCGA-BH-A42V-01", "TCGA-A2-A0EM-01", "TCGA-BH-A0E6-01", "TCGA-E2-A1IO-01", "TCGA-BH-A18H-01", "TCGA-E2-A14U-01", "TCGA-A2-A0SX-01", "TCGA-E2-A15J-01", "TCGA-A2-A0YF-01", "TCGA-EW-A1IY-01", "TCGA-D8-A13Y-01", "TCGA-E9-A247-01", "TCGA-B6-A0IP-01", "TCGA-A2-A0EV-01", "TCGA-E2-A1IU-01", "TCGA-BH-A0B9-01", "TCGA-BH-A6R9-01", "TCGA-E9-A248-01", "TCGA-EW-A1P6-01", "TCGA-E2-A1LI-01", "TCGA-AR-A0TS-01", "TCGA-A7-A3RF-01", "TCGA-E2-A15L-01", "TCGA-PL-A8LY-01", "TCGA-B6-A0RG-01", "TCGA-BH-A0BT-01", "TCGA-AR-A24Q-01", "TCGA-BH-A0DK-01", "TCGA-AR-A1AN-01", "TCGA-A2-A3KC-01", "TCGA-BH-A0E7-01", "TCGA-E9-A22G-01", "TCGA-XX-A89A-01", "TCGA-AO-A0JI-01", "TCGA-GM-A2DN-01", "TCGA-E9-A1RB-01", "TCGA-E2-A14V-01", "TCGA-AO-A12F-01", "TCGA-BH-A0BF-01", "TCGA-BH-A0DH-01", "TCGA-EW-A1PH-01", "TCGA-E2-A15R-01", "TCGA-AR-A0U1-01", "TCGA-E2-A1IL-01", "TCGA-AR-A24W-01", "TCGA-A2-A0EN-01", "TCGA-A2-A0D0-01", "TCGA-E2-A1AZ-01", "TCGA-E2-A15H-01", "TCGA-OL-A5RW-01", "TCGA-BH-A0HQ-01", "TCGA-BH-A0DG-01", "TCGA-W8-A86G-01", "TCGA-AR-A5QM-01", "TCGA-D8-A1X9-01", "TCGA-LL-A5YN-01", "TCGA-AR-A1AW-01", "TCGA-D8-A73U-01", "TCGA-D8-A140-01", "TCGA-B6-A0RQ-01", "TCGA-LL-A50Y-01", "TCGA-A2-A3XT-01", "TCGA-A2-A3Y0-01", "TCGA-EW-A3E8-01", "TCGA-MS-A51U-01", "TCGA-A2-A3XW-01", "TCGA-A2-A0CY-01", "TCGA-LL-A6FP-01", "TCGA-E9-A2JT-01", "TCGA-BH-A0AU-01", "TCGA-A2-A0CV-01", "TCGA-EW-A1OY-01", "TCGA-AR-A0TY-01", "TCGA-S3-A6ZG-01", "TCGA-D8-A1XW-01", "TCGA-E9-A1NI-01", "TCGA-D8-A1JL-01", "TCGA-OL-A66I-01", "TCGA-OL-A5D8-01", "TCGA-EW-A6SD-01", "TCGA-E2-A574-01", "TCGA-E9-A295-01", "TCGA-D8-A1JJ-01", "TCGA-A7-A0D9-01", "TCGA-A7-A6VW-01", "TCGA-BH-A0B1-01", "TCGA-E2-A1IE-01", "TCGA-D8-A146-01", "TCGA-3C-AALJ-01", "TCGA-AO-A1KT-01", "TCGA-AN-A0FV-01", "TCGA-E2-A10B-01", "TCGA-A2-A25B-01", "TCGA-AC-A2FG-01", "TCGA-E2-A1LG-01", "TCGA-A2-A04Y-01", "TCGA-EW-A1IX-01", "TCGA-D8-A1XL-01", "TCGA-AN-A0AR-01", "TCGA-A2-A0D2-01", "TCGA-A7-A4SC-01", "TCGA-BH-A0W3-01", "TCGA-AR-A1AO-01", "TCGA-AC-A3W5-01", "TCGA-BH-A0B3-01", "TCGA-D8-A27K-01", "TCGA-EW-A6SC-01", "TCGA-D8-A27V-01", "TCGA-BH-A0DT-01", "TCGA-A7-A26H-01", "TCGA-B6-A0IG-01", "TCGA-GM-A5PX-01", "TCGA-D8-A1Y2-01", "TCGA-A2-A0YE-01", "TCGA-E2-A1B6-01", "TCGA-BH-A0GY-01", "TCGA-D8-A1JN-01", "TCGA-B6-A409-01", "TCGA-AN-A0FW-01", "TCGA-E9-A1RG-01", "TCGA-AR-A24M-01", "TCGA-A7-A2KD-01", "TCGA-BH-A0E0-01", "TCGA-A7-A26E-01", "TCGA-C8-A3M7-01", "TCGA-AR-A251-01", "TCGA-AC-A2FE-01", "TCGA-C8-A12W-01", "TCGA-EW-A1P8-01", "TCGA-D8-A1XZ-01", "TCGA-B6-A0IQ-01", "TCGA-GM-A3XN-01", "TCGA-AN-A0AL-01", "TCGA-E2-A1LK-01", "TCGA-D8-A3Z5-01", "TCGA-B6-A0RO-01", "TCGA-AR-A24O-01", "TCGA-BH-A0BC-01", "TCGA-E2-A572-01", "TCGA-AO-A0JG-01", "TCGA-E9-A1RC-01", "TCGA-EW-A424-01", "TCGA-S3-AA12-01", "TCGA-D8-A1Y3-01", "TCGA-AQ-A1H3-01", "TCGA-E9-A1N3-01", "TCGA-AR-A2LJ-01", "TCGA-OL-A5RV-01", "TCGA-B6-A1KN-01", "TCGA-A2-A0YG-01", "TCGA-E9-A226-01", "TCGA-C8-A8HR-01", "TCGA-EW-A1IZ-01", "TCGA-E9-A1N4-01", "TCGA-AC-A3BB-01", "TCGA-AR-A1AL-01", "TCGA-E2-A1B0-01", "TCGA-AR-A254-01", "TCGA-AN-A0XR-01", "TCGA-E9-A1R2-01", "TCGA-BH-A0DS-01", "TCGA-AO-A0J9-01", "TCGA-A2-A0YL-01", "TCGA-E2-A2P5-01", "TCGA-AO-A0JD-01", "TCGA-EW-A1PB-01", "TCGA-AC-A2QJ-01", "TCGA-PE-A5DC-01", "TCGA-AR-A0TT-01", "TCGA-AN-A0XN-01", "TCGA-A7-A426-01", "TCGA-A7-A13F-01", "TCGA-B6-A0WY-01", "TCGA-AR-A5QN-01", "TCGA-E9-A1RF-01", "TCGA-A2-A0ET-01", "TCGA-D8-A27T-01", "TCGA-A2-A1FX-01", "TCGA-D8-A27I-01", "TCGA-D8-A1XJ-01", "TCGA-AR-A0TW-01", "TCGA-D8-A1JC-01", "TCGA-AO-A0JB-01", "TCGA-A2-A25D-01", "TCGA-D8-A1X8-01", "TCGA-AR-A0TZ-01", "TCGA-E2-A1LE-01", "TCGA-AO-A0JA-01", "TCGA-A2-A1G6-01", "TCGA-AQ-A7U7-01", "TCGA-AO-A0JL-01", "TCGA-A2-A0CL-01", "TCGA-AR-A1AM-01", "TCGA-E2-A1LL-01", "TCGA-GI-A2C8-01", "TCGA-AN-A0XV-01", "TCGA-A2-A0T1-01", "TCGA-BH-A0E2-01", "TCGA-BH-A0DV-01", "TCGA-XX-A899-01", "TCGA-PL-A8LV-01", "TCGA-AR-A2LH-01", "TCGA-AC-A3EH-01", "TCGA-BH-A0B4-01", "TCGA-A2-A3KD-01", "TCGA-A2-A4S2-01", "TCGA-A7-A5ZX-01", "TCGA-AQ-A0Y5-01", "TCGA-EW-A2FR-01", "TCGA-D8-A1Y1-01", "TCGA-E9-A6HE-01", "TCGA-AC-A2FK-01", "TCGA-AR-A24T-01", "TCGA-B6-A0WX-01", "TCGA-B6-A0RV-01", "TCGA-AO-A0JE-01"]
    run("BRCA", IDS, "/kaggle/working/wsi_v2_pilot", n_tiles=30, workers=32)
