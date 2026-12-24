"""Judge the v2 pilot: does it carry more stage signal than the team's v1 features (same 300 BRCA patients)?

usage: python wsi_v2/eval_pilot.py <pilot_npz>
Tests (5-fold stratified CV, repeated 5x, logistic regression on signed-log + z-scored features):
  * 3-class accuracy (chance ~33%), binary I+II vs III AUC (chance 0.5)
  * scale artefact check: Spearman(mean nucleus area, DeepZoom max level)
"""
import io, json, sys, zipfile
import numpy as np
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, FunctionTransformer

pil = json.load(open("wsi_v2/pilot_ids.json"))
ids, stage = pil["ids"], np.array(pil["stage"])
z = np.load(sys.argv[1], allow_pickle=True)
new = {str(p): f for p, f in zip(z["patient_ids"], z["features"])}
info = {str(p): i for p, i in zip(z["patient_ids"], z["info"])}
zz = zipfile.ZipFile("BRCA/wsi_features.zip")
op = [str(x) for x in np.load(io.BytesIO(zz.read("patient_ids.npy")), allow_pickle=True)]
of = np.load(io.BytesIO(zz.read("features.npy")), allow_pickle=True).astype(float)
old = dict(zip(op, of))
keep = [i for i, p in enumerate(ids) if p in new and p in old]
print(f"patients with new features: {len(keep)} / {len(ids)}")
y = stage[keep]; Xn = np.stack([new[ids[i]] for i in keep]).astype(float); Xo = np.stack([old[ids[i]] for i in keep])
slog = FunctionTransformer(lambda a: np.sign(a) * np.log1p(np.abs(a)))


def cv(X, y, binary):
    if binary:                                  # paper's binary task: stage II vs I (stage III excluded)
        k = y <= 2; X, y = X[k], y[k]
    yy = (y == 2).astype(int) if binary else y
    accs, aucs = [], []
    for tr, te in RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=0).split(X, yy):
        m = make_pipeline(slog, StandardScaler(), LogisticRegression(C=0.05, max_iter=2000))
        m.fit(X[tr], yy[tr])
        if binary:
            aucs.append(roc_auc_score(yy[te], m.predict_proba(X[te])[:, 1]))
        else:
            accs.append((m.predict(X[te]) == yy[te]).mean())
    return np.mean(aucs if binary else accs), np.std(aucs if binary else accs)


for name, X in (("old (v1, 8 tiles)", Xo), ("new (v2)", Xn)):
    a, sa = cv(X, y, False); b, sb = cv(X, y, True)
    print(f"{name:20s} 3-class acc {a*100:5.1f} ±{sa*100:.1f} (chance 33.3) | binary II-vs-I AUC {b:.3f} ±{sb:.3f} (chance 0.5)")

ml = np.array([info[ids[i]]["maxL"] for i in keep]); nuc = np.array([info[ids[i]]["nuclei"] for i in keep])
print("new features: median nuclei/slide", int(np.median(nuc)), "| tiles used median", int(np.median([info[ids[i]]['tiles'] for i in keep])))
print("Spearman(mean area, maxL): old %.2f | new %.2f" % (stats.spearmanr(Xo[:, 10], ml)[0], stats.spearmanr(Xn[:, 10], ml)[0]))
