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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svsmeta import slide_mpp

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
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", required=True)
    ap.add_argument("--ids", required=True, help="text file, one 15-char patient key per line")
    ap.add_argument("--out", default="wsi_v2_out")
    ap.add_argument("--tiles", type=int, default=40)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    ids = [l.strip() for l in open(a.ids) if l.strip()]
    run(a.cohort, ids, a.out, a.tiles, a.workers, a.limit or None)
