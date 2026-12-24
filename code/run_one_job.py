"""Run ONE federated job from the package (CPU works for a smoke test; a full 600-round job needs a GPU, ~30 min on a T4).

usage:  python code/run_one_job.py METHOD TASK LR SEED ROUNDS [CEXTRA]
        METHOD in cmfl | hgb | dgb | dgb_pcw | umfl      TASK in binary | multi      CEXTRA: T (tuned rows) or none (strict rows)
example (the tuned DGB+PCW binary row, seed 0):   python code/run_one_job.py dgb_pcw binary 1.35e-3 0 600 T
example (2-round smoke test):                      python code/run_one_job.py dgb_pcw binary 1.35e-3 0 2 T
Writes results/my_runs/<name>/results.json in the same format as results/raw/*/results.json.
"""
import json, os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.environ["MMFL_CACHE"] = os.path.join(ROOT, "data", "model_input", "data_pack_v3.npz")
sys.path.insert(0, os.path.join(ROOT, "code"))
from mmfl.fl import run_cfg

method, task, lr, seed, T = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
cextra = sys.argv[6] if len(sys.argv) > 6 else "T"
cfg = {"K": 20, "bs": 16, "lr": lr, "decay": 0.99, "opt": "sgd", "depth": "small", "n_clients": 21, "T": T, "eval_every": 50,
       "inorm": "slog", "mnorm": "clipz", "mdrop": 0.3, "gnorm": 0, "het": "type", "method": method, "task": task, "seed": seed}
if cextra != "none":                    # tuned rows: authors' clinical columns + the T stage;  strict rows: 18 clinical columns, no T/N/M
    cfg["cauth"] = 1; cfg["cextra"] = cextra
name = "_".join(f"{k}{v}" for k, v in cfg.items())
t = time.time(); hist = run_cfg(**cfg)
out = os.path.join(ROOT, "results", "my_runs", name); os.makedirs(out, exist_ok=True)
json.dump({name: hist}, open(os.path.join(out, "results.json"), "w"))
print("done in", round(time.time() - t), "s; last eval:", hist[-1])
