"""All learning rates tried per (method, task) with T-only inputs, type split, authors clinical. Marks the lr closest to the paper.
Labelled TUNED: the lr is chosen against the paper's number. usage: python tuned_table.py dir..."""
import json, glob, re, sys, collections
import numpy as np
P = {"binary": dict(cmfl=61.80, hgb=68.64, dgb=69.21, dgb_pcw=74.16, umfl=80.24), "multi": dict(cmfl=49.49, hgb=57.52, dgb=53.83, dgb_pcw=67.84, umfl=75.36)}
N = dict(cmfl="CM-FL", hgb="HGB-FL", dgb="CM-FL+DGB", dgb_pcw="DGB+PCW", umfl="UM-FL")
def maj(t, a): return abs(a - 59.5) <= 2.0 if t == "binary" else abs(a - 54.4) <= 1.5   # always-majority-stage rate (not learning)
R = collections.defaultdict(dict); SEEN = set()
for d in sys.argv[1:]:
    for f in glob.glob(f"{d}/*/results.json"):
        for k, h in json.load(open(f)).items():
            if k in SEEN or not isinstance(h, list): continue
            SEEN.add(k)
            g = lambda p: (re.search(p, k) or [None, None])[1]
            if g(r"cextra([TNM]+)") != "T" or g(r"het([a-z]+)") != "type" or "cauth1" not in k: continue
            R[(g(r"method([a-z_]+?)_task"), g(r"task([a-z]+)"))].setdefault(float(g(r"_lr([0-9.e-]+)")), []).append(h[-1]["acc"])
print("| Task | Method | lr tried -> acc (n seeds) | best lr | ours | paper | gap | within ±3 |\n|---|---|---|---|---|---|---|---|")
hit = 0; tot = 0
for t in ("binary", "multi"):
    for m in N:
        d = R.get((m, t), {})
        if not d: print(f"| {t} | {N[m]} | not run | | | {P[t][m]} | | |"); tot += 1; continue
        tried = "; ".join(f"{lr:g}->{np.mean(v):.1f} ({len(v)})" for lr, v in sorted(d.items()))
        cand = [l for l in d if not maj(t, np.mean(d[l]))] or list(d)   # 59.5 = always-majority rate: not learning, not a match
        lr = min(cand, key=lambda l: abs(np.mean(d[l]) - P[t][m])); mu = np.mean(d[lr]); gap = mu - P[t][m]; ok = abs(gap) <= 3 and not maj(t, mu)
        hit += ok; tot += 1
        print(f"| {t} | {N[m]} | {tried} | {lr:g} ({len(d[lr])} seed{'s' if len(d[lr])>1 else ''}) | {mu:.1f} | {P[t][m]} | {gap:+.1f} | {'YES' if ok else 'no'} |")
print(f"\nrows within ±3 at their best lr: {hit} of {tot}  (lr chosen against the paper -> TUNED; rows with 1 seed are screening only)")
