"""Group every run in the result dirs by its TRUE config (not the folder name). usage: python final_tables.py night_out fin_out ..."""
import json, glob, sys, re, collections
import numpy as np
P7 = {"binary": dict(cmfl=61.80, hgb=68.64, dgb=69.21, dgb_pcw=74.16, umfl=80.24), "multi": dict(cmfl=49.49, hgb=57.52, dgb=53.83, dgb_pcw=67.84, umfl=75.36)}
G = collections.defaultdict(list); SEEN = set()
for d in sys.argv[1:]:
    for f in glob.glob(f"{d}/*/results.json"):
        for k, h in json.load(open(f)).items():
            if k in SEEN: continue
            SEEN.add(k)
            c = dict(re.findall(r"_?([a-z]+?)([-0-9.e]+|[A-Za-z]+)(?=_|$)", k)) if False else None
            g = lambda p: (re.search(p, k) or [None, None])[1]
            key = (g(r"method([a-z_]+?)_task"), g(r"task([a-z]+)"), g(r"_lr([0-9.e-]+)"), ("+"+g(r"cextra([TNM]+)") if g(r"cextra([TNM]+)") else "no-TNM"), "authors-clin" if "cauth1" in k else "18col", g(r"het([a-z]+)"))
            G[key].append({e["round"]: e["acc"] for e in h})
print("| method | task | lr | inputs | het | n seeds | r50 | r100 | r300 | r600 | paper r600 | gap |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
for k in sorted(G, key=lambda x: tuple(str(i) for i in (x[3], x[2], x[5], x[1], x[0]))):
    m, t, lr, tnm, cl, het = k; runs = G[k]
    r = {x: np.mean([h[x] for h in runs if x in h]) for x in (50, 100, 300, 600)}
    pap = P7.get(t, {}).get(m); sd = np.std([h[600] for h in runs]) if len(runs) > 1 else 0
    print(f"| {m} | {t} | {lr} | {tnm}, {cl} | {het} | {len(runs)} | {r[50]:.1f} | {r[100]:.1f} | {r[300]:.1f} | {r[600]:.1f}±{sd:.1f} | {pap} | {'' if pap is None else f'{r[600]-pap:+.1f}'} |")
