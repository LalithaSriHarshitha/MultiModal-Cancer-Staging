"""Tables VII, VIII and IX of the base paper next to our results, in the paper's layout -> Tables_VII_VIII_IX_Comparison.pdf
Table VII : ours = main (tuned) setting, 3 seeds.            Table VIII: ours = main (tuned) setting, class-based, 3 seeds.
Table IX  : not run.     usage (package root): python code/analysis/make_tables_pdf.py   (needs final_report.py to have run)"""
import collections, glob, json, os, re, sys
import matplotlib
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper_values import KEYS, ROUNDS, TABLE_II, TABLE_IX, TABLE_VII, TABLE_VIII

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
D = json.load(open(os.path.join(ROOT, "results", "final_tables", "final_data.json")))
ttf = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
for n, f in (("DV", "DejaVuSans.ttf"), ("DVB", "DejaVuSans-Bold.ttf")):
    pdfmetrics.registerFont(TTFont(n, os.path.join(ttf, f)))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
NAVY = colors.HexColor("#1F3B66")
B = ParagraphStyle("B", fontName="DV", fontSize=8.7, leading=12.2, spaceAfter=4.5, textColor=colors.HexColor("#22303C"))
H1 = ParagraphStyle("H1", parent=B, fontName="DVB", fontSize=14, leading=17, spaceBefore=6, spaceAfter=5, textColor=NAVY)
H2 = ParagraphStyle("H2", parent=B, fontName="DVB", fontSize=10, leading=13, spaceBefore=6, spaceAfter=3, textColor=NAVY)
C = ParagraphStyle("C", parent=B, fontSize=7.8, leading=9.8, spaceAfter=0, alignment=1)
CB = ParagraphStyle("CB", parent=C, fontName="DVB")
CL = ParagraphStyle("CL", parent=C, alignment=0)
CLB = ParagraphStyle("CLB", parent=CL, fontName="DVB")
CAP = ParagraphStyle("CAP", parent=B, fontSize=7.6, textColor=colors.HexColor("#555"))
HEAD, GRID, PALE = colors.HexColor("#CFE2FB"), colors.HexColor("#8aa0b8"), colors.HexColor("#F4F8FD")
PW = A4[0] - 3.2 * cm
LAB = {"cmfl": "CM-FL", "hgb": "HGB-FL", "dgb": "CM-FL<br/>+ DGB", "dgb_pcw": "Our Method<br/>DGB + PCW", "umfl": "UM-FL<br/>upper bound"}
NAME = {"cmfl": "CM-FL", "hgb": "HGB-FL", "dgb": "CM-FL + DGB", "dgb_pcw": "Our Method (DGB + PCW)", "umfl": "UM-FL (upper bound)"}
P = lambda t, s=C: Paragraph(str(t), s)

# ---- our values -----------------------------------------------------------------------------------------------------------------------
row = {(r["task"], r["method"]): r for r in D["rows"]}


def ours_vii(task, k):
    c = row[(task, k)]["tuned"]["curve"]
    return [c["mean"][c["rounds"].index(r)] for r in ROUNDS]


C8 = {(r["task"], r["method"]): r for r in json.load(open(os.path.join(ROOT, "results", "final_tables", "class_based_data.json")))}


def ours_viii(task, k):
    r = C8.get((task, k))
    return None if r is None else (r["curve"], r["n"])


def table_rounds(paper, ours, kind):
    """kind: paper | ours | diff ; ours entries may be None (not run)"""
    data = [[P("Global round", CB)] + [P(LAB[k], CB) for k in KEYS]]
    for i, r in enumerate(ROUNDS):
        cells, vals = [], []
        for k in KEYS:
            if kind == "paper":
                v = paper[k][i]
            elif ours[k] is None:
                v = None
            else:
                v = ours[k][i] - (paper[k][i] if kind == "diff" else 0)
            vals.append(v)
        fl = [v for v in vals[:4] if v is not None]
        best = max(fl) if fl else None
        tie = len({round(v, 4) for v in fl}) == 1
        for k, v in zip(KEYS, vals):
            if v is None:
                cells.append(P("not run", C)); continue
            txt = f"{v:+.2f}" if kind == "diff" else f"≃ {v:.2f}"
            cells.append(P(f"<b>{txt}</b>" if kind != "diff" and k != "umfl" and not tie and abs(v - best) < 1e-9 else txt, C))
        data.append([P(r, CB)] + cells)
    t = Table(data, colWidths=[2.2 * cm] + [(PW - 2.2 * cm) / 5] * 5)
    st = [("GRID", (0, 0), (-1, -1), .4, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6)]
    st += [("BACKGROUND", (0, i), (-1, i), PALE) for i in range(2, len(ROUNDS) + 1, 2)]
    t.setStyle(TableStyle(st))
    return t


S = [P("Base paper Tables VII, VIII and IX compared with our results", ParagraphStyle("T", parent=H1, fontSize=18, leading=22)),
     P("Borazjani et al., IEEE Transactions on Medical Imaging 44(1), 2025. All paper values are transcribed from the paper's tables. Accuracy in %.", B),
     P("Which of our results exist for each table", H1)]
st_rows = [[P(h, CB) for h in ("Paper table", "Experiment", "Our results", "Setting of our results")],
           [P("VII", CB), P("type-based heterogeneity, binary and multi-class"), P("Complete: 5 methods x 2 tasks, 3 seeds, every 50 rounds", CL),
            P("Main results setting: pathologic T stage as an extra clinical input and a learning rate chosen per method (see the report, Section 4.1)", CL)],
           [P("VIII", CB), P("class-based heterogeneity, binary and multi-class"), P("Complete: 5 methods x 2 tasks, 3 seeds, every 100 rounds", CL),
            P("Same main results setting as Table VII: T stage as an extra clinical input and a learning rate chosen per method and task", CL)],
           [P("IX", CB), P("dominant-modality scenarios (uni / bi / tri-modal institutions)", CL), P("<b>Not run.</b> The paper gives only fractions of institutions per scenario; an 18-institution version of each scenario is in the code but was not run.", CL), P("-", CL)]]
t = Table(st_rows, colWidths=[2.0 * cm, 4.2 * cm, 5.6 * cm, PW - 11.8 * cm])
t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
S += [t, Spacer(1, 6)]
S.append(P("Round-600 summary", H2))
hdr = [P(h, CB) for h in ("Experiment", "Method", "Paper", "Ours", "Gap")]
srows = [hdr]
for task in ("binary", "multi"):
    for k in KEYS:
        srows.append([P(f"Table VII, {task}, type-based", CL), P(NAME[k], CL), P(f"{TABLE_VII[task][k][-1]:.2f}"), P(f"{ours_vii(task, k)[-1]:.1f}"), P(f"{ours_vii(task, k)[-1] - TABLE_VII[task][k][-1]:+.1f}")])
for task in ("binary", "multi"):
    for k in KEYS:
        o = ours_viii(task, k)
        srows.append([P(f"Table VIII, {task}, class-based", CL), P(NAME[k], CL), P(f"{TABLE_VIII[task][k][-1]:.2f}"), P("not run" if o is None else f"{o[0][-1]:.1f}"),
                      P("-" if o is None else f"{o[0][-1] - TABLE_VIII[task][k][-1]:+.1f}")])
tt = Table(srows, colWidths=[6.0 * cm, 5.0 * cm, 2.2 * cm, 2.2 * cm, PW - 15.4 * cm], repeatRows=1)
tt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                        ("LINEABOVE", (0, 6), (-1, 6), 1, colors.black), ("LINEABOVE", (0, 11), (-1, 11), 1, colors.black), ("LINEABOVE", (0, 16), (-1, 16), 1, colors.black)]))
S += [tt, P("Table IX: no results of ours (not run). Tables VII and VIII use the same settings (T-stage input, learning rate chosen per row).", CAP), PageBreak()]

# ---- Table VII
S.append(P("Table VII: type-based heterogeneity", H1))
S.append(P("Ours = main results setting (T-stage input, learning rate chosen per method), mean of 3 seeds. Bold = best of the four non-upper-bound methods in that row, as in the paper.", B))
for task, ttl in (("binary", "Binary classification (stage I vs II)"), ("multi", "Multi-class classification (stage I / II / III)")):
    ours = {k: ours_vii(task, k) for k in KEYS}
    S.append(KeepTogether([P(f"<b>{ttl}</b>: paper (Table VII)", B), table_rounds(TABLE_VII[task], ours, "paper"), Spacer(1, 3), P(f"<b>{ttl}</b>: ours", B), table_rounds(TABLE_VII[task], ours, "ours"), Spacer(1, 3),
                           P(f"<b>{ttl}</b>: ours minus paper (percentage points)", B), table_rounds(TABLE_VII[task], ours, "diff"), Spacer(1, 6)]))
S.append(PageBreak())

# ---- Table VIII
S.append(P("Table VIII: class-based heterogeneity", H1))
S.append(P("Ours = main results setting (T-stage input, learning rate chosen per method and task), mean of 3 seeds. Bold = best of the four non-upper-bound methods in that row, as in the paper.", B))
for task, ttl in (("binary", "Binary classification (stage I vs II)"), ("multi", "Multi-class classification (stage I / II / III)")):
    ours = {k: (ours_viii(task, k)[0] if ours_viii(task, k) else None) for k in KEYS}
    S.append(KeepTogether([P(f"<b>{ttl}</b>: paper (Table VIII)", B), table_rounds(TABLE_VIII[task], ours, "paper"), Spacer(1, 3), P(f"<b>{ttl}</b>: ours", B), table_rounds(TABLE_VIII[task], ours, "ours"), Spacer(1, 3),
                           P(f"<b>{ttl}</b>: ours minus paper (percentage points)", B), table_rounds(TABLE_VIII[task], ours, "diff"), Spacer(1, 6)]))
S.append(PageBreak())

# ---- Table IX
S.append(P("Table IX: dominant-modality scenarios, type-based heterogeneity", H1))
S.append(P("The paper varies how many institutions hold one, two or three modalities: <b>uni-modal dominant</b> (2/3 of the institutions uni-modal, 1/6 bi-modal, 1/6 tri-modal), <b>bi-modal dominant</b> (1/6, 2/3, 1/6) and "
           "<b>tri-modal dominant</b> (1/6, 1/6, 2/3), and reports the global-model accuracy of CM-FL, CM-FL + DGB and its own method. The paper's values:", B))
for task, ttl in (("binary", "Binary classification"), ("multi", "Multi-class classification")):
    data = [[P("Method", CB), P("Uni-modal", CB), P("Bi-modal", CB), P("Tri-modal", CB), P("Ours", CB)]]
    for k in ("cmfl", "dgb", "dgb_pcw"):
        data.append([P(NAME[k], CLB)] + [P(f"≃ {v:.2f}") for v in TABLE_IX[task][k]] + [P("not run")])
    t = Table(data, colWidths=[5.2 * cm, 2.8 * cm, 2.8 * cm, 2.8 * cm, PW - 13.6 * cm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    S += [P(f"<b>{ttl}</b> (paper, Table IX)", B), t, Spacer(1, 6)]
S.append(P("Why there are no results of ours: our code uses the fixed 21-institution layout of the paper's Table III. The paper's description of the three scenarios does not state how many institutions "
           "they use or how the data is divided among them, so the layouts would have to be defined before this experiment can be run. Running it needs 3 methods x 2 tasks x 3 scenarios x seeds, "
           "roughly 25 GPU-hours for 3 seeds.", B))
SimpleDocTemplate(os.path.join(ROOT, "Tables_VII_VIII_IX_Comparison.pdf"), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.4 * cm, title="Tables VII-IX: paper vs ours").build(S)
print("written Tables_VII_VIII_IX_Comparison.pdf")
