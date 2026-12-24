"""Data builder following the base paper's own preprocessing script (cleanDataset.ipynb shared by the authors).

Patients (per cohort BRCA / LUSC / LIHC):
  image  ∩  mRNA (tumour sample type 01 only)  ∩  complete clinical record (no NaN in age, T, N, M, gender,
  radiation_therapy, histological_type, race; race "not reported"/"Unknown" counts as missing),
  stage I / II / III only (stage IV removed; sub-stages merged).
Clinical model input (authors' column list): age, follow-up days, diagnosis year, 4 histology types, radiation,
  race, gender, tumor_tissue_site (one-hot).  T / N / M stage are NOT model inputs (they define the label).
  - tumor_tissue_site is breast / lung / liver, i.e. a cohort indicator.
Race comes from the public GDC clinical records (gdc_race.json); Xena clinical matrices do not contain it.
The previous (T/N-stage experiment) builder is kept as data_v1.py.
"""
import io, json, os, zipfile
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COHORTS = ["BRCA", "LUSC", "LIHC"]
# Column list confirmed by the authors (K. Borazjani, Dec 2026): years_to_birth, days_to_last_followup,
# date_of_initial_pathologic_diagnosis, 4 histology types, radiation yes/no, 4 race groups, gender, site.
CLIN_FIELDS = ["age", "followup_days", "dx_year",
               "hist_hcc", "hist_idc", "hist_ilc", "hist_lusc",
               "rad_yes", "rad_no", "male", "female",
               "race_white", "race_black", "race_asian", "race_other",
               "site_breast", "site_lung", "site_liver"]


def stage_group(s):
    if not isinstance(s, str):
        return np.nan
    s = s.strip().lower()
    if s.startswith("stage iv") or s.startswith("stage x"):
        return np.nan
    if s.startswith("stage iii"):
        return 3
    if s.startswith("stage ii"):
        return 2
    if s.startswith("stage i"):
        return 1
    return np.nan


def _race_map(root):
    path = os.environ.get("MMFL_RACE", os.path.join(root, "gdc_race.json"))
    gdc = json.load(open(path))
    race = {}
    for hits in gdc.values():
        for h in hits:
            race[h["submitter_id"].lower()] = (h.get("demographic") or {}).get("race")
    return race


def load_cohort(ci, c, race_map, root=ROOT):
    z = zipfile.ZipFile(os.path.join(root, c, "wsi_features.zip"))
    feats = np.load(io.BytesIO(z.read("features.npy")), allow_pickle=True)
    pids = [str(p) for p in np.load(io.BytesIO(z.read("patient_ids.npy")), allow_pickle=True)]
    wsi = pd.DataFrame(feats, index=pids)
    wsi = wsi[~wsi.index.duplicated()]

    mrna = pd.read_csv(os.path.join(root, c, "HiSeqV2.gz"), sep="\t", index_col=0).T
    mrna = mrna[~mrna.index.duplicated()]
    mrna = mrna[[i[13:15] == "01" for i in mrna.index]]                 # primary tumour only

    cl = pd.read_csv(os.path.join(root, c, f"{c}_clinicalMatrix.txt"), sep="\t", index_col=0)
    cl = cl[~cl.index.duplicated()]

    ids = sorted(set(mrna.index) & set(wsi.index) & set(cl.index))
    s = cl.loc[ids].copy()
    race = pd.Series([race_map.get(i[:12].lower()) for i in ids], index=ids)
    race_ok = race.notna() & ~race.isin(["not reported", "Unknown", "unknown"])
    stage = s["pathologic_stage"].map(stage_group)
    ytb = -pd.to_numeric(s["days_to_birth"], errors="coerce") / 365.25
    complete = (s[["pathologic_T", "pathologic_N", "pathologic_M", "gender", "radiation_therapy",
                   "histological_type"]].notna().all(axis=1) & ytb.notna() & race_ok & stage.notna())
    ids = [i for i in ids if complete[i]]

    rd = s.loc[ids, "radiation_therapy"].str.lower()
    g = s.loc[ids, "gender"].str.upper()
    r = race[ids].str.lower()
    f = pd.DataFrame(index=ids)
    f["age"] = ytb[ids].values
    fu = pd.to_numeric(s["days_to_last_followup"], errors="coerce").fillna(pd.to_numeric(s["days_to_death"], errors="coerce"))
    f["followup_days"] = fu[ids].fillna(0).values
    yr = pd.to_numeric(s["year_of_initial_pathologic_diagnosis"], errors="coerce")
    f["dx_year"] = yr[ids].fillna(yr.median()).values
    h = s.loc[ids, "histological_type"].astype(str).str.lower()
    f["hist_hcc"] = h.str.contains("hepatocellular").astype(float).values
    f["hist_idc"] = h.str.contains("ductal").astype(float).values
    f["hist_ilc"] = h.str.contains("lobular").astype(float).values
    f["hist_lusc"] = h.str.contains("squamous").astype(float).values
    f["rad_yes"] = (rd == "yes").astype(float); f["rad_no"] = (rd != "yes").astype(float)
    f["male"] = (g == "MALE").astype(float); f["female"] = (g != "MALE").astype(float)
    f["race_white"] = (r == "white").astype(float)
    f["race_black"] = (r == "black or african american").astype(float)
    f["race_asian"] = (r == "asian").astype(float)
    f["race_other"] = (~r.isin(["white", "black or african american", "asian"])).astype(float)
    f["site_breast"] = float(ci == 0); f["site_lung"] = float(ci == 1); f["site_liver"] = float(ci == 2)
    return dict(ids=np.array(ids), mrna=mrna.loc[ids].values.astype(np.float32),
                wsi=wsi.loc[ids].values.astype(np.float32), clin=f[CLIN_FIELDS].values.astype(np.float32),
                stage=stage.loc[ids].values.astype(np.int64))


def load_all(root=ROOT, cache=True):
    path = os.environ.get("MMFL_CACHE", os.path.join(root, "mmfl", "cache.npz"))
    if cache and os.path.exists(path):
        z = np.load(path, allow_pickle=True)
        return {k: z[k] for k in z.files}
    rm = _race_map(root)
    parts = [load_cohort(i, c, rm, root) for i, c in enumerate(COHORTS)]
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
    p = os.path.join(ROOT, "mmfl", "cache.npz")
    if os.path.exists(p):
        os.remove(p)
    d = load_all(cache=True)
    paper = {"BRCA": "851 (155/488/208)", "LUSC": "304 (152/108/44)", "LIHC": "303 (152/77/74)"}
    for i, c in enumerate(COHORTS):
        m = d["cohort"] == i
        print(c, "n =", int(m.sum()), "I/II/III =", [int((d["stage"][m] == k).sum()) for k in (1, 2, 3)],
              "| paper:", paper[c])
    print("multi-class", len(d["stage"]), "binary", int((d["stage"] <= 2).sum()), "| paper 1458 / 1132")
    print("clinical dims:", d["clin"].shape[1])
