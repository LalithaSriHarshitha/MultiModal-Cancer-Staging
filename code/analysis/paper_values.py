"""Numbers printed in the base paper (Borazjani et al., IEEE TMI 2025), transcribed from its Tables II, VII and VIII.
Rounds are global aggregation steps 0, 100, ..., 600. Columns: CM-FL, HGB-FL, CM-FL+DGB, DGB+PCW ("Our Method"), UM-FL."""
ROUNDS = [0, 100, 200, 300, 400, 500, 600]
KEYS = ["cmfl", "hgb", "dgb", "dgb_pcw", "umfl"]

TABLE_VII = {   # type-based heterogeneity
    "binary": {"cmfl": [52.34, 62.92, 59.55, 62.92, 61.80, 64.04, 61.80],
               "hgb": [52.34, 62.39, 63.25, 64.10, 65.81, 67.52, 68.64],
               "dgb": [52.34, 63.34, 63.64, 64.24, 66.43, 67.13, 69.21],
               "dgb_pcw": [52.34, 61.80, 64.04, 68.54, 71.91, 74.16, 74.16],
               "umfl": [52.34, 69.32, 73.38, 76.24, 79.46, 79.46, 80.24]},
    "multi": {"cmfl": [36.52, 41.69, 44.26, 46.58, 47.52, 47.82, 49.49],
              "hgb": [36.52, 49.32, 55.14, 56.17, 56.83, 57.14, 57.52],
              "dgb": [36.52, 46.26, 48.25, 49.63, 52.36, 53.64, 53.83],
              "dgb_pcw": [36.52, 49.93, 58.63, 64.32, 66.24, 67.35, 67.84],
              "umfl": [36.52, 54.74, 63.18, 68.25, 72.85, 74.47, 75.36]}}

TABLE_VIII = {  # class-based heterogeneity
    "binary": {"cmfl": [52.34, 53.58, 57.13, 62.43, 65.24, 64.04, 62.84],
               "hgb": [52.34, 63.14, 64.35, 64.66, 66.73, 68.65, 69.15],
               "dgb": [52.34, 65.46, 67.18, 68.12, 69.57, 70.43, 71.13],
               "dgb_pcw": [52.34, 63.48, 66.80, 68.23, 73.28, 76.24, 76.31],
               "umfl": [52.34, 70.58, 75.23, 78.45, 79.75, 80.34, 81.26]},
    "multi": {"cmfl": [36.52, 43.14, 47.23, 47.23, 47.82, 48.53, 48.53],
              "hgb": [36.52, 51.37, 56.29, 58.34, 62.04, 63.18, 63.56],
              "dgb": [36.52, 46.83, 53.82, 55.72, 51.93, 56.72, 57.26],
              "dgb_pcw": [36.52, 55.32, 60.82, 64.17, 66.82, 68.39, 69.92],
              "umfl": [36.52, 56.82, 63.43, 69.72, 72.55, 74.28, 75.10]}}

FINAL_VII = {t: {k: v[-1] for k, v in d.items()} for t, d in TABLE_VII.items()}   # round-600 values used for the comparison

TABLE_II = {"BRCA": (155, 488, 208), "LUSC": (152, 108, 44), "LIHC": (152, 77, 74)}   # stage I / II / III patients

# Table IX: global model accuracy (%) per dominant-modality scenario, type-based heterogeneity (columns: uni-modal, bi-modal, tri-modal dominant)
TABLE_IX = {"binary": {"cmfl": [60.12, 60.56, 62.25], "dgb": [67.14, 68.23, 70.83], "dgb_pcw": [72.75, 73.21, 74.82]},
            "multi": {"cmfl": [46.59, 47.62, 48.85], "dgb": [54.27, 55.61, 58.25], "dgb_pcw": [66.43, 67.82, 69.17]}}
