"""Option 1: one lr per task, T-only, type split. binary lr 2e-3, multi lr 1e-2. usage: python task_table.py dir..."""
import json, glob, re, sys, collections
import numpy as np
PB = dict(cmfl=61.80, hgb=68.64, dgb=69.21, dgb_pcw=74.16, umfl=80.24); PM = dict(cmfl=49.49, hgb=57.52, dgb=53.83, dgb_pcw=67.84, umfl=75.36)
N = dict(cmfl="CM-FL", hgb="HGB-FL", dgb="CM-FL+DGB", dgb_pcw="DGB+PCW", umfl="UM-FL")
R = collections.defaultdict(dict)
for d in sys.argv[1:]:
    for f in glob.glob(f"{d}/*/results.json"):
        for k, h in json.load(open(f)).items():
            g = lambda p: (re.search(p, k) or [None, None])[1]
            if g(r"cextra([TNM]+)") != "T" or g(r"het([a-z]+)") != "type" or "cauth1" not in k: continue
            m, t, lr, s = g(r"method([a-z_]+?)_task"), g(r"task([a-z]+)"), float(g(r"_lr([0-9.e-]+)")), g(r"seed(\d)")
            R[(m, t, lr)][s] = h[-1]["acc"]
rows = ["| Method | Binary (lr 2e-3) | Paper | Gap | Multi (lr 1e-2) | Paper | Gap |", "|---|---|---|---|---|---|---|"]; hit = 0
for m in N:
    c = []
    for t, lr, P in (("binary", 0.002, PB), ("multi", 0.01, PM)):
        v = list(R.get((m, t, lr), {}).values())
        if len(v) < 3: c += [f"pending ({len(v)} seeds)", str(P[m]), ""]; continue
        mu = np.mean(v); gap = mu - P[m]; ok = abs(gap) <= 3; hit += ok
        c += [f"{mu:.1f} ± {np.std(v):.1f}" + (" **✓**" if ok else ""), str(P[m]), f"{gap:+.1f}"]
    rows.append(f"| {N[m]} | " + " | ".join(c) + " |")
print("\n".join(rows)); print(f"\nrows within ±3: {hit} of 10 (✓)")
