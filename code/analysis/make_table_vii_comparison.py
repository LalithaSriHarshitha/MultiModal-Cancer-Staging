"""Table VII in the paper's own layout (global round x method, binary and multi-class), ours next to the paper's, plus the difference.
usage (package root): python code/analysis/make_table_vii_comparison.py   [needs final_report.py to have run]
writes Table_VII_Comparison.pdf and results/final_tables/table_vii_comparison.md"""
import json, os, sys
import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper_values import ROUNDS, TABLE_VII, KEYS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
D = json.load(open(os.path.join(ROOT, "results", "final_tables", "final_data.json")))
ttf = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
pdfmetrics.registerFont(TTFont("DV", os.path.join(ttf, "DejaVuSans.ttf"))); pdfmetrics.registerFont(TTFont("DVB", os.path.join(ttf, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
NAVY = colors.HexColor("#1F3B66")
B = ParagraphStyle("B", fontName="DV", fontSize=8.6, leading=12, spaceAfter=4)
H = ParagraphStyle("H", parent=B, fontName="DVB", fontSize=12.5, leading=16, textColor=NAVY, spaceBefore=4, spaceAfter=4)
C = ParagraphStyle("C", parent=B, fontSize=7.6, leading=9.6, spaceAfter=0, alignment=1)
CB = ParagraphStyle("CB", parent=C, fontName="DVB")
CAP = ParagraphStyle("CAP", parent=B, fontSize=7.6, textColor=colors.HexColor("#555"))
HEAD, GRID = colors.HexColor("#CFE2FB"), colors.HexColor("#8aa0b8")
LABEL = {"cmfl": "CM-FL", "hgb": "HGB-FL", "dgb": "CM-FL<br/>+ DGB", "dgb_pcw": "Our Method<br/>DGB+PCW", "umfl": "UM-FL<br/>upper bound"}
row = {(r["task"], r["method"]): r for r in D["rows"]}


def ours(task, k):
    c = row[(task, k)]["tuned"]["curve"]
    return [c["mean"][c["rounds"].index(r)] for r in ROUNDS]


def block(task, kind):
    """kind: paper | ours | diff"""
    cols = {k: (TABLE_VII[task][k] if kind == "paper" else ours(task, k) if kind == "ours" else [a - b for a, b in zip(ours(task, k), TABLE_VII[task][k])]) for k in KEYS}
    data = [[Paragraph("Round", CB)] + [Paragraph(LABEL[k], CB) for k in KEYS]]
    for i, r in enumerate(ROUNDS):
        best = max(cols[k][i] for k in KEYS[:4]); tie = len({round(cols[k][i], 4) for k in KEYS[:4]}) == 1           # bold = best of the four non-upper-bound methods (as in the paper)
        cells = []
        for k in KEYS:
            v = cols[k][i]
            txt = f"{v:+.2f}" if kind == "diff" else f"≃ {v:.2f}"
            cells.append(Paragraph(f"<b>{txt}</b>" if (kind != "diff" and k != "umfl" and not tie and abs(v - best) < 1e-9) else txt, C))
        data.append([Paragraph(str(r), CB)] + cells)
    t = Table(data, colWidths=[2.0 * cm] + [2.2 * cm] * 5)
    st = [("GRID", (0, 0), (-1, -1), .5, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    st += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#EAF2FD")) for i in range(2, len(ROUNDS) + 1, 2)]
    t.setStyle(TableStyle(st))
    return t


S = [Paragraph("Table VII: accuracy (%) of the methods throughout the global aggregations, type-based heterogeneity", H),
     Paragraph("Same layout as the paper's Table VII. 'Paper' is the table printed in the paper; 'Ours' is our implementation (mean of 3 seeds, settings of the main results table: T-stage input and a learning rate chosen per method, see the report). "
               "Bold = best of the four non-upper-bound methods in that row, as in the paper.", B)]
for task, ttl in (("binary", "Binary classification (stage I vs II)"), ("multi", "Multi-class classification (stage I / II / III)")):
    S.append(Paragraph(ttl, H))
    side = Table([[Paragraph("Paper (Table VII)", B), Paragraph("Ours", B)], [block(task, "paper"), block(task, "ours")]], colWidths=[13.2 * cm, 13.2 * cm])
    side.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    S.append(side); S.append(Spacer(1, 6))
    S.append(Paragraph("Difference, ours minus paper (percentage points)", B)); S.append(block(task, "diff"))
    S.append(PageBreak())
S.append(Paragraph("Reading the comparison", H))
for t in ["Round 600 is the comparison used in the report: the gaps to the paper are listed in the main results table of the report.",
          "Our round-0 accuracy is the accuracy of an untrained network on our validation set, so it differs from the paper's round-0 value (52.34 binary, 36.52 multi-class). The four federated methods start from the same model; UM-FL has its own initial model.",
          "At intermediate rounds the differences are larger than at round 600: in multi-class our curves rise faster and then flatten, so ours is above the paper's in the middle of training. The comparison at round 600 is the one the learning rates were selected on.",
          "The paper's table shows one run; ours is the mean of 3 seeds, with standard deviations up to about 6 points in some multi-class rows (see the report)."]:
    S.append(Paragraph("• " + t, B))
SimpleDocTemplate(os.path.join(ROOT, "Table_VII_Comparison.pdf"), pagesize=landscape(A4), leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.2 * cm, bottomMargin=1.2 * cm).build(S)

md = []
for task in ("binary", "multi"):
    md.append(f"### {task}: ours / paper / difference (rounds {ROUNDS})")
    for k in KEYS:
        o, p = ours(task, k), TABLE_VII[task][k]
        md.append(f"* {LABEL[k].replace('<br/>', ' ')}: ours {[round(x, 2) for x in o]}; paper {p}; diff {[round(a - b, 2) for a, b in zip(o, p)]}")
open(os.path.join(ROOT, "results", "final_tables", "table_vii_comparison.md"), "w").write("\n".join(md) + "\n")
print("written Table_VII_Comparison.pdf")
