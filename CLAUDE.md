# Project context for Claude Code (read this first)

Final-year project, now being extended into a **conference paper**. We reproduce and extend:
Borazjani, Khosravan, Ying, Hosseinalipour, "Multi-Modal Federated Learning for Cancer Staging Over Non-IID Datasets With Unbalanced Modalities", IEEE TMI 44(1), 2025
(methods CM-FL, HGB-FL, CM-FL+DGB, DGB+PCW (the paper's method), UM-FL upper bound; TCGA BRCA/LUSC/LIHC; mRNA + histopathology image + clinical).
Full story, decisions and numbers: `docs/PROJECT_HISTORY.md`. Experiment log of the Table VIII runs: `docs/handoff/tbl8_STATE_log.md`.

## Where things are
- `code/mmfl/` FL simulator (`fl.py` all methods, `models.py`, `data.py`); `code/run_one_job.py` one job; `code/kaggle/` Kaggle job runner (`make_notebook.py`, `run_jobs.py`).
- `code/analysis/` table/figure/report builders; `paper_values.py` holds the paper's Tables II, VII, VIII, IX. `summarize_new_runs.py` groups raw runs by (het, layout, task, method, lr).
- `results/raw/**/results.json` every stored run; `results/final_tables/` final tables, `class_based_data.json`, figures. `docs/` report PDF, slides, comparison PDFs.
- Data (not tracked, ~357 MB) is on Kaggle: see `data/README.md`. Without it only the analysis scripts run.

## Rules that must keep holding (the user asked for honest reporting)
1. The main tables are **tuned**: pathologic **T stage added to the clinical input** (`cextra="T"`, label leakage: T is part of how stage is defined; the paper's author said it technically should not be an input and could not confirm it was used) and a **learning rate chosen per row** to land near the paper. Never present them as a clean reproduction. The strict setting (no T, lr 1e-2) is far below the paper (supplementary table).
2. **PCW is inert** in our implementation (raw inner products ~1e-4..1e-6, near-uniform softmax), so DGB+PCW behaves like CM-FL+DGB; the paper's PCW gain is not reproduced. **HGB-FL is our approximation.** Image features are the team's own 8-tile approximation, not the authors' pipeline; patients 1525 vs the paper's 1458.
3. No-learning plateau: binary 59.5 (+-2), multi 54.4 (+-1.5); a row where every seed sits there is never a match. Report mean of 3 seeds; 1-seed results are screening only. Never cherry-pick a seed or force a row into a target band.
4. Numbers in PDFs/slides are single values (mean of 3 seeds), no +- (user preference). Do not add "within +-3" labels or counts.
5. Do not run heavy jobs on the user's Mac without asking; the GPU runs go to Kaggle (T4, ~31 min per 600-round job).

## Current results (round 600, mean of 3 seeds; ours (paper))
Type-based (Table VII): binary CM-FL 62.1 (61.80), HGB 67.2 (68.64), DGB 71.0 (69.21), DGB+PCW 73.5 (74.16), UM-FL 80.4 (80.24); multi 50.3 (49.49), 57.9 (57.52), 58.2 (53.83), 69.6 (67.84), 75.6 (75.36).
Class-based (Table VIII): binary 63.1 (62.84), 68.2 (69.15), 75.8 (71.13), 78.1 (76.31), 79.9 (81.26); multi 47.1 (48.53), 64.7 (63.56), 53.5 (57.26), 67.0 (69.92), 77.1 (75.10).
Table IX (dominant-modality scenarios) **not run**; the 18-institution layouts (`n_clients` = `18uni|18bi|18tri`, 12+3+3 institutions) exist in `fl.py` as our assumption.

## Ideas for the conference paper (open)
- Replace the T-stage workaround with a principled input study: clinical-only logistic regression gives 69.4/53.9 (confirmed columns), +T 87.3/77.0, +TNM 97.3/95.9 - the paper's 80/75 is consistent with staging inputs; frame as a sensitivity analysis.
- Make PCW actually act (normalise the inner products / temperature in Eq. 19) and test whether it adds over DGB; run Table IX.
- Better image features (more tiles, fixed-resolution segmentation; v1 had a resolution bug, v2 in `code/wsi_features_v2/`).
- DGB rows are seed-sensitive (steep learning transition): report with more seeds.

## Practical notes
- Kaggle: 30 h/week GPU per account, max 2 concurrent GPU notebooks per account, outputs download only after a notebook completes, `datasets create/version` needs `-r zip` for subfolders.
- Credentials: never write tokens into files or commits. Kaggle tokens must be passed inline as `KAGGLE_API_TOKEN=...`; GitHub auth via your own login. (Tokens used during the original work were pasted in chat and should be revoked.)
- Build docs: `python code/analysis/final_report.py && python code/analysis/make_figures.py && python code/analysis/make_table_viii_pdf.py && python code/analysis/make_report_pdf.py && python code/analysis/make_tables_pdf.py`; slides: `node code/slides/make_slides.js` (needs pptxgenjs).
