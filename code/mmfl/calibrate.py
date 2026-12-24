"""Centralised calibration: do our data/features land near the paper's Table XI upper bounds?"""
import sys, itertools, time
import numpy as np, torch
from torch import nn
from sklearn.model_selection import train_test_split
from .data import load_all
from . import models as _models
from .models import MultiModalNet, MODS

PAPER = {  # Table XI, centralised, {binary, multi}
    ("mrna", "image", "clinical"): (87.64, 80.39), ("mrna", "image"): (80.43, 76.84),
    ("mrna", "clinical"): (74.13, 75.26), ("image", "clinical"): (72.81, 74.32)}

dev = torch.device("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")


def zscore(tr, *others):
    mu, sd = tr.mean(0), tr.std(0) + 1e-6
    return [(a - mu) / sd for a in (tr, *others)]


def run(d, mods, binary, seed, epochs=40, depth="small", lr=1e-3, extra_clin=None):
    y = d["stage"].copy()
    _models.IN_DIM["clinical"] = d["clin"].shape[1]
    keep = y <= 2 if binary else np.ones_like(y, bool)
    idx = np.where(keep)[0]
    lab = y[idx] - 1
    key = d["cohort"][idx] * 10 + y[idx]                       # stratify on cohort x stage like the authors' split
    tr, te = train_test_split(idx, test_size=0.13, stratify=key, random_state=seed)
    tr, va = train_test_split(tr, test_size=0.15, stratify=y[tr], random_state=seed)
    X = {}
    for m in mods:
        arr = d["mrna" if m == "mrna" else "wsi" if m == "image" else "clin"]
        if m == "clinical" and extra_clin is not None:
            arr = np.concatenate([arr, extra_clin], 1)
        a, b, c = zscore(arr[tr], arr[va], arr[te])
        X[m] = [torch.tensor(v, dtype=torch.float32, device=dev) for v in (a, b, c)]
    ys = [torch.tensor(y[i] - 1, device=dev) for i in (tr, va, te)]
    torch.manual_seed(seed)
    net = MultiModalNet(mods, 2 if binary else 3, depth).to(dev)
    if "clinical" in mods and extra_clin is not None:
        net.encoders["clinical"][0] = nn.Linear(arr.shape[1], 64).to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=lr)
    best, best_acc = 1e9, 0
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(len(tr), device=dev)
        for i in range(0, len(tr), 32):
            b = perm[i:i + 32]
            loss = nn.functional.nll_loss(net({m: X[m][0][b] for m in mods}), ys[0][b])
            opt.zero_grad(); loss.backward(); opt.step()
        net.eval()
        with torch.no_grad():
            vl = nn.functional.nll_loss(net({m: X[m][1] for m in mods}), ys[1]).item()
            if vl < best:
                best = vl
                best_acc = (net({m: X[m][2] for m in mods}).argmax(1) == ys[2]).float().mean().item() * 100
    return best_acc


if __name__ == "__main__":
    d = load_all()
    seeds = [0, 1, 2]
    tnm = None
    if "--tnm" in sys.argv:   # control: leaky T/N features, to show what leakage looks like
        import os
        tnm = np.load(os.environ.get("MMFL_TNM", "tnm.npy"))
    subsets = [("mrna", "image", "clinical"), ("mrna", "image"), ("mrna", "clinical"), ("image", "clinical"),
               ("clinical",), ("image",), ("mrna",)]
    if tnm is not None:   # only subsets that contain clinical are affected by the control
        subsets = [x for x in subsets if "clinical" in x]
    print(f"{'subset':26s} {'bin ours':>9s} {'bin paper':>10s} {'multi ours':>11s} {'multi paper':>12s}")
    for s in subsets:
        t = time.time()
        b = np.mean([run(d, list(s), True, sd, extra_clin=tnm) for sd in seeds])
        m = np.mean([run(d, list(s), False, sd, extra_clin=tnm) for sd in seeds])
        p = PAPER.get(s, (float("nan"),) * 2)
        print(f"{'+'.join(s):26s} {b:9.2f} {p[0]:10.2f} {m:11.2f} {p[1]:12.2f}   ({time.time()-t:.0f}s)", flush=True)
