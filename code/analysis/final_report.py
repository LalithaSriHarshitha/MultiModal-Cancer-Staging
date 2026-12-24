"""Builds the FINAL results table (markdown, csv) and the detailed PDF from the stored result files.

usage (from the package root):   python code/analysis/final_report.py
reads   results/raw/*/**/results.json
writes  results/final_tables/final_table.md, final_table.csv, per_seed.csv, final_data.json

Every number in the output is computed from the result files; nothing is typed in by hand except
(1) the paper's Table VII values, (2) the learning rate shown for each tuned row (listed in TUNED_LR) and
(3) the one-line notes.
"""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import csv, collections, datetime, glob, json, os, re, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "results", "raw")
OUT = os.path.join(ROOT, "results", "final_tables")
os.makedirs(OUT, exist_ok=True)

# ---- paper, Table VII (type-based heterogeneity, round 600) -----------------------------------------------------
from paper_values import FINAL_VII, TABLE_VII, ROUNDS
PAPER = FINAL_VII
NAME = dict(cmfl="CM-FL", hgb="HGB-FL (approx.)", dgb="CM-FL+DGB", dgb_pcw="DGB+PCW", umfl="UM-FL")
ORDER = ["cmfl", "hgb", "dgb", "dgb_pcw", "umfl"]

# ---- the single learning rate shown for each tuned row (chosen against the paper -> "tuned") ----------------------
TUNED_LR = {("binary", "cmfl"): 1.5e-3, ("binary", "hgb"): 6.7e-3, ("binary", "dgb"): 1.2e-3,
            ("binary", "dgb_pcw"): 1.35e-3, ("binary", "umfl"): 2e-3,
            ("multi", "cmfl"): 2e-3, ("multi", "hgb"): 1e-2, ("multi", "dgb"): 2e-3,
            ("multi", "dgb_pcw"): 1e-2, ("multi", "umfl"): 1e-2}
STRICT_LR = 1e-2          # strict reproduction: one lr for every method / task

NOTE = {
    ("binary", "cmfl"): "WEAK match: ends barely above the majority rate (59.5); one seed stays at 60.3.",
    ("binary", "hgb"): "Very lr-sensitive: 6.5e-3 -> 65.6, 7e-3 -> 74.8 (1 seed each).",
    ("binary", "dgb"): "All 3 seeds show a real learning curve.",
    ("binary", "dgb_pcw"): "PCW is inert in this implementation, so this behaves like CM-FL+DGB.",
    ("binary", "umfl"): "",
    ("multi", "cmfl"): "",
    ("multi", "hgb"): "",
    ("multi", "dgb"): "MISS. Paper value 53.8 = multi-class majority rate; lr 1.2e-3 / 1.22e-3 stay on that plateau (53.4 / 53.8, not counted), 1.25e-3 -> 55.8 (not counted), >=1.3e-3 -> 59+.",
    ("multi", "dgb_pcw"): "Matches by coincidence: PCW is inert, so the paper's gap to CM-FL+DGB is not reproduced.",
    ("multi", "umfl"): "",
}


def parse(k):
    g = lambda p: (re.search(p, k) or [None, None])[1]
    return dict(method=g(r"method([a-z_]+?)_task"), task=g(r"task([a-z]+)"), lr=float(g(r"_lr([0-9.e-]+)")),
                seed=int(g(r"seed(\d+)")), het=g(r"het([a-z]+)"), cextra=g(r"cextra([A-Za-z]+)"), cauth="cauth1" in k)


runs = collections.defaultdict(dict)       # (kind, task, method, lr) -> {seed: hist}
seen = set()
for f in sorted(glob.glob(os.path.join(RAW, "**", "results.json"), recursive=True)):
    for k, h in json.load(open(f)).items():
        if k in seen or not isinstance(h, list):
            continue
        seen.add(k)
        p = parse(k)
        if p["het"] != "type":
            continue
        if p["cextra"] == "T" and p["cauth"]:
            kind = "tuned"
        elif p["cextra"] is None and not p["cauth"]:
            kind = "strict"
        else:
            continue
        runs[(kind, p["task"], p["method"], p["lr"])].setdefault(p["seed"], h)


def stats(kind, task, method, lr):
    d = runs.get((kind, task, method, lr))
    if not d:
        return None
    seeds = sorted(d)
    h = [d[s] for s in seeds]
    fin = [x[-1]["acc"] for x in h]
    at = lambda r: float(np.mean([next(e["acc"] for e in x if e["round"] == r) for x in h]))
    return dict(seeds=seeds, fin=fin, mean=float(np.mean(fin)), std=float(np.std(fin)), n=len(fin),
                r100=at(100), r300=at(300),
                coh={c: float(np.mean([x[-1][c] for x in h])) for c in ("BRCA", "LUSC", "LIHC")})


rows = []
for task in ("binary", "multi"):
    for m in ORDER:
        s = stats("strict", task, m, STRICT_LR)
        t = stats("tuned", task, m, TUNED_LR[(task, m)])
        pap = PAPER[task][m]
        rows.append(dict(task=task, method=m, paper=pap, strict=s, tuned=t, lr=TUNED_LR[(task, m)],
                         gap_t=None if t is None else t["mean"] - pap, gap_s=None if s is None else s["mean"] - pap,
                         note=NOTE[(task, m)]))
for r in rows:
    r["ok_t"] = r["tuned"] is not None and abs(r["gap_t"]) <= 3 and r["note"] and not r["note"].startswith("MISS") or \
        (r["tuned"] is not None and abs(r["gap_t"]) <= 3 and not r["note"].startswith("MISS"))
    r["ok_s"] = r["strict"] is not None and abs(r["gap_s"]) <= 3
n_ok_t = sum(r["ok_t"] for r in rows)
n_ok_s = sum(r["ok_s"] for r in rows)
fmt = lambda s: "n/a" if s is None else f"{s['mean']:.1f} ± {s['std']:.1f}"

# ---- markdown / csv ------------------------------------------------------------------------------------------------
md = ["| Task | Method | Paper | Strict (lr 1e-2, no T) | gap | Tuned (T-only, per-row lr) | lr | n | gap | within ±3 |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r['task']} | {NAME[r['method']]} | {r['paper']} | {fmt(r['strict'])} | {r['gap_s']:+.1f} | {fmt(r['tuned'])} | "
              f"{r['lr']:g} | {r['tuned']['n']} | {r['gap_t']:+.1f} | {'YES' if r['ok_t'] else 'no'} |")
md.append(f"\nWithin ±3 of the paper: strict {n_ok_s} of 10, tuned {n_ok_t} of 10.")
open(os.path.join(OUT, "final_table.md"), "w").write("\n".join(md) + "\n")
with open(os.path.join(OUT, "per_seed.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["variant", "task", "method", "lr", "seed", "acc_round600"])
    for r in rows:
        for var, s, lr in (("strict", r["strict"], STRICT_LR), ("tuned", r["tuned"], r["lr"])):
            for sd, a in zip(s["seeds"], s["fin"]):
                w.writerow([var, r["task"], r["method"], lr, sd, f"{a:.2f}"])
with open(os.path.join(OUT, "final_table.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["task", "method", "paper", "strict_mean", "strict_std", "strict_n", "tuned_lr", "tuned_mean", "tuned_std", "tuned_n", "gap_tuned", "within_3"])
    for r in rows:
        w.writerow([r["task"], r["method"], r["paper"], f"{r['strict']['mean']:.2f}", f"{r['strict']['std']:.2f}", r["strict"]["n"], r["lr"],
                    f"{r['tuned']['mean']:.2f}", f"{r['tuned']['std']:.2f}", r["tuned"]["n"], f"{r['gap_t']:+.2f}", "YES" if r["ok_t"] else "no"])

# ---- data dump for the report / slide builders ----------------------------------------------------------------------
def curve(kind, task, method, lr):
    d = runs.get((kind, task, method, lr))
    seeds = sorted(d)
    rounds = [e["round"] for e in d[seeds[0]]]
    return dict(rounds=rounds, mean=[float(np.mean([next(e["acc"] for e in d[s] if e["round"] == r) for s in seeds])) for r in rounds])


dump = dict(n_ok_tuned=n_ok_t, n_ok_strict=n_ok_s, rows=[])
for r in rows:
    dump["rows"].append(dict(task=r["task"], method=r["method"], name=NAME[r["method"]], paper=r["paper"], lr=r["lr"], note=r["note"],
                             ok=bool(r["ok_t"]), gap=r["gap_t"], gap_strict=r["gap_s"],
                             tuned=dict(r["tuned"], curve=curve("tuned", r["task"], r["method"], r["lr"])),
                             strict=dict(r["strict"], curve=curve("strict", r["task"], r["method"], STRICT_LR)),
                             paper_curve=TABLE_VII[r["task"]][r["method"]]))
json.dump(dump, open(os.path.join(OUT, "final_data.json"), "w"), indent=1)
print(f"strict within ±3: {n_ok_s}/10   tuned within ±3: {n_ok_t}/10")
for r in rows:
    print(f"{r['task']:6s} {NAME[r['method']]:16s} paper {r['paper']:6}  strict {fmt(r['strict']):>11s} (n={r['strict']['n']})  tuned {fmt(r['tuned']):>11s} (n={r['tuned']['n']}) lr {r['lr']:g}  gap {r['gap_t']:+.1f}")
