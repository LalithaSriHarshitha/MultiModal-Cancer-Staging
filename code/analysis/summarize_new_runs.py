"""Summarise every result in tbl8/out: per (het, layout, task, method, lr): seeds, round-600 values, mean, gap to the paper target, plateau flag.
usage: .venv/bin/python tbl8/summarize.py"""
import glob, json, re, collections, numpy as np
T8 = {"binary": dict(cmfl=62.84, hgb=69.15, dgb=71.13, dgb_pcw=76.31, umfl=81.26), "multi": dict(cmfl=48.53, hgb=63.56, dgb=57.26, dgb_pcw=69.92, umfl=75.10)}
T9 = {"binary": {"cmfl": [60.12, 60.56, 62.25], "dgb": [67.14, 68.23, 70.83], "dgb_pcw": [72.75, 73.21, 74.82]},
      "multi": {"cmfl": [46.59, 47.62, 48.85], "dgb": [54.27, 55.61, 58.25], "dgb_pcw": [66.43, 67.82, 69.17]}}
LAY = {"18uni": 0, "18bi": 1, "18tri": 2}
R = collections.defaultdict(dict); seen = set()
for f in sorted(glob.glob("tbl8/out/*/results.json")):
    for k, h in json.load(open(f)).items():
        if k in seen or not isinstance(h, list): continue
        seen.add(k)
        g = lambda p: (re.search(p, k) or [None, None])[1]
        key = (g(r"het([a-z]+)"), g(r"n_clients([0-9a-z]+)"), g(r"task([a-z]+)"), g(r"method(dgb_pcw|cmfl|hgb|dgb|umfl)"), float(g(r"_lr([0-9.e-]+)")))
        R[key][int(g(r"seed(\d+)"))] = (h[-1]["acc"], f.split("/")[2])
print(f"{'het':5s} {'layout':6s} {'task':6s} {'method':8s} {'lr':>8s}  seeds  r600 values              mean   target   gap   flag")
for key in sorted(R):
    het, lay, task, m, lr = key; v = [R[key][s][0] for s in sorted(R[key])]; mu = float(np.mean(v))
    tgt = T8[task][m] if het == "class" else T9[task][m][LAY[lay]]
    plateau = (task == "binary" and abs(mu - 59.5) <= 2.0) or (task == "multi" and abs(mu - 54.4) <= 1.5)
    flag = "PLATEAU" if plateau else ("close" if abs(mu - tgt) <= 3 else "")
    print(f"{het:5s} {lay:6s} {task:6s} {m:8s} {lr:8.5g}  {len(v)}      {', '.join(f'{x:.1f}' for x in v):22s} {mu:6.1f} {tgt:7.2f} {mu - tgt:+6.1f}  {flag}")
