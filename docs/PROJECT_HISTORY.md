# Project history and hand-off (curated from the working sessions, 22-25 Dec)

This is a written summary, not a raw transcript (the raw chat contained credentials, so it is deliberately not stored). Read `CLAUDE.md` first.

## Goal
Implement the base paper (Borazjani et al., IEEE TMI 2025) and get metrics close to its Tables VII (type-based non-iid), VIII (class-based non-iid) and IX (dominant-modality scenarios) for 5 methods, binary (stage I vs II) and multi-class (I/II/III), TCGA BRCA/LUSC/LIHC, 21 institutions (Table III layout), K=20 clients per round, 600 rounds.

## What was built
- A federated simulator with per-modality encoders (small mRNA encoder, image-feature and clinical encoders), per-component aggregation (Eqs. 7-8), DGB (Eqs. 11-15, gamma clipped to [0.1, 3]), PCW (Eqs. 18-19, inert in practice), an HGB-FL approximation and the UM-FL upper bound. SGD, lr decay 0.99, batch 16.
- Kaggle pipeline: job JSON -> generated notebook (`code/kaggle/make_notebook.py`) -> push -> download `results.json`. ~31 min per 600-round job on a T4.
- Report (PDF), slides (PPTX), comparison PDFs, tables and figures, all rebuilt from `results/` by the scripts in `code/analysis/`.

## Key findings (why the setup looks the way it does)
1. With the authors' confirmed clinical columns, every method ends at the "majority stage within cohort" rate (about 70 binary, 54 multi-class); the methods barely differ. Within-cohort AUC for stage from mRNA/clinical/image is only 0.54-0.64.
2. Clinical-only logistic regression: 18 columns 69.4/53.9; +T 87.3/77.0; +N 75.0/70.0; +T,N,M 97.3/95.9. The paper's 80.2/75.4 (UM-FL) is consistent with staging inputs. The paper's author (Kasra Borazjani) replied that T/N/M may have been inputs, he is not sure, and technically they should not be ("if it gives you the right answer, go for it").
3. So the **main tables use the T stage plus a per-row learning rate**; this is labelled TUNED everywhere. The strict setting (no T, lr 1e-2) is the supplementary table (far below the paper). The paper's lr 1e-4 did not leave the no-learning level in 600 rounds in our implementation.
4. PCW is inert (see CLAUDE.md); the paper's PCW > DGB gap is not reproduced. HGB-FL is an approximation.
5. DGB rows sit on a steep learning transition: single seeds differ by up to ~15 points (e.g. binary class-based DGB at 3.6e-3: 65.6 / 82.4 / 79.4). That is why every reported value is a 3-seed mean.

## How the tuned rows were found
Screen at seed 0 -> bracket the learning rate (x0.8, x1.25) -> refine -> run seeds 1 and 2 for promising rates -> choose, per (task, method), the rate whose 3-seed mean is nearest the paper's round-600 value, excluding rows where every seed is at the no-learning plateau. Every rate tried is listed in `docs/Table_VIII_ClassBased_Comparison.pdf` (last page) and stored in `results/raw/`. Because the rate is chosen against the paper's numbers, closeness is by construction, not independent confirmation.

## Final numbers
See `CLAUDE.md` (both tables) and `results/final_tables/`. Class-based binary CM-FL+DGB (75.8 vs 71.13) and multi-class CM-FL+DGB (53.5 vs 57.26) are the rows furthest from the paper; they were accepted as is (the user decided to stop searching for the binary one).

## Not done / open
- Table IX not run (needs ~54 jobs: 3 methods x 2 tasks x 3 scenarios x lr search x 3 seeds). The paper gives only fractions (2/3, 1/6, 1/6) of uni/bi/tri-modal institutions; our 18-institution layouts are an assumption.
- Data package (357 MB) must be uploaded to Kaggle by the user; `data/README.md` and the main README have `<KAGGLE DATASET LINK>` placeholders to fill in.
- Ideas for the conference paper are listed in `CLAUDE.md`.

## Working conventions with the user
- Honest reporting beats matching the paper; never present tuned rows as a clean reproduction; never count a plateau as a match.
- Single values (mean of 3 seeds) in documents, no +- and no "within +-3" labels.
- Ask before pushing to GitHub or running heavy local jobs; credentials never go into files.
