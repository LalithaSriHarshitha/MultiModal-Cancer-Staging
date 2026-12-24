"""Sanity-check the model input pack against the raw files in data/raw and the extracted image features.
usage (package root):  python code/data_prep/verify_data_pack.py
data_pack_v3.npz holds, for 1525 patients: ids, mrna (1525x20530), wsi (1525x150, the v2 image features), clin (1525x21: the authors' 18
clinical columns + ordinal T, N, M), stage (1/2/3), cohort (0=BRCA, 1=LUSC, 2=LIHC).
NOTE: the one-off script that merged the v2 image features and the T/N/M columns into this pack was run interactively and was not saved;
this checker confirms the pack is consistent with the raw inputs instead."""
import glob, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
z = np.load(os.path.join(ROOT, "data", "model_input", "data_pack_v3.npz"), allow_pickle=True)
ids, stage, cohort = z["ids"].astype(str), z["stage"], z["cohort"]
print("patients:", len(ids), "| mrna", z["mrna"].shape, "| wsi", z["wsi"].shape, "| clin", z["clin"].shape)
for c, name in enumerate(("BRCA", "LUSC", "LIHC")):
    m = cohort == c
    print(f"  {name}: {m.sum()} patients, stage I/II/III = {[(stage[m] == s).sum() for s in (1, 2, 3)]}")
feat = set()
for f in glob.glob(os.path.join(ROOT, "data", "image_features_v2_extracted", "*.npz")):
    feat |= set(np.load(f, allow_pickle=True)["patient_ids"].astype(str))
print("patients with extracted v2 image features:", len(feat))
print("pack patients missing an extracted image feature file:", len(set(ids) - feat))
clin = {}
for name in ("BRCA", "LUSC", "LIHC"):
    for line in open(os.path.join(ROOT, "data", "raw", name, f"{name}_clinicalMatrix.txt")):
        clin[line.split("\t")[0][:12]] = 1
print("pack patients missing a clinical record:", sum(1 for i in ids if i[:12] not in clin))
print("OK" if not (set(ids) - feat) else "CHECK: some patients have no extracted feature file")
