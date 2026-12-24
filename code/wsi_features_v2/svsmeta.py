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
