"""Data builder for the base-paper reproduction (Borazjani et al., IEEE TMI 2025).

Builds one aligned table per cohort (BRCA, LUSC, LIHC) holding
  mRNA (20530 genes, log2 RSEM), WSI (150-d patient-level vector),
  clinical (10-d, NON-TNM), stage label (I / II / III).
Patients are the intersection of the three modalities, tumour samples only
(sample type 11 = normal is dropped, as in the authors' code), and patients
with a missing clinical field are dropped (complete-case filter).
"""
import os, zipfile, io
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COHORTS = ["BRCA", "LUSC", "LIHC"]

# 10 clinical inputs. Calibrated against the paper (Table XI): N stage is included, T and M are not.
# Adding T (or T+N) makes clinical far stronger than in the paper (see mmfl/sweep.py results).
CLIN_FIELDS = ["age", "gender", "radiation", "neoadjuvant", "cancer_status",
               "new_tumor", "vital", "followup_days", "n_stage", "histology_major"]


def stage_group(s):
    if not isinstance(s, str):
        return np.nan
    s = s.strip().lower()
    for key, g in (("stage iv", None), ("stage x", None)):
        if s.startswith(key):
            return np.nan
    if s.startswith("stage iii"):
        return 3
    if s.startswith("stage ii"):
        return 2
    if s.startswith("stage i"):
        return 1
    return np.nan


def _yn(s, yes):
    s = s.astype(str).str.lower()
    out = pd.Series(np.nan, index=s.index)
    out[s.isin(yes)] = 1.0
    out[s.isin(["no", "tumor free", "alive", "female"])] = 0.0
    return out


def clinical_features(cl):
    """Return a numeric 10-column frame (NaN where missing) from the clinical matrix."""
    f = pd.DataFrame(index=cl.index)
    f["age"] = pd.to_numeric(cl["age_at_initial_pathologic_diagnosis"], errors="coerce")
    f["gender"] = (cl["gender"].astype(str).str.upper() == "MALE").astype(float).where(cl["gender"].notna())
    f["radiation"] = _yn(cl["radiation_therapy"], ["yes"])
    f["neoadjuvant"] = _yn(cl["history_of_neoadjuvant_treatment"], ["yes"])
    cs = cl["person_neoplasm_cancer_status"].astype(str).str.lower()
    f["cancer_status"] = pd.Series(np.nan, index=cl.index)
    f.loc[cs == "with tumor", "cancer_status"] = 1.0
    f.loc[cs == "tumor free", "cancer_status"] = 0.0
    f["new_tumor"] = _yn(cl["new_tumor_event_after_initial_treatment"], ["yes"])
    f["vital"] = (cl["vital_status"].astype(str).str.upper() == "DECEASED").astype(float).where(cl["vital_status"].notna())
    f["followup_days"] = pd.to_numeric(cl["days_to_last_followup"], errors="coerce")
    f["n_stage"] = pd.to_numeric(cl["pathologic_N"].astype(str).str.extract(r"N(\d)")[0], errors="coerce").fillna(0.0)   # NX (not assessed) -> 0
    h = cl["histological_type"].astype(str)
    major = h.value_counts().index[0]
    f["histology_major"] = (h == major).astype(float).where(cl["histological_type"].notna())
    return f[CLIN_FIELDS]


def load_cohort(c, root=ROOT):
    wsi_zip = zipfile.ZipFile(os.path.join(root, c, "wsi_features.zip"))
    feats = np.load(io.BytesIO(wsi_zip.read("features.npy")), allow_pickle=True)
    pids = np.load(io.BytesIO(wsi_zip.read("patient_ids.npy")), allow_pickle=True)
    wsi = pd.DataFrame(feats, index=[str(p) for p in pids])
    wsi = wsi[~wsi.index.duplicated()]

    mrna = pd.read_csv(os.path.join(root, c, "HiSeqV2.gz"), sep="\t", index_col=0).T
    mrna = mrna[~mrna.index.duplicated()]

    cl = pd.read_csv(os.path.join(root, c, f"{c}_clinicalMatrix.txt"), sep="\t", index_col=0)
    cl = cl[~cl.index.duplicated()]

    keep = [i for i in mrna.index if i[13:15] != "11"]          # tumour samples only
    ids = sorted(set(keep) & set(wsi.index) & set(cl.index))
    stage = cl.loc[ids, "pathologic_stage"].map(stage_group)
    clin = clinical_features(cl.loc[ids])
    ok = stage.notna() & clin.notna().all(axis=1)
    ids = [i for i in ids if ok[i]]
    return dict(
        ids=np.array(ids),
        mrna=mrna.loc[ids].values.astype(np.float32),
        wsi=wsi.loc[ids].values.astype(np.float32),
        clin=clin.loc[ids].values.astype(np.float32),
        stage=stage.loc[ids].values.astype(np.int64),
        genes=mrna.columns.values,
    )


def load_all(root=ROOT, cache=True):
    path = os.environ.get("MMFL_CACHE", os.path.join(root, "mmfl", "cache.npz"))
    if cache and os.path.exists(path):
        z = np.load(path, allow_pickle=True)
        return {k: z[k] for k in z.files}
    parts = [load_cohort(c, root) for c in COHORTS]
    out = dict(
        ids=np.concatenate([p["ids"] for p in parts]),
        mrna=np.concatenate([p["mrna"] for p in parts]),
        wsi=np.concatenate([p["wsi"] for p in parts]),
        clin=np.concatenate([p["clin"] for p in parts]),
        stage=np.concatenate([p["stage"] for p in parts]),
        cohort=np.concatenate([[i] * len(p["ids"]) for i, p in enumerate(parts)]),
    )
    if cache:
        np.savez(path, **out)
    return out


if __name__ == "__main__":
    d = load_all(cache=False)
    for i, c in enumerate(COHORTS):
        m = d["cohort"] == i
        print(c, "n =", m.sum(), "I/II/III =", [(d["stage"][m] == k).sum() for k in (1, 2, 3)],
              "| I+II =", ((d["stage"][m] <= 2)).sum())
    print("total multi-class", len(d["stage"]), " binary", (d["stage"] <= 2).sum())
    print("paper      BRCA 851/643  LUSC 304/260  LIHC 303/229  total 1458/1132")
