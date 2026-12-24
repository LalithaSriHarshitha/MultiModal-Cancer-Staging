"""Multi-modal FL over unbalanced modalities: CM-FL, DGB, DGB+PCW (Borazjani et al., IEEE TMI 2025).

Methods (cfg["method"]):
  cmfl      conventional multi-modal FL: FedAvg per component, Gamma = 1
  dgb       CM-FL + distributed gradient blending (Eqs. 11-15), plain loss averaging
  dgb_pcw   proposed: DGB + proximity-aware client weighting (Eqs. 16-20)
  umfl      upper bound: every client holds all modalities, FedAvg
Aggregation: encoders per modality (Eq. 7), classifiers per modality combination (Eq. 8).
"""
import copy, json, math, os, time
from collections import defaultdict
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from .data import load_all
from .models import MODS, MultiModalNet, combo_key, make_encoder, make_classifier

dev = torch.device("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")

# ------------------------------------------------------------------ clients / partitions
ALL = ("mrna", "image", "clinical")
# 9-client system of the global-round experiments: 3 uni-, 3 bi-, 3 tri-modal institutions
CLIENTS_9 = [ALL, ALL, ALL,
             ("mrna", "image"), ("mrna", "clinical"), ("image", "clinical"),
             ("mrna",), ("image",), ("clinical",)]
# Table III: 21 institutions, 3 per modality combination
CLIENTS_21 = [c for c in [ALL, ("mrna", "image"), ("mrna", "clinical"), ("image", "clinical"),
                          ("mrna",), ("image",), ("clinical",)] for _ in range(3)]

# Table IV (type-based): cohort fractions [BRCA, LUSC, LIHC] per institution category 1/2/3
TYPE_FRAC = {"binary": [[.56, .22, .20], [.54, .10, .35], [.58, .35, .06]],
             "multi": [[.58, .21, .21], [.48, .28, .24], [.62, .12, .26]]}
# Table V (class-based): stage fractions per category
CLASS_FRAC = {"binary": [[.41, .59], [.62, .38], [.19, .81]],
              "multi": [[.32, .46, .22], [.36, .34, .30], [.30, .54, .16]]}


def partition(d, task, het, clients, seed, test_frac=0.2, val_frac=0.2):
    """Return (test_idx, [dict(train, val) per client]) honouring the paper's heterogeneity tables."""
    rng = np.random.RandomState(seed)
    y = d["stage"]
    keep = np.where(y <= 2)[0] if task == "binary" else np.arange(len(y))
    ycls = y - 1
    # stratified global test set
    test = []
    for k in np.unique(ycls[keep]):
        ix = keep[ycls[keep] == k]
        rng.shuffle(ix)
        test += list(ix[:int(round(len(ix) * test_frac))])
    test = np.array(sorted(test))
    pool = np.setdiff1d(keep, test)
    ncls = 2 if task == "binary" else 3
    glob_cls = np.bincount(ycls[pool], minlength=ncls) / len(pool)
    glob_coh = np.bincount(d["cohort"][pool], minlength=3) / len(pool)

    cells = {(c, k): list(rng.permutation(pool[(d["cohort"][pool] == c) & (ycls[pool] == k)])) for c in range(3) for k in range(ncls)}
    n = len(clients)
    size = int(0.97 * len(pool) / n)
    out = []
    for i in range(n):
        cat = i % 3
        pc = np.array(TYPE_FRAC[task][cat]) if het == "type" else glob_coh
        pk = np.array(CLASS_FRAC[task][cat]) if het == "class" else glob_cls
        want = {(c, k): pc[c] * pk[k] for c in range(3) for k in range(ncls)}
        s = sum(want.values())
        idx = []
        for (c, k), w in want.items():
            take = int(round(size * w / s))
            got = cells[(c, k)][:take]
            cells[(c, k)] = cells[(c, k)][take:]
            idx += got
        # top-up from the largest remaining cells if some cell was exhausted
        while len(idx) < size:
            ck = max(cells, key=lambda q: len(cells[q]))
            if not cells[ck]:
                break
            idx.append(cells[ck].pop())
        idx = np.array(idx)
        rng.shuffle(idx)
        nv = max(4, int(len(idx) * val_frac))
        out.append(dict(val=idx[:nv], train=idx[nv:]))
    return test, out


# ------------------------------------------------------------------ helpers
def to_dev(d, idx, mean_std, mods=ALL):
    X = {}
    for m in mods:
        arr = d["mrna" if m == "mrna" else "wsi" if m == "image" else "clin"][idx]
        mu, sd = mean_std[m]
        X[m] = torch.tensor((arr - mu) / sd, dtype=torch.float32, device=dev)
    return X


def nll(net, X, y):
    with torch.no_grad():
        return F.nll_loss(net(X), y).item()


def params_of(net, mods, cls=True):
    ps = [p for m in mods for p in net.encoders[m].parameters()]
    return ps + (list(net.classifier.parameters()) if cls else [])


class FedSim:
    def __init__(self, cfg, d=None):
        self.cfg = cfg
        self.d = d if d is not None else load_all()
        if cfg.get("clin", "N") == "T":      # calibration variant: T stage instead of N stage as the 9th clinical input
            tf = os.path.join(os.path.dirname(os.environ.get("MMFL_CACHE", "")), "clinT.npy")
            self.d = dict(self.d); clin = self.d["clin"].copy(); clin[:, 8] = np.load(tf); self.d["clin"] = clin
        torch.manual_seed(cfg["seed"]); np.random.seed(cfg["seed"])
        task, het = cfg["task"], cfg["het"]
        self.ncls = 2 if task == "binary" else 3
        clients = {"9": CLIENTS_9, "21": CLIENTS_21}[str(cfg.get("n_clients", 9))]
        if cfg["method"] == "umfl":
            clients = [ALL] * len(clients)
        self.mods_n = [tuple(sorted(c, key=MODS.index)) for c in clients]
        self.test, self.parts = partition(self.d, task, het, clients, cfg["seed"])
        pool = np.concatenate([np.concatenate([p["train"], p["val"]]) for p in self.parts])
        self.ms = {}
        for m in ALL:
            arr = self.d["mrna" if m == "mrna" else "wsi" if m == "image" else "clin"][pool]
            self.ms[m] = (arr.mean(0), arr.std(0) + 1e-6)
        ycls = self.d["stage"] - 1
        self.test_X = to_dev(self.d, self.test, self.ms)
        self.test_y = torch.tensor(ycls[self.test], device=dev)
        self.test_coh = self.d["cohort"][self.test]
        depth = cfg.get("depth", "medium")
        # shared initial global model: encoders per modality, classifier per modality combination
        self.G_enc = {m: make_encoder(m, depth).to(dev) for m in ALL}
        self.combos = sorted({combo_key(c) for c in self.mods_n} | {combo_key(ALL)})
        self.G_cls = {k: make_classifier(k.split("+"), self.ncls, depth).to(dev) for k in self.combos}
        self.clients = []
        for i, mods in enumerate(self.mods_n):
            net = MultiModalNet(list(mods), self.ncls, depth).to(dev)
            p = self.parts[i]
            c = dict(mods=mods, key=combo_key(mods), net=net,
                     Xtr=to_dev(self.d, p["train"], self.ms, mods), ytr=torch.tensor(ycls[p["train"]], device=dev),
                     Xva=to_dev(self.d, p["val"], self.ms, mods), yva=torch.tensor(ycls[p["val"]], device=dev),
                     n=len(p["train"]))
            self.clients.append(c)
        self.full = MultiModalNet(list(ALL), self.ncls, depth).to(dev)   # evaluation model
        self.hist = defaultdict(list)       # per combo: lists of O, G
        self.gamma = [None] * len(self.clients)

    # -------------------------------------------------------------- one round
    def local_train(self, i, t):
        c = self.clients[i]
        net, cfg = c["net"], self.cfg
        for m in c["mods"]:
            net.encoders[m].load_state_dict(self.G_enc[m].state_dict())
        net.classifier.load_state_dict(self.G_cls[c["key"]].state_dict())
        eta = cfg["lr"] * (cfg["decay"] ** t)
        gam = self.gamma[i] or {}
        groups = [dict(params=list(net.encoders[m].parameters()), lr=eta * gam.get(m, 1.0)) for m in c["mods"]]
        groups.append(dict(params=list(net.classifier.parameters()), lr=eta * gam.get("cls", 1.0)))
        opt = (torch.optim.SGD(groups, lr=eta) if cfg["opt"] == "sgd"
               else torch.optim.Adam(groups, lr=eta))
        net.train()
        for _ in range(cfg["K"]):
            b = torch.randint(0, c["n"], (min(cfg["bs"], c["n"]),), device=dev)
            loss = F.nll_loss(net({m: c["Xtr"][m][b] for m in c["mods"]}), c["ytr"][b])
            opt.zero_grad(set_to_none=True); loss.backward(); opt.step()
        opt.zero_grad(set_to_none=True)
        net.eval()
        c["Ltr"] = nll(net, c["Xtr"], c["ytr"])
        c["Lva"] = nll(net, c["Xva"], c["yva"])

    def aggregate(self):
        # Eq. (7): encoders per modality, weights a_{m,n}|D_n|
        old = {}
        if self.cfg["method"] == "dgb_pcw":
            old["enc"] = {m: [p.detach().clone() for p in self.G_enc[m].parameters()] for m in ALL}
            old["cls"] = {k: [p.detach().clone() for p in self.G_cls[k].parameters()] for k in self.combos}
        for m in ALL:
            cs = [c for c in self.clients if m in c["mods"]]
            if not cs: continue
            tot = sum(c["n"] for c in cs)
            for j, p in enumerate(self.G_enc[m].parameters()):
                p.data.zero_()
                for c in cs:
                    p.data.add_(list(c["net"].encoders[m].parameters())[j].data, alpha=c["n"] / tot)
        # Eq. (8): classifiers per modality combination
        for k in self.combos:
            cs = [c for c in self.clients if c["key"] == k]
            if not cs: continue
            tot = sum(c["n"] for c in cs)
            for j, p in enumerate(self.G_cls[k].parameters()):
                p.data.zero_()
                for c in cs:
                    p.data.add_(list(c["net"].classifier.parameters())[j].data, alpha=c["n"] / tot)
        return old

    def pcw_weights(self, old):
        """rho_bar_{C,n} (Eq. 18-19): softmax over clients sharing combination C of <local grad, global grad>."""
        rho = {}
        for i, c in enumerate(self.clients):
            k = c["key"]
            dot = na = nb = 0.0
            with torch.no_grad():
                loc_ps = params_of(c["net"], c["mods"])
                g_old = [p for m in c["mods"] for p in old["enc"][m]] + old["cls"][k]
                s_ps = g_old                       # every client starts the round from the old global model
                g_new = [p for m in c["mods"] for p in self.G_enc[m].parameters()] + list(self.G_cls[k].parameters())
                for lp, sp, go, gn in zip(loc_ps, s_ps, g_old, g_new):
                    la, lb = (sp - lp), (go - gn)
                    dot += (la * lb).sum().item(); na += (la * la).sum().item(); nb += (lb * lb).sum().item()
            # paper: raw inner product (Eq. 18). pcw_mode="cos": scale-free cosine similarity (our deviation)
            rho[i] = dot if self.cfg.get("pcw_mode", "dot") == "dot" else dot / (math.sqrt(na * nb) + 1e-12)
        out = {}
        tau = self.cfg.get("tau", 1.0)
        for k in self.combos:
            ids = [i for i, c in enumerate(self.clients) if c["key"] == k]
            if not ids: continue
            v = np.array([rho[i] for i in ids]) * tau
            v = np.exp(v - v.max()); v = v / v.sum()
            for i, w in zip(ids, v):
                out[i] = float(w)
        return out

    def update_dgb(self, pcw):
        """Compute O, G per modality combination (Eqs. 11-12), then Gamma per client (Eq. 13)."""
        for k in self.combos:
            ids = [i for i, c in enumerate(self.clients) if c["key"] == k]
            if not ids: continue
            if pcw is None:
                Ltr = float(np.mean([self.clients[i]["Ltr"] for i in ids]))
                Lva = float(np.mean([self.clients[i]["Lva"] for i in ids]))
            else:   # Eq. (20), literal
                Ltr = sum(pcw[i] * self.clients[i]["Ltr"] for i in ids) / len(ids)
                Lva = sum(pcw[i] * self.clients[i]["Lva"] for i in ids) / len(ids)
            self.hist[k].append((Lva - Ltr, Lva))     # (O, G)
        eps = 1e-8
        lo, hi = self.cfg.get("gmin", 0.1), self.cfg.get("gmax", 3.0)
        for i, c in enumerate(self.clients):
            need = list(c["mods"]) + [c["key"]]
            if any(len(self.hist.get(k, [])) < 2 for k in need):
                self.gamma[i] = None; continue
            def term(k):
                (O1, G1), (O0, G0) = self.hist[k][-1], self.hist[k][-2]
                return abs(G1 - G0) ** 2 / ((O1 - O0) ** 2 + eps)
            t_enc = {m: term(m) for m in c["mods"]}
            t_cls = term(c["key"])
            phi = (t_cls + sum(t_enc.values())) / 2 + eps     # normaliser of Eq. (13)
            # Eq. (13) gives gammas that sum to 2 over (classifier + encoders). With gnorm=1 they are rescaled to
            # mean 1 so DGB re-weights learning rates without shrinking them (stabiliser, not in the paper).
            sc = (len(c["mods"]) + 1) / 2 if self.cfg.get("gnorm", 0) else 1.0
            g = {m: float(np.clip(sc * t_enc[m] / phi, lo, hi)) for m in c["mods"]}
            g["cls"] = float(np.clip(sc * t_cls / phi, lo, hi))
            self.gamma[i] = g

    @torch.no_grad()
    def evaluate(self):
        for m in ALL:
            self.full.encoders[m].load_state_dict(self.G_enc[m].state_dict())
        self.full.classifier.load_state_dict(self.G_cls[combo_key(ALL)].state_dict())
        self.full.eval()
        out = self.full(self.test_X)
        pred = out.argmax(1)
        acc = (pred == self.test_y).float().mean().item() * 100
        per = {}
        for ci, name in enumerate(["BRCA", "LUSC", "LIHC"]):
            mk = torch.tensor(self.test_coh == ci, device=dev)
            per[name] = (pred[mk] == self.test_y[mk]).float().mean().item() * 100
        return acc, per, F.nll_loss(out, self.test_y).item()

    def run(self, log=print):
        cfg = self.cfg
        rows = []
        a0 = self.evaluate()
        rows.append(dict(round=0, acc=a0[0], loss=a0[2], **a0[1]))
        t0 = time.time()
        for t in range(cfg["T"]):
            for i in range(len(self.clients)):
                self.local_train(i, t)
            old = self.aggregate()
            if cfg["method"] in ("dgb", "dgb_pcw"):
                pcw = self.pcw_weights(old) if cfg["method"] == "dgb_pcw" else None
                self.update_dgb(pcw)
                if (t + 1) in (5, 10, 25, 50, 100, 150, 200, 300):   # diagnostics: gammas and PCW weights
                    gl = [{k: round(v, 3) for k, v in (g or {}).items()} for g in self.gamma]
                    log(f"  gamma@{t+1}: " + " | ".join(f"{'+'.join(m[:1] for m in c['mods'])}:{g}" for c, g in zip(self.clients, gl)))
                    if pcw: log(f"  pcw@{t+1}: " + " ".join(f"{pcw[i]:.2f}" for i in sorted(pcw)))
                    for k in self.combos:
                        if self.hist.get(k): log(f"  O,G[{k}]@{t+1}: O={self.hist[k][-1][0]:.4f} G={self.hist[k][-1][1]:.4f}")
            del old
            if (t + 1) % cfg["eval_every"] == 0 or t + 1 == cfg["T"]:
                a = self.evaluate()
                rows.append(dict(round=t + 1, acc=a[0], loss=a[2], **a[1]))
                log(f"[{cfg['method']}|{cfg['task']}|{cfg['het']}|s{cfg['seed']}] round {t+1:4d} acc {a[0]:.2f} "
                    f"loss {a[2]:.3f} {a[1]}  ({time.time()-t0:.0f}s)")
        return rows


DEFAULT = dict(method="dgb_pcw", task="binary", het="type", seed=0, T=600, K=20, bs=16, lr=1e-4, decay=0.99,
               opt="sgd", depth="medium", tau=1.0, pcw_mode="dot", gnorm=0, clin="N", eval_every=50, n_clients=9)


def run_cfg(**kw):
    cfg = {**DEFAULT, **kw}
    return FedSim(cfg).run()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    for k, v in DEFAULT.items():
        ap.add_argument("--" + k, type=type(v), default=v)
    ap.add_argument("--out", default="")
    a = vars(ap.parse_args())
    out = a.pop("out")
    rows = run_cfg(**a)
    if out:
        json.dump(dict(cfg=a, rows=rows), open(out, "w"))
