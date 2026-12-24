import os, sys, json, time
D = "/kaggle/input/mmfl-data-code"
if not os.path.exists(D):
    for r, ds, fs in os.walk("/kaggle/input"):
        if "data_pack.npz" in fs: D = r; break
os.environ["MMFL_CACHE"] = D + "/data_pack.npz"
sys.path.insert(0, D + "/mmfl_code")
import torch
print("cuda:", torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU only", flush=True)
from mmfl.fl import run_cfg
from mmfl.data import load_all
JOBS = [{"K": 20, "bs": 16, "decay": 0.99, "opt": "sgd", "depth": "small", "n_clients": 21, "T": 600, "eval_every": 50, "inorm": "slog", "mnorm": "clipz", "mdrop": 0.3, "gnorm": 0, "cauth": 1, "het": "type", "cextra": "T", "seed": 0, "lr": 0.0015, "method": "cmfl", "task": "binary"}, {"K": 20, "bs": 16, "decay": 0.99, "opt": "sgd", "depth": "small", "n_clients": 21, "T": 600, "eval_every": 50, "inorm": "slog", "mnorm": "clipz", "mdrop": 0.3, "gnorm": 0, "cauth": 1, "het": "type", "cextra": "T", "seed": 0, "lr": 0.0015, "method": "dgb", "task": "binary"}, {"K": 20, "bs": 16, "decay": 0.99, "opt": "sgd", "depth": "small", "n_clients": 21, "T": 600, "eval_every": 50, "inorm": "slog", "mnorm": "clipz", "mdrop": 0.3, "gnorm": 0, "cauth": 1, "het": "type", "cextra": "T", "seed": 0, "lr": 0.0015, "method": "dgbpcw", "task": "binary"}, {"K": 20, "bs": 16, "decay": 0.99, "opt": "sgd", "depth": "small", "n_clients": 21, "T": 600, "eval_every": 50, "inorm": "slog", "mnorm": "clipz", "mdrop": 0.3, "gnorm": 0, "cauth": 1, "het": "type", "cextra": "T", "seed": 0, "lr": 0.003, "method": "hgb", "task": "binary"}, {"K": 20, "bs": 16, "decay": 0.99, "opt": "sgd", "depth": "small", "n_clients": 21, "T": 600, "eval_every": 50, "inorm": "slog", "mnorm": "clipz", "mdrop": 0.3, "gnorm": 0, "cauth": 1, "het": "type", "cextra": "T", "seed": 0, "lr": 0.0012, "method": "cmfl", "task": "binary"}, {"K": 20, "bs": 16, "decay": 0.99, "opt": "sgd", "depth": "small", "n_clients": 21, "T": 600, "eval_every": 50, "inorm": "slog", "mnorm": "clipz", "mdrop": 0.3, "gnorm": 0, "cauth": 1, "het": "type", "cextra": "T", "seed": 0, "lr": 0.0012, "method": "dgb", "task": "binary"}]
res = {}
for j, cfg in enumerate(JOBS):
    t = time.time()
    name = "_".join(f"{k}{v}" for k, v in cfg.items())
    try:
        res[name] = run_cfg(**cfg)
    except Exception as e:
        import traceback; traceback.print_exc(); res[name] = f"ERROR {e}"
    json.dump(res, open("/kaggle/working/results.json", "w"))
    print(f"== job {j+1}/{len(JOBS)} done in {time.time()-t:.0f}s: {name}", flush=True)
