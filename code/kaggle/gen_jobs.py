"""Generate the full Table VII job set (5 methods x 2 tasks x 3 seeds) for a given data setting.
usage: python gen_jobs.py TAG [cextra] [het]      e.g.  gen_jobs.py v4T T type     -> jobs_v4T_<method>-<task>.json
Settings = the final configuration of this project (image signed-log, mRNA clip(z,5)+dropout 0.3, small encoder,
SGD lr 1e-2, decay 0.99, K=20, batch 16, 21 clients, T=600).  cextra selects extra clinical columns T/N/M (mmfl-data-v3 only).
"""
import json, sys
tag = sys.argv[1]; cextra = sys.argv[2] if len(sys.argv) > 2 else ""; het = sys.argv[3] if len(sys.argv) > 3 else "type"
base = dict(het=het, K=20, bs=16, lr=0.01, decay=0.99, opt="sgd", depth="small", n_clients=21, T=600, eval_every=50,
            inorm="slog", mnorm="clipz", mdrop=0.3, gnorm=0)
if cextra: base["cextra"] = cextra
names = []
for m in ("cmfl", "hgb", "dgb", "dgb_pcw", "umfl"):
    for t in ("binary", "multi"):
        jobs = [{**base, "method": m, "task": t, "seed": s} for s in (0, 1, 2)]
        n = f"{tag}_{m.replace('_', '')}-{t}"; json.dump(jobs, open(f"jobs_{n}.json", "w")); names.append(n)
print(len(names), "notebooks:", " ".join(names))
