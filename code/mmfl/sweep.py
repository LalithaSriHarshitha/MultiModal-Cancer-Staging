"""Sweep clinical feature sets; find the one whose centralised accuracy matches the paper (Table XI)."""
import os, numpy as np, time
from .data import load_all
from .calibrate import run
d = load_all()
tnm = np.load(os.environ.get("MMFL_TNM", "tnm.npy"))   # columns: T, N, M
SETS = {"base10": None, "+T": tnm[:, [0]], "+N": tnm[:, [1]], "+M": tnm[:, [2]],
        "+T+N": tnm[:, [0, 1]], "+T+N+M": tnm}
print("paper: image+clinical bin 72.81 multi 74.32 | mrna+clinical bin 74.13 multi 75.26")
print(f"{'clinical set':10s} {'clin bin':>9s} {'clin mul':>9s} {'i+c bin':>9s} {'i+c mul':>9s}", flush=True)
for name, ex in SETS.items():
    r = []
    for mods in (["clinical"], ["image", "clinical"]):
        for binary in (True, False):
            r.append(np.mean([run(d, mods, binary, s, extra_clin=ex) for s in range(5)]))
    print(f"{name:10s} {r[0]:9.2f} {r[1]:9.2f} {r[2]:9.2f} {r[3]:9.2f}", flush=True)
