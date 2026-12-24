"""Write the job lists for the 6 main-run notebooks (Table VII, type-based heterogeneity).
usage: make_main_jobs.py LR GNORM_DGB   (e.g. 1e-2 0)"""
import json, sys
lr, gn = float(sys.argv[1]), int(sys.argv[2])
base = dict(het="type", K=20, bs=16, lr=lr, decay=0.99, opt="sgd", depth="small", n_clients=21, T=600, eval_every=50)
def jobs(method, task, g=0): return [dict(base, method=method, task=task, seed=s, gnorm=g) for s in (0, 1, 2)]
out = {}
for task in ("binary", "multi"):
    out[f"umfl-{task}"] = jobs("umfl", task)
    out[f"dgbcmfl-{task}"] = jobs("dgb", task, gn) + jobs("cmfl", task)
    out[f"dgbpcw-{task}"] = jobs("dgb_pcw", task, gn)
for k, v in out.items():
    json.dump(v, open(f"jobs_main_{k}.json", "w")); print(k, len(v), "jobs")
