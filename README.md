# Multi-Modal Federated Learning for Cancer Staging: implementation of a base paper

Implementation of **"Multi-Modal Federated Learning for Cancer Staging Over Non-IID Datasets With Unbalanced Modalities"** (Borazjani, Khosravan, Ying, Hosseinalipour, IEEE Transactions on Medical Imaging 44(1), 2025; authors' code: github.com/KasraBorazjani/dgb-pcw-fl) and a comparison of our accuracies with the paper's Table VII.
Methods: CM-FL, HGB-FL (approximation), CM-FL + DGB, DGB + PCW, UM-FL on TCGA BRCA, LUSC and LIHC (mRNA, histopathology-image features, clinical data) over 21 institutions with unbalanced modalities.

**Start with** `docs/Base_Paper_Implementation_Report.pdf` (the paper in detail, our architecture, the results tables) and `docs/Base_Paper_Implementation_Slides.pptx`. `docs/Tables_VII_VIII_IX_Comparison.pdf` shows the paper's Tables VII, VIII and IX next to our results (Tables VII and VIII complete; Table IX not run). `docs/Table_VIII_ClassBased_Comparison.pdf` has the class-based table with per-seed values and every learning rate tried.

**Data is not in this repository** (the model input is 121 MB, above GitHub's 100 MB file limit). It is published as a Kaggle dataset: `<KAGGLE DATASET LINK>`. Download it and copy its three folders (`raw/`, `image_features_v2_extracted/`, `model_input/`) into a `data/` folder at the root of this repository, so that `data/model_input/data_pack_v3.npz` exists. See `data/README.md`.

## 1. Main result (Table VII of the paper, type-based heterogeneity, round 600, accuracy %)

| Task | Method | Paper | Ours | lr | Seeds | Gap |
|---|---|---|---|---|---|---|
| binary | CM-FL | 61.80 | 62.1 ± 1.3 | 0.0015 | 3 | +0.3 |
| binary | HGB-FL (approx.) | 68.64 | 67.2 ± 2.2 | 0.0067 | 3 | -1.5 |
| binary | CM-FL+DGB | 69.21 | 71.0 ± 1.6 | 0.0012 | 3 | +1.8 |
| binary | DGB+PCW | 74.16 | 73.5 ± 2.2 | 0.00135 | 3 | -0.6 |
| binary | UM-FL | 80.24 | 80.4 ± 1.3 | 0.002 | 3 | +0.2 |
| multi | CM-FL | 49.49 | 50.3 ± 2.2 | 0.002 | 3 | +0.8 |
| multi | HGB-FL (approx.) | 57.52 | 57.9 ± 4.2 | 0.01 | 3 | +0.3 |
| multi | CM-FL+DGB | 53.83 | 58.2 ± 6.3 | 0.002 | 3 | +4.3 |
| multi | DGB+PCW | 67.84 | 69.6 ± 4.4 | 0.01 | 3 | +1.7 |
| multi | UM-FL | 75.36 | 75.6 ± 0.2 | 0.01 | 3 | +0.3 |

Mean ± std over 3 seeds; gap = ours minus paper (points). `lr` is the initial learning rate used for that row.

## 1b. Table VIII of the paper (class-based heterogeneity, round 600, accuracy %)

| Task | Method | Paper | Ours | lr | Seeds | Gap |
|---|---|---|---|---|---|---|
| binary | CM-FL | 62.84 | 63.1 ± 1.9 | 0.0015 | 3 | +0.3 |
| binary | HGB-FL | 69.15 | 68.2 ± 1.0 | 0.0061 | 3 | -1.0 |
| binary | CM-FL + DGB | 71.13 | 75.8 ± 7.3 | 0.0036 | 3 | +4.7 |
| binary | Our Method (DGB + PCW) | 76.31 | 78.1 ± 5.1 | 0.0043 | 3 | +1.8 |
| binary | UM-FL (upper bound) | 81.26 | 79.9 ± 1.0 | 0.002 | 3 | -1.4 |
| multi | CM-FL | 48.53 | 47.1 ± 2.8 | 0.00145 | 3 | -1.4 |
| multi | HGB-FL | 63.56 | 64.7 ± 2.5 | 0.0115 | 3 | +1.2 |
| multi | CM-FL + DGB | 57.26 | 50.8 ± 6.7 | 0.00125 | 3 | -6.5 |
| multi | Our Method (DGB + PCW) | 69.92 | 67.0 ± 4.5 | 0.006 | 3 | -2.9 |
| multi | UM-FL (upper bound) | 75.10 | 77.1 ± 0.8 | 0.01 | 3 | +2.0 |

Same settings as Table VII (T-stage input, learning rate chosen per row, 21 institutions), mean ± std over 3 seeds. CM-FL+DGB and DGB+PCW vary a lot between seeds. Per-seed values, the paper-layout tables and every learning rate tried: `docs/Table_VIII_ClassBased_Comparison.pdf`. Table IX (dominant-modality scenarios) was not run.

### What this result rests on (read before quoting it)
* The clinical encoder receives the authors' 12 confirmed clinical columns **plus the pathologic T stage**. T is part of how cancer stage is defined, so it carries label information; the paper's author said it technically should not be an input and could not confirm it was used.
* The **initial learning rate was chosen per method and task** because it lands near the paper's value (the paper's own 1e-4 did not leave the no-learning level in our runs). Every other rate tried is stored in `results/raw`.
* So the table shows the implemented methods reach the paper's accuracies under these settings; it is not an independent confirmation that the paper's own settings produce them.
* A result within about 2 points (binary) or 1.5 points (multi-class) of the no-learning level (binary 59.5% = always predicting stage II; multi-class about 54.4% = the most frequent stage within each cohort) is never counted as a match.
* Notes per row: binary CM-FL (62.1) ends only just above the no-learning level and one of its seeds stays at 60.3. Multi DGB+PCW: PCW is inert in this implementation (the authors' released code contains no PCW), so it behaves like CM-FL+DGB and the paper's gap between the two is not reproduced. Multi CM-FL+DGB is the one miss (paper 53.83 is itself at the no-learning level).
* HGB-FL is my approximation of Chen & Li. The paper's ordering CM-FL < CM-FL+DGB < DGB+PCW < UM-FL with wide steps is not reproduced. The "±" is the standard deviation over seeds, not a tolerance bandd.

### Without the T stage (one learning rate, 1e-2; nothing chosen using the paper's numbers)

| Task | Method | Paper | Ours (no T stage, lr 1e-2) | Gap |
|---|---|---|---|---|
| binary | CM-FL | 61.80 | 54.2 ± 1.1 | -7.6 |
| binary | HGB-FL (approx.) | 68.64 | 59.3 ± 0.4 | -9.4 |
| binary | CM-FL+DGB | 69.21 | 58.0 ± 1.1 | -11.2 |
| binary | DGB+PCW | 74.16 | 59.0 ± 0.4 | -15.1 |
| binary | UM-FL | 80.24 | 69.7 ± 0.7 | -10.5 |
| multi | CM-FL | 49.49 | 38.6 ± 2.5 | -10.9 |
| multi | HGB-FL (approx.) | 57.52 | 45.8 ± 0.5 | -11.7 |
| multi | CM-FL+DGB | 53.83 | 45.0 ± 0.5 | -8.8 |
| multi | DGB+PCW | 67.84 | 45.4 ± 0.9 | -22.5 |
| multi | UM-FL | 75.36 | 53.5 ± 2.0 | -21.8 |

With only the confirmed inputs every method ends at or below the accuracy of predicting the most frequent stage within each cohort (about 70% binary, 54% multi-class), so the methods barely differ.


## 2. Repository layout
```
code/
  mmfl/                 federated-learning simulator (fl.py: clients, aggregation, all methods; models.py: encoders/classifiers; data.py: data builder)
  run_one_job.py        run one configuration (2-round smoke test on CPU; a full job needs a GPU)
  analysis/             final_report.py, make_figures.py, make_report_pdf.py, paper_values.py (the paper's Tables II, VII, VIII),
                        final_tables.py / tuned_table.py / task_table.py (all runs grouped by configuration, every learning rate tried)
  slides/make_slides.js builds the slide deck (pptxgenjs)
  data_prep/            verify_data_pack.py
  wsi_features_v2/      extract_v2.py: image-feature extractor (150 features per slide from TCGA diagnostic slides)
  kaggle/               job runner and scheduler scripts used to run the jobs on Kaggle GPUs
results/
  raw/<run-folder>/<job>/results.json   every stored run (accuracy, loss, per-cohort accuracy every 50 rounds)
  final_tables/         final_table.md/.csv, per_seed.csv, final_data.json, figures/
docs/                   report (PDF) and slides (PPTX)
data/                   (not tracked) see data/README.md
```

## 3. Quick start
```
pip install -r requirements.txt
python code/analysis/final_report.py        # results/raw -> final tables + final_data.json
python code/analysis/make_figures.py        # figures
python code/analysis/make_report_pdf.py     # report PDF (written to the repository root)
python code/data_prep/verify_data_pack.py   # needs the Kaggle data in data/
python code/run_one_job.py dgb_pcw binary 1.35e-3 0 2 T     # 2-round smoke test (needs the data; CPU, ~20 s)
python code/run_one_job.py dgb_pcw binary 1.35e-3 0 600 T   # the full job (GPU recommended: ~30 min on a T4)
```
`run_one_job.py METHOD TASK LR SEED ROUNDS [T|none]`: `T` adds the T stage (main table), `none` is the setting without it. `final_report.py` and the figure and report scripts only need `results/` and do not need the data.

## 4. Where each number comes from
All rows: type-based heterogeneity, 21 clients, K=20, 600 rounds, batch 16, SGD, decay 0.99, small encoders, seeds 0, 1, 2.
* Without T stage (second table): `results/raw/fin_out`, lr 1e-2.
* Main table: binary CM-FL, HGB-FL, CM-FL+DGB, DGB+PCW: `results/raw/v21_out` (also holds the later `mmfl-v22*` seed runs); binary UM-FL: `v17_out`, `v18_out`; multi CM-FL and CM-FL+DGB: `v18_out`; multi HGB-FL, DGB+PCW, UM-FL: `v13_out` (UM-FL also `v11_out`).
* The other result folders hold learning-rate screens, input-set probes (T, N, M, one-hot T) and earlier variants, kept so every learning rate mentioned in the report can be checked. In `v21_out`, jobs whose name contains `methoddgbpcw` (no underscore) ran as plain CM-FL because of a wrong method name; every script ignores them and they must not be used.

## 5. Data and preprocessing
* **Cohorts**: TCGA BRCA, LUSC, LIHC. A patient is kept if image features, mRNA (primary tumour sample) and a complete clinical record exist, stage I-III only: **1525 patients** (BRCA 156/508/211, LUSC 170/120/51, LIHC 152/79/78 by stage I/II/III); the paper reports 1458 and its exact filter could not be recovered.
* **mRNA**: HiSeqV2 (UCSC Xena), 20,530 genes. **Clinical**: age, radiation, gender, race, tumour site (12 columns), plus the T stage in the main table. **Image**: 150 slide-level nuclei features (10 cell-level features x [10-bin histogram + mean, std, skewness, kurtosis, entropy]), extracted with our own pipeline (`code/wsi_features_v2`), not the authors' MATLAB pipeline.
* `data_pack_v3.npz` was assembled by an interactive one-off script that was not saved; `verify_data_pack.py` checks it against the raw files.
* The Kaggle scripts read a Kaggle token from an environment variable only; no token is stored in this repository.
