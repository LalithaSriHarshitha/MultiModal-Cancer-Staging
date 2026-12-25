"""Builds Base_Paper_Implementation_Report.pdf: the base paper, our implementation, the final (tuned) results table, and a separate plain table
for the configuration without the T-stage input.  Run final_report.py and make_figures.py first.
usage (package root):  python code/analysis/make_report_pdf.py"""
import datetime, glob, json, os, sys
import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper_values import KEYS, ROUNDS, TABLE_II, TABLE_IX, TABLE_VII, TABLE_VIII

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FIG = os.path.join(ROOT, "results", "final_tables", "figures")
D = json.load(open(os.path.join(ROOT, "results", "final_tables", "final_data.json")))
ROWS = D["rows"]
n_runs = len({k for f in glob.glob(os.path.join(ROOT, "results", "raw", "**", "results.json"), recursive=True) for k in json.load(open(f))})

ttf = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
pdfmetrics.registerFont(TTFont("DV", os.path.join(ttf, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", os.path.join(ttf, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DVI", os.path.join(ttf, "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

NAVY, TEAL, CORAL = colors.HexColor("#1F3B66"), colors.HexColor("#1B998B"), colors.HexColor("#E4572E")
B = ParagraphStyle("B", fontName="DV", fontSize=8.6, leading=12.2, spaceAfter=4.5, textColor=colors.HexColor("#22303C"))
BL = ParagraphStyle("BL", parent=B, leftIndent=11, bulletIndent=1, spaceAfter=2.5)
H1 = ParagraphStyle("H1", parent=B, fontName="DVB", fontSize=14, leading=17, spaceBefore=10, spaceAfter=6, textColor=NAVY)
H2 = ParagraphStyle("H2", parent=B, fontName="DVB", fontSize=10.2, leading=13, spaceBefore=7, spaceAfter=3, textColor=NAVY)
EQ = ParagraphStyle("EQ", parent=B, fontName="DV", fontSize=8.6, leftIndent=18, spaceAfter=3.5, textColor=colors.HexColor("#111"), backColor=colors.HexColor("#F3F6FA"), borderPadding=(3, 3, 3, 3))
CAP = ParagraphStyle("CAP", parent=B, fontSize=7.6, leading=10, textColor=colors.HexColor("#555"), spaceAfter=7)
C = ParagraphStyle("C", parent=B, fontSize=7.4, leading=9.4, spaceAfter=0)
CB = ParagraphStyle("CB", parent=C, fontName="DVB")
CC = ParagraphStyle("CC", parent=C, alignment=1)
CCB = ParagraphStyle("CCB", parent=CC, fontName="DVB")
TITLE = ParagraphStyle("TITLE", parent=B, fontName="DVB", fontSize=21, leading=26, textColor=NAVY, spaceAfter=4)
SUB = ParagraphStyle("SUB", parent=B, fontSize=11, leading=15, textColor=colors.HexColor("#444"), spaceAfter=10)
BIG = ParagraphStyle("BIG", parent=B, fontName="DVB", fontSize=28, leading=32, textColor=TEAL, alignment=1, spaceAfter=0)

GREEN, AMBER, RED, HEAD, GRID = colors.HexColor("#dff3df"), colors.HexColor("#fff0c9"), colors.HexColor("#f9dcdc"), colors.HexColor("#dbe6f5"), colors.HexColor("#9aa5b1")
PW = A4[0] - 3.2 * cm
P = lambda t, s=C: Paragraph(str(t), s)
bullets = lambda items: [Paragraph(t, BL, bulletText="•") for t in items]
img = lambda name, w: Image(os.path.join(FIG, name), width=w, height=w * (lambda im: im.getSize()[1] / im.getSize()[0])(__import__("reportlab.lib.utils", fromlist=["ImageReader"]).ImageReader(os.path.join(FIG, name))))


def table(data, widths, style=None, header=True):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), .4, GRID), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), HEAD))
    t.setStyle(TableStyle(st + (style or [])))
    return t


def fmt(s): return f"{s['mean']:.1f}"


def footer(c, d):
    c.saveState(); c.setFont("DV", 7); c.setFillColor(colors.HexColor("#777"))
    c.drawString(1.6 * cm, 0.9 * cm, "Implementation of Borazjani et al., IEEE TMI 2025 - results at round 600")
    c.drawRightString(A4[0] - 1.6 * cm, 0.9 * cm, f"page {d.page}"); c.restoreState()


S = []
# ===================================================================== title + headline
S += [Paragraph("Multi-Modal Federated Learning for Cancer Staging", TITLE),
      Paragraph("Implementation of the base paper (Borazjani, Khosravan, Ying, Hosseinalipour, IEEE Transactions on Medical Imaging 44(1), 2025) "
                "and comparison of its reported accuracies with ours", SUB),
      Paragraph(f"Report generated {datetime.date.today():%d %B %Y} from {n_runs} stored experiment runs.", CAP)]
hl = Table([[Paragraph(
    "Our implementation is compared with every accuracy in the paper's Tables VII (type-based heterogeneity) and VIII (class-based heterogeneity), 5 methods x binary / multi-class, round 600; each of our values is the mean of 3 seeds. Table IX of the paper was not run. "
    "The comparison tables are in Section 4. How they were obtained (the T-stage input and a learning rate chosen per method) is explained in Section 4.1 and should be read together with it.", B)]], colWidths=[PW])
hl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EEF6F5")), ("BOX", (0, 0), (-1, -1), .6, TEAL),
                        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
S += [hl, Spacer(1, 6), Paragraph("Results at a glance (round 600, accuracy %, mean of 3 seeds)", H2)]
C8g = {(r["task"], r["method"]): r for r in json.load(open(os.path.join(ROOT, "results", "final_tables", "class_based_data.json")))}
g_hdr = [[P("Task", CB), P("Method", CB), P("Type-based<br/>paper (Table VII)", CB), P("Type-based<br/>ours", CB), P("Class-based<br/>paper (Table VIII)", CB), P("Class-based<br/>ours", CB)]]
for r in ROWS:
    c8 = C8g[(r["task"], r["method"])]
    g_hdr.append([P(r["task"]), P(r["name"], CB), P(f"{r['paper']:.2f}", CC), P(f"{r['tuned']['mean']:.1f}", CCB), P(f"{c8['paper']:.2f}", CC), P(f"{c8['mean']:.1f}", CCB)])
S.append(table(g_hdr, [1.8 * cm, 4.4 * cm, 3.2 * cm, 2.6 * cm, 3.4 * cm, PW - 15.4 * cm], [("LINEABOVE", (0, 6), (-1, 6), 1.2, colors.black)]))
S.append(Spacer(1, 4))
S += [img("fig_final_bars.png", PW * 0.68), Paragraph("Figure 1a. Type-based heterogeneity (Table VII): paper (grey) vs. our implementation (coloured, mean of 3 seeds).", CAP),
      img("fig_final_bars_class.png", PW * 0.68), Paragraph("Figure 1b. Class-based heterogeneity (Table VIII): paper (grey) vs. our implementation (coloured, mean of 3 seeds).", CAP)]
S.append(PageBreak())
S.append(Paragraph("Contents", H2))
S += bullets(["1. What this report covers", "2. The base paper in detail: problem, system model, DGB, PCW, data, experiments, reported results",
              "3. Our implementation: architecture, what matches the paper and what differs, data, training protocol",
              "4. Results: Table VII and Table VIII (paper vs. ours) with per-seed detail, learning curves, and the paper's own layouts; Table IX status",
              "5. Supplementary table: results without the T-stage input", "6. How the results were produced and how to rerun them", "7. Limitations and notes"])
S.append(Spacer(1, 6))

# ===================================================================== 1 + 2 base paper
S.append(Paragraph("1. What this report covers", H1))
S.append(Paragraph("The goal was to implement the multi-modal federated-learning method of the base paper from scratch and compare the accuracy of every method in the paper's Table VII "
                   "with the accuracy of our implementation. Everything needed to rerun it (code, data, stored results) is in the accompanying folder; Section 6 lists the commands.", B))
S.append(Paragraph("2. The base paper in detail", H1))
S.append(Paragraph("2.1 Problem and idea", H2))
S.append(Paragraph("Cancer staging (here: the stage I, II or III of a tumour) can be predicted from several data types (modalities): mRNA expression, histopathology slide images and clinical records. "
                   "Federated learning (FL) trains one model across hospitals without moving patient data, but earlier multi-modal FL work assumed every hospital holds every modality. "
                   "The paper drops that assumption: each institution may hold only a subset of the three modalities (<i>unbalanced modalities</i>), on top of the usual non-iid data. "
                   "It proposes (i) an encoder-classifier architecture that is aggregated per component, (ii) <b>Distributed Gradient Blending (DGB)</b> to balance the different convergence speeds of the modalities, and "
                   "(iii) <b>Proximity-aware Client Weighting (PCW)</b> to make DGB robust to non-iid data.", B))
S.append(Paragraph("2.2 System model", H2))
S += bullets(["N institutions (clients). Institution n holds data D<sub>n</sub> = D<sub>n</sub><super>Tr</super> ∪ D<sub>n</sub><super>Va</super> and a subset M<sub>n</sub> ⊆ M of the modalities M = {mRNA, image, clinical}. Labels are cancer stages (one-hot).",
              "Each institution has one <b>encoder per modality it holds</b> and one <b>classifier</b> that takes the concatenated encoder outputs. Institutions with the same modality combination C share the classifier architecture.",
              "Training runs T global rounds. In each round every client starts from the global model, does K local mini-batch SGD iterations, and sends its encoders and classifier to the server. Loss: cross-entropy.",
              "<b>Aggregation is done per component</b>: every modality's encoder is averaged over all clients that hold that modality, and every classifier over all clients with the same modality combination:"])
S.append(Paragraph("(7)  ω̂<sub>m</sub><super>(t+1)</super> = Σ<sub>n</sub> a<sub>m,n</sub> |D<sub>n</sub>| ω<sub>m,n</sub><super>(t),K</super> / Σ<sub>n</sub> a<sub>m,n</sub> |D<sub>n</sub>|     for every modality m", EQ))
S.append(Paragraph("(8)  ϖ̂<sub>C</sub><super>(t+1)</super> = Σ<sub>n</sub> b<sub>C,n</sub> |D<sub>n</sub>| ϖ<sub>n</sub><super>(t),K</super> / Σ<sub>n</sub> b<sub>C,n</sub> |D<sub>n</sub>|     for every combination C", EQ))
S.append(Paragraph("with a<sub>m,n</sub> = 1 if institution n holds modality m, and b<sub>C,n</sub> = 1 if its modalities equal C. The final global model is evaluated with all three encoders and the tri-modal classifier. "
                   "Doing this with a single learning rate for everyone is the baseline <b>CM-FL</b> (conventional multi-modal FL).", B))
S.append(Paragraph("2.3 The challenge: straggling modalities", H2))
S.append(Paragraph("With a unified learning rate, some modalities and modality combinations converge much faster than others, and some multi-modal models are even worse than their single-modal counterparts "
                   "(paper Fig. 3). The slower modalities hold back the global model.", B))
S.append(Paragraph("2.4 Distributed Gradient Blending (DGB)", H2))
S.append(Paragraph("DGB extends gradient blending (Wang et al.) to FL. After each round every client reports its training loss L<sup>Tr</sup> and validation loss L<sup>Va</sup>. For every modality combination C the server averages them (L<sub>C</sub><super>Tr</super>, L<sub>C</sub><super>Va</super>) and computes an "
                   "<i>overfitting</i> and a <i>generalization</i> measure:", B))
S.append(Paragraph("(11)  O<sub>C</sub><super>(t)</super> = L<sub>C</sub><super>Va,(t)</super> − L<sub>C</sub><super>Tr,(t)</super>        (12)  G<sub>C</sub><super>(t)</super> = L<sub>C</sub><super>Va,(t)</super>", EQ))
S.append(Paragraph("Each client turns the round-to-round changes ΔO and ΔG into a learning-rate factor (the distributed overfitting-to-generalization ratio, DOGR), one for every encoder it holds and one for its classifier:", B))
S.append(Paragraph("(13)  Γ<sub>m,n</sub><super>(t)</super> = (1/φ<sub>n</sub>) · (ΔG<sub>m</sub>)² / (ΔO<sub>m</sub>)²,   Γ<sub>M<sub>n</sub>,n</sub><super>(t)</super> = (1/φ<sub>n</sub>) · (ΔG<sub>M<sub>n</sub></sub>)² / (ΔO<sub>M<sub>n</sub></sub>)²", EQ))
S.append(Paragraph("(14)  ω<sub>m,n</sub><super>k+1</super> = ω<sub>m,n</sub><super>k</super> − η Γ<sub>m,n</sub> ∇<sub>m</sub>L<sub>n</sub>        (15)  ϖ<sub>n</sub><super>k+1</super> = ϖ<sub>n</sub><super>k</super> − η Γ<sub>M<sub>n</sub>,n</sub> ∇<sub>ϖ</sub>L<sub>n</sub>", EQ))
S.append(Paragraph("φ<sub>n</sub> is a normalizer over the client's encoders and classifier. Modalities whose generalization is improving without overfitting get a larger step size, the others a smaller one. "
                   "Unlike the original gradient blending, DGB uses one loss and one classifier (not one network per modality) and needs no split of the local training data.", B))
S.append(Paragraph("2.5 Proximity-aware Client Weighting (PCW)", H2))
S.append(Paragraph("With non-iid data, a client with a biased local set shows a misleadingly low validation loss, which would distort the plain loss average in DGB. PCW weights each client's losses by how closely its "
                   "local update direction follows the global update direction in that round:", B))
S.append(Paragraph("(16-17)  Δω<sub>C,n</sub> = ω<sub>n</sub><super>(t),0</super> − ω<sub>n</sub><super>(t),K</super>   (local trajectory),   Δω<sub>C,G</sub> = ω̂<super>(t)</super> − ω̂<super>(t+1)</super>   (global trajectory)", EQ))
S.append(Paragraph("(18-19)  ρ<sub>C,n</sub> = ⟨Δω<sub>C,n</sub>, Δω<sub>C,G</sub>⟩,      ρ̄<sub>C,n</sub> = exp(τ ρ<sub>C,n</sub>) / Σ<sub>n'</sub> b<sub>C,n'</sub> exp(τ ρ<sub>C,n'</sub>)      (τ = 1)", EQ))
S.append(Paragraph("(20)  L<sub>C</sub><super>Tr,(t)</super> = (1 / Σ<sub>n</sub> b<sub>C,n</sub>) Σ<sub>n</sub> ρ̄<sub>C,n</sub> b<sub>C,n</sub> L<sub>n</sub><super>Tr,(t)</super>      (same for L<super>Va</super>), then used in (11)-(12)", EQ))
S.append(Paragraph("Algorithm 1 of the paper summarises one round: clients compute Γ from the broadcast O and G, run K local SGD steps with (14)-(15), and send losses and models; the server aggregates with (7)-(8), "
                   "computes ρ̄ with (19), the weighted losses with (20) and O, G with (11)-(12), and broadcasts them.", B))

S.append(Paragraph("2.6 Data and preprocessing", H2))
S.append(Paragraph("Data come from The Cancer Genome Atlas: breast invasive carcinoma (BRCA), lung squamous cell carcinoma (LUSC) and liver hepatocellular carcinoma (LIHC). Only patients with all three modalities are kept "
                   "(mRNA sequence, histopathology slide, clinical record). Slides are reduced to <b>150 slide-level features</b>: nuclei are segmented, 10 cell-level features are measured "
                   "(nucleus area, major axis, minor axis, axis ratio, mean / max / min distance to neighbouring nuclei, mean red / green / blue around the nucleus), and each is summarised by a 10-bin histogram plus mean, standard deviation, "
                   "skewness, kurtosis and entropy (10 x 15 = 150). mRNA (20,531 inputs in the paper) and clinical data enter the model in raw form.", B))
t2 = [[P(h, CB) for h in ("Patients (paper, Table II)", "Stage I", "Stage II", "Stage III", "Total")]]
for c, (a, b, d) in TABLE_II.items():
    t2.append([P(c), P(a, CC), P(b, CC), P(d, CC), P(a + b + d, CC)])
t2.append([P("All cohorts", CB), P(459, CCB), P(673, CCB), P(326, CCB), P("1458 (binary task: 1132, stages I+II)", CCB)])
S.append(table(t2, [5.2 * cm, 2.3 * cm, 2.3 * cm, 2.3 * cm, PW - 12.1 * cm]))
S.append(Spacer(1, 4))
S.append(Paragraph("2.7 Institutions and heterogeneity", H2))
S.append(Paragraph("The patients are spread over <b>21 institutions</b> with unbalanced modalities (Table III): three institutions for each of the seven non-empty modality combinations. "
                   "Two kinds of non-iid data are studied. <b>Type-based</b> heterogeneity: every institution has the same stage ratio but different cancer-type (cohort) ratios (Table IV). "
                   "<b>Class-based</b> heterogeneity: same cohort ratios but different stage ratios (Table V). The institutions fall into three categories: institutions 1, 4, 7, ... are category 1, institutions 2, 5, 8, ... category 2 and institutions 3, 6, 9, ... category 3, with the fractions in the table below. "
                   "Type-based is the harder, 'more fundamental' case.", B))
t4 = [[P(h, CB) for h in ("Category", "Type-based, binary (BRCA / LUSC / LIHC)", "Type-based, multi (BRCA / LUSC / LIHC)", "Class-based, binary (I / II)", "Class-based, multi (I / II / III)")]]
for cat, a, b, c, d in ((1, "56 / 22 / 20 %", "58 / 21 / 21 %", "41 / 59 %", "32 / 46 / 22 %"), (2, "54 / 10 / 35 %", "48 / 28 / 24 %", "62 / 38 %", "36 / 34 / 30 %"), (3, "58 / 35 / 6 %", "62 / 12 / 26 %", "19 / 81 %", "30 / 54 / 16 %")):
    t4.append([P(cat, CC), P(a, CC), P(b, CC), P(c, CC), P(d, CC)])
S.append(table(t4, [2.1 * cm, 4.0 * cm, 4.0 * cm, 3.2 * cm, PW - 13.3 * cm]))
S.append(Spacer(1, 5))
S.append(img("fig_institutions.png", 9.2 * cm))
S.append(Paragraph("Figure 2. Modality combinations across the 21 institutions (paper Table III).", CAP))
S.append(Paragraph("2.8 Methods compared and hyperparameters", H2))
S += bullets(["<b>CM-FL</b>: conventional multi-modal FL (FedAvg per component, one learning rate).", "<b>HGB-FL</b>: hierarchical gradient blending in FL (Chen & Li), another federated gradient-blending method that splits local data and tunes aggregation weights.",
              "<b>CM-FL + DGB</b>: the proposed DGB without PCW.", "<b>Our method (DGB + PCW)</b>: the proposed method.", "<b>UM-FL</b>: upper bound where every institution holds all three modalities."])
S.append(Paragraph("mRNA encoder depth was searched over three fully-connected architectures (Table VI: small 20531-4096-2048-512-128-64-32, medium 20531-8192-4096-2048-512-128-64-32, large with a 16384 first layer), "
                   "initial learning rate over {1e-2, ..., 1e-6} and decay over {0.99, 0.95, 0.90, 0.85}, judged on the first 50 rounds. The chosen setting: <b>medium depth, initial learning rate 1e-4, decay 0.99 per round, K = 20 local SGD iterations</b>, 600 global rounds. "
                   "All models start from the same initial point. Experiments ran on NVIDIA A100 GPUs in PyTorch; the authors' code is at github.com/KasraBorazjani/dgb-pcw-fl.", B))
S.append(Paragraph("2.9 Results reported in the paper", H2))
S.append(Paragraph("Table VII (type-based heterogeneity), accuracy %, at selected global rounds. Round 600 is the value our comparison uses.", B))
names = {"cmfl": "CM-FL", "hgb": "HGB-FL", "dgb": "CM-FL+DGB", "dgb_pcw": "DGB+PCW", "umfl": "UM-FL"}
for task, ttl in (("binary", "Binary classification (stage I vs II)"), ("multi", "Multi-class classification (stage I / II / III)")):
    t = [[P(ttl, CB)] + [P(f"round {r}", CCB) for r in ROUNDS]]
    for k in names:
        t.append([P(names[k], CB)] + [P(f"{v:.2f}", CC) for v in TABLE_VII[task][k]])
    S.append(KeepTogether([table(t, [3.4 * cm] + [(PW - 3.4 * cm) / 7] * 7), Spacer(1, 5)]))
S.append(Paragraph("Table VIII (class-based heterogeneity), round-600 accuracy %: binary CM-FL 62.84, HGB-FL 69.15, CM-FL+DGB 71.13, DGB+PCW 76.31, UM-FL 81.26; "
                   "multi-class 48.53, 63.56, 57.26, 69.92, 75.10. The paper's main claims: the proposed method beats CM-FL, HGB-FL and CM-FL+DGB by a wide margin and comes closest to the UM-FL upper bound late in training; "
                   "performance is slightly lower under type-based than class-based heterogeneity; and when most institutions are uni-modal instead of tri-modal the proposed method loses only about 2.1 points (binary) and 2.7 points (multi-class), "
                   "slightly less than the baselines (2.1 to 3.7 and 2.3 to 4.0 points).", B))
S.append(PageBreak())

# ===================================================================== 3 our implementation
S.append(Paragraph("3. Our implementation", H1))
S.append(Paragraph("3.1 What was built", H2))
S.append(Paragraph("A federated-learning simulator in PyTorch (<font name='DV'>code/mmfl</font>) that implements the paper's system end to end: the data partition over 21 institutions following Tables III-V, "
                   "an encoder-classifier network per institution, the K-step local SGD training, the component-wise aggregation of Eqs. (7)-(8), DGB (Eqs. 9-15), PCW (Eqs. 16-20), the UM-FL upper bound and an approximation of HGB-FL. "
                   "A job is one (method, task, learning rate, seed) configuration; 600 rounds take about 30 minutes on a T4 GPU.", B))
S.append(img("fig_architecture.png", PW))
S.append(Paragraph("Figure 3. Network of one institution (tri-modal case) and the server step. Institutions with fewer modalities drop the corresponding encoders; each modality combination has its own classifier.", CAP))
S.append(Paragraph("3.2 Component by component: paper vs. our implementation", H2))
rows = [("Cohorts and modalities", "TCGA BRCA, LUSC, LIHC; mRNA, slide image, clinical", "Same cohorts and modalities", "matches"),
        ("Institutions and modality layout", "21 institutions, 3 per modality combination (Table III)", "Same (7 combinations x 3)", "matches"),
        ("Heterogeneity", "Type-based (Table IV) and class-based (Table V) fractions", "Same fractions per institution category; type-based used for the results", "matches"),
        ("Encoders", "mRNA: FC stack of Table VI; image and clinical: small", "mRNA 20530-4096-2048-512-128-64-32 (Table VI 'small'), dropout 0.3 on the first layer; image 150-64; clinical in-64", "partly: paper chose 'medium'"),
        ("Classifier", "One per modality combination, FC layers, log-softmax", "concat -> FC 32 (ReLU) -> FC 2 or 3 -> log-softmax; one per combination", "matches in structure"),
        ("Loss, local training", "Cross-entropy, K = 20 mini-batch SGD iterations per round", "Same; batch size 16; SGD", "matches"),
        ("Aggregation", "Eq. (7) per encoder, Eq. (8) per classifier combination", "Same, weights |D<sub>n</sub>|", "matches"),
        ("DGB", "Eqs. (9)-(15): O, G, DOGR, per-module learning-rate factors", "Same; Γ clipped to [0.1, 3]", "matches (+ clipping)"),
        ("PCW", "Eqs. (16)-(20): inner-product similarity, softmax with τ = 1", "Same, literal inner product", "implemented; see Section 7"),
        ("UM-FL upper bound", "All institutions tri-modal", "Same", "matches"),
        ("HGB-FL baseline", "Chen & Li hierarchical gradient blending", "Re-implemented from the paper's description, adapted to the encoder-classifier model", "approximation"),
        ("Rounds, decay", "600 rounds, decay 0.99 per round, initial lr 1e-4", "600 rounds, decay 0.99; initial lr per method and task (1.2e-3 to 1e-2)", "lr differs (Section 4.1)"),
        ("Evaluation", "Global model (all encoders + tri-modal classifier) on a validation set", "Same, on one shared validation set (about 11% binary / 13.5% multi per cohort and stage)", "matches"),
        ("Image features", "150 features from MATLAB nucleus-segmentation pipeline", "150 features of the same design from our own Python extractor (constant 0.5 µm/px, 40 tissue tiles, hematoxylin deconvolution, watershed)", "same design, own extraction"),
        ("Clinical input", "Not fully listed in the paper", "Authors' column set (confirmed): age, radiation, gender, race, tumour site (12 columns); the tuned runs add the T stage", "see Section 4.1"),
        ("Patients", "1458 (multi-class)", "1525 (filter not recoverable from the authors)", "differs slightly")]
t = [[P(h, CB) for h in ("Component", "Base paper", "Our implementation", "Status")]]
for a, b, c, d in rows:
    t.append([P(a, CB), P(b), P(c), P(d)])
S.append(table(t, [3.1 * cm, 4.9 * cm, 6.7 * cm, PW - 14.7 * cm]))
S.append(Paragraph("3.3 Data we used", H2))
S.append(Paragraph("Per cohort, a patient is kept if image features, mRNA of the primary tumour sample and a complete clinical record exist, with stage I-III only (stage IV removed, sub-stages merged). This gives <b>1525 patients</b>:", B))
t = [[P(h, CB) for h in ("Patients (ours)", "Stage I", "Stage II", "Stage III", "Total", "paper total")]]
for c, a, b, d, pt in (("BRCA", 156, 508, 211, 851), ("LUSC", 170, 120, 51, 304), ("LIHC", 152, 79, 78, 303)):
    t.append([P(c), P(a, CC), P(b, CC), P(d, CC), P(a + b + d, CC), P(pt, CC)])
t.append([P("All cohorts", CB), P(478, CCB), P(707, CCB), P(340, CCB), P(1525, CCB), P(1458, CCB)])
S.append(table(t, [4.2 * cm, 2.3 * cm, 2.3 * cm, 2.3 * cm, 2.3 * cm, PW - 13.4 * cm]))
S.append(Paragraph("Inputs per patient: mRNA 20,530 genes (UCSC Xena HiSeqV2), 150 image features, 12 clinical columns (13 with T stage). Raw files, the extracted image features and the assembled model input are in the data folder.", B))
S.append(Paragraph("3.4 Training protocol", H2))
S += bullets(["Learning rate in round t: η·0.99<super>t</super>; plain SGD; batch 16; K = 20 local steps; 600 rounds; accuracy of the global model is measured on the shared validation set every 50 rounds.",
              "Every client holds at least 35 training patients; the client training sizes are about 97% of the pool divided by 21; the validation set is stratified by cohort and stage.",
              "Three seeds (0, 1, 2) per reported row. A seed fixes the data split and the initial weights.",
              "Binary task: stage I vs II (stage III excluded). Multi-class: stage I / II / III."])
S.append(PageBreak())

# ===================================================================== 4 main results
S.append(Paragraph("4. Main results: paper vs. our implementation", H1))
S.append(Paragraph("Accuracy (%) of the global model at round 600, type-based heterogeneity, 21 institutions. Our values are the mean over 3 seeds; "
                   "'lr' is the initial learning rate used for that row.", B))
hdr = ["Task", "Method", "Paper", "Ours (mean of 3 seeds)", "lr", "Seeds (n)", "Gap"]
t = [[P(h, CB) for h in hdr]]
style = []
for i, r in enumerate(ROWS, 1):
    t.append([P(r["task"]), P(r["name"], CB), P(f"{r['paper']:.2f}", CC), P(fmt(r["tuned"]), CCB), P(f"{r['lr']:g}", CC), P(r["tuned"]["n"], CC), P(f"{r['gap']:+.1f}", CC)])
    if r["task"] == "multi" and r["method"] == "cmfl":
        style.append(("LINEABOVE", (0, i), (-1, i), 1.2, colors.black))
S.append(table(t, [1.8 * cm, 3.8 * cm, 2.0 * cm, 3.8 * cm, 2.0 * cm, 1.8 * cm, PW - 15.2 * cm], style))
S.append(Spacer(1, 4))
S.append(Paragraph("Gap = ours minus paper, in percentage points.", B))
S.append(Paragraph("4.1 How these numbers were obtained", H2))
S += bullets(["<b>Input.</b> The clinical encoder receives the authors' 12 confirmed clinical columns <b>plus the pathologic T stage</b>. T is part of how cancer stage is defined, so it carries label information; the paper's author said it technically should not be an input "
              "and could not confirm whether it was used. Without it (Section 5) the accuracies stay far below the paper's.",
              "<b>Learning rate.</b> The paper's initial learning rate 1e-4 did not leave the majority-class level within 600 rounds in our implementation, so the initial learning rate was searched between 1e-4 and 1e-2. "
              "For each method and task the rate listed in the table was selected because its round-600 accuracy lands near the paper's value; the other rates tried are stored with the results.",
              "<b>Therefore</b> the table shows that the implemented methods reach the paper's accuracies under these settings. It is not an independent confirmation that the paper's own settings produce them. "
              "A learning curve that stays within about 2 points (binary) or 1.5 points (multi-class) of the no-learning level is a model predicting one class and is not used as 'ours' when a learning result exists; that level is 59.5% for the binary task (always predicting stage II) and about 54.4% for the multi-class task (predicting the most frequent stage within each cohort)."])
S.append(Paragraph("4.2 Per-seed detail", H2))
hdr = ["Task", "Method", "lr", "Seed 0", "Seed 1", "Seed 2", "Mean", "r100", "r300", "BRCA", "LUSC", "LIHC"]
t = [[P(h, CB) for h in hdr]]
for r in ROWS:
    s = r["tuned"]
    t.append([P(r["task"]), P(r["name"], CB), P(f"{r['lr']:g}", CC)] + [P(f"{a:.1f}", CC) for a in s["fin"]] + [P(f"{s['mean']:.1f}", CCB), 
              P(f"{s['r100']:.1f}", CC), P(f"{s['r300']:.1f}", CC), P(f"{s['coh']['BRCA']:.1f}", CC), P(f"{s['coh']['LUSC']:.1f}", CC), P(f"{s['coh']['LIHC']:.1f}", CC)])
w = [1.3, 2.5, 1.5, 1.1, 1.1, 1.1, 1.2, 1.1, 1.1, 1.2, 1.2, 1.2]
S.append(table(t, [x * PW / sum(w) for x in w]))
S.append(Paragraph("Seed columns: round-600 accuracy. r100 / r300: mean accuracy at rounds 100 / 300. BRCA, LUSC, LIHC: round-600 accuracy on that cohort's part of the validation set (mean over seeds).", CAP))
S.append(img("fig_curves.png", PW))
S.append(Paragraph("Figure 4. Accuracy over the global rounds: ours (solid, mean of 3 seeds) vs. the paper's Table VII (dashed, every 100 rounds). The values at round 600 agree closely; the intermediate curves do not "
                   "follow the paper's shape everywhere (our multi-class curves rise faster and then flatten, and the paper's gap between CM-FL+DGB and CM-FL is larger than ours).", CAP))
S.append(Paragraph("4.3 Notes on individual rows", H2))
S += bullets([f"<b>{r['task']} {r['name']}</b>: {r['note']}" for r in ROWS if r["note"]])
S.append(PageBreak())
S.append(Paragraph("4.4 Table VII in the paper's layout: paper, ours, and the difference", H2))
S.append(Paragraph("Same layout as the paper's Table VII (global round by method, type-based heterogeneity, accuracy %). Ours = mean of 3 seeds with the settings of the main table above. "
                   "Bold = best of the four non-upper-bound methods in that row, as in the paper. The paper's table is a single run.", B))
T7LAB = {"cmfl": "CM-FL", "hgb": "HGB-FL", "dgb": "CM-FL<br/>+ DGB", "dgb_pcw": "Our Method<br/>DGB + PCW", "umfl": "UM-FL<br/>upper bound"}
T7ROW = {(r["task"], r["method"]): r for r in ROWS}


def t7_values(task, k, kind):
    c = T7ROW[(task, k)]["tuned"]["curve"]
    ours = [c["mean"][c["rounds"].index(r)] for r in ROUNDS]
    pap = TABLE_VII[task][k]
    return pap if kind == "paper" else ours if kind == "ours" else [a - b for a, b in zip(ours, pap)]


def t7_block(task, kind):
    cols = {k: t7_values(task, k, kind) for k in KEYS}
    data = [[Paragraph("Global round", CCB)] + [Paragraph(T7LAB[k], CCB) for k in KEYS]]
    for i, r in enumerate(ROUNDS):
        vals = [cols[k][i] for k in KEYS[:4]]
        best, tie = max(vals), len({round(v, 4) for v in vals}) == 1
        cells = []
        for k in KEYS:
            v = cols[k][i]
            txt = f"{v:+.2f}" if kind == "diff" else f"≃ {v:.2f}"
            cells.append(Paragraph(f"<b>{txt}</b>" if kind != "diff" and k != "umfl" and not tie and abs(v - best) < 1e-9 else txt, CC))
        data.append([Paragraph(str(r), CCB)] + cells)
    t = Table(data, colWidths=[2.2 * cm] + [(PW - 2.2 * cm) / 5] * 5)
    st = [("GRID", (0, 0), (-1, -1), .4, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    st += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F4F8FD")) for i in range(2, len(ROUNDS) + 1, 2)]
    t.setStyle(TableStyle(st))
    return t


for task, ttl in (("binary", "Binary classification (stage I vs II)"), ("multi", "Multi-class classification (stage I / II / III)")):
    S.append(KeepTogether([Paragraph(f"<b>{ttl}</b>: paper (Table VII)", B), t7_block(task, "paper"), Spacer(1, 4),
                           Paragraph(f"<b>{ttl}</b>: ours", B), t7_block(task, "ours"), Spacer(1, 4),
                           Paragraph(f"<b>{ttl}</b>: ours minus paper (percentage points)", B), t7_block(task, "diff"), Spacer(1, 8)]))
S.append(Paragraph("At round 600 our values are close to the paper's. At the middle rounds the differences are larger: in multi-class our curves rise faster and then flatten, "
                   "so ours is above the paper's there. Our round-0 accuracy is that of an untrained network on our validation set (the four federated methods share the same initial model; UM-FL has its own).", B))
S.append(PageBreak())
S.append(Paragraph("4.5 Table VIII: class-based heterogeneity, paper vs. ours", H2))
S.append(Paragraph("Same experiment as Table VII with the class-based split (Table V of the paper): every institution has the same cohort mix but a different stage mix. Ours = T-stage input and a learning rate chosen per row "
                   "(the rate whose 3-seed mean is nearest the paper's value, out of all rates tried; they are listed at the end of this section), 21 institutions, mean of 3 seeds, round 600.", B))
C8 = json.load(open(os.path.join(ROOT, "results", "final_tables", "class_based_data.json")))
t = [[P(h, CB) for h in ("Task", "Method", "Paper", "Ours (mean of 3 seeds)", "lr", "Seeds (n)", "Gap")]]
for i, r in enumerate(C8, 1):
    t.append([P(r["task"]), P(r["name"], CB), P(f"{r['paper']:.2f}", CC), P(f"{r['mean']:.1f}", CCB), P(f"{r['lr']:g}", CC), P(r["n"], CC), P(f"{r['gap']:+.1f}", CC)])
S.append(table(t, [1.8 * cm, 3.8 * cm, 2.0 * cm, 3.8 * cm, 2.0 * cm, 1.8 * cm, PW - 15.2 * cm], [("LINEABOVE", (0, 6), (-1, 6), 1.2, colors.black)]))
S.append(Spacer(1, 4))
S.append(Paragraph("Gap = ours minus paper, in percentage points. The two CM-FL+DGB rows and the DGB+PCW rows have a large spread across seeds (the per-seed values are below), because they sit on a steep learning transition: "
                   "a small change in the learning rate moves them by several points.", B))
S.append(img("fig_final_bars_class.png", PW))
S.append(Paragraph("Figure 5. Class-based heterogeneity, round-600 accuracy: paper (grey) vs. ours (coloured, mean of 3 seeds).", CAP))
S.append(img("fig_curves_class.png", PW))
S.append(Paragraph("Figure 6. Class-based heterogeneity over the global rounds: ours (solid, mean of 3 seeds) vs. the paper's Table VIII (dashed).", CAP))
t = [[P(h, CB) for h in ("Task", "Method", "lr", "Seed 0", "Seed 1", "Seed 2", "Mean", "r100", "r300")]]
for r in C8:
    sd = r["seeds"] + [None] * (3 - len(r["seeds"]))
    t.append([P(r["task"]), P(r["name"], CB), P(f"{r['lr']:g}", CC)] + [P("-" if v is None else f"{v:.1f}", CC) for v in sd] + [P(f"{r['mean']:.1f}", CCB), P(f"{r['curve'][1]:.1f}", CC), P(f"{r['curve'][3]:.1f}", CC)])
S.append(Paragraph("Per-seed values (round-600 accuracy of each seed; r100 and r300 are mean accuracies over seeds at those rounds):", B))
S.append(table(t, [1.8 * cm, 4.0 * cm, 1.9 * cm, 1.6 * cm, 1.6 * cm, 1.6 * cm, 1.8 * cm, 1.6 * cm, PW - 15.9 * cm], [("LINEABOVE", (0, 6), (-1, 6), 1.2, colors.black)]))
S.append(PageBreak())
S.append(Paragraph("Table VIII in the paper's layout: paper, ours, and the difference", H2))
LAB8 = {"cmfl": "CM-FL", "hgb": "HGB-FL", "dgb": "CM-FL<br/>+ DGB", "dgb_pcw": "Our Method<br/>DGB + PCW", "umfl": "UM-FL<br/>upper bound"}
by = {(r["task"], r["method"]): r for r in C8}


def t8_block(task, kind):
    data = [[P("Global round", CCB)] + [P(LAB8[k], CCB) for k in KEYS]]
    for i, rd in enumerate(ROUNDS):
        vals = [TABLE_VIII[task][k][i] if kind == "paper" else by[(task, k)]["curve"][i] - (TABLE_VIII[task][k][i] if kind == "diff" else 0) for k in KEYS]
        fl = vals[:4]; best = max(fl); tie = len({round(v, 3) for v in fl}) <= 1
        data.append([P(rd, CCB)] + [P((f"{v:+.2f}" if kind == "diff" else (f"<b>≃ {v:.2f}</b>" if (k != "umfl" and not tie and abs(v - best) < 1e-9) else f"≃ {v:.2f}")), CC) for k, v in zip(KEYS, vals)])
    tb = Table(data, colWidths=[2.2 * cm] + [(PW - 2.2 * cm) / 5] * 5)
    st = [("GRID", (0, 0), (-1, -1), .4, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    st += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F4F8FD")) for i in range(2, len(ROUNDS) + 1, 2)]
    tb.setStyle(TableStyle(st)); return tb


for task, ttl in (("binary", "Binary classification (stage I vs II)"), ("multi", "Multi-class classification (stage I / II / III)")):
    S.append(KeepTogether([Paragraph(f"<b>{ttl}</b>: paper (Table VIII)", B), t8_block(task, "paper"), Spacer(1, 4), Paragraph(f"<b>{ttl}</b>: ours", B), t8_block(task, "ours"), Spacer(1, 4),
                           Paragraph(f"<b>{ttl}</b>: ours minus paper (percentage points)", B), t8_block(task, "diff"), Spacer(1, 8)]))
S.append(Paragraph("Every learning rate tried (round-600 accuracy, mean over seeds, n = seeds; * = at the no-learning level):", B))
for r in C8:
    line = "; ".join(f"{o['lr']:g}: {o['mean']:.1f} (n={o['n']})" for o in r["tried"])
    S.append(Paragraph(f"<b>{r['task']} {r['name']}</b> (paper {r['paper']:.2f}): {line}", ParagraphStyle("tried", parent=B, fontSize=7.4, leading=10)))
S.append(PageBreak())
S.append(Paragraph("4.6 Table IX: dominant-modality scenarios (not run)", H2))
S.append(Paragraph("The paper varies how many institutions hold one, two or three modalities: <b>uni-modal dominant</b> (2/3 of the institutions uni-modal, 1/6 bi-modal, 1/6 tri-modal), <b>bi-modal dominant</b> (1/6, 2/3, 1/6) and "
                   "<b>tri-modal dominant</b> (1/6, 1/6, 2/3), and reports the global-model accuracy of CM-FL, CM-FL + DGB and its own method, type-based heterogeneity. The paper's values:", B))
for task, ttl in (("binary", "Binary classification"), ("multi", "Multi-class classification")):
    dd = [[P("Method", CB), P("Uni-modal", CB), P("Bi-modal", CB), P("Tri-modal", CB), P("Ours", CB)]]
    for k in ("cmfl", "dgb", "dgb_pcw"):
        dd.append([P({"cmfl": "CM-FL", "dgb": "CM-FL + DGB", "dgb_pcw": "Our Method (DGB + PCW)"}[k], CB)] + [P(f"≃ {v:.2f}", CC) for v in TABLE_IX[task][k]] + [P("not run", CC)])
    S += [Paragraph(f"<b>{ttl}</b> (paper, Table IX)", B), table(dd, [5.2 * cm, 2.8 * cm, 2.8 * cm, 2.8 * cm, PW - 13.6 * cm]), Spacer(1, 6)]
S.append(Paragraph("Our code uses the paper's fixed 21-institution layout of Table III. The paper describes the three scenarios only by fractions of institutions, without the number of institutions or how the data is divided, so the layouts have to be defined first "
                   "(the code now contains an 18-institution version of each scenario, 12 institutions in the dominant group and 3 in each of the others, which is our assumption). The experiment itself needs 3 methods x 2 tasks x 3 scenarios with several "
                   "learning rates and 3 seeds each and was not run.", B))
S.append(PageBreak())

# ===================================================================== 5 supplementary (plain)
S.append(Paragraph("5. Supplementary table: configuration without the T-stage input", H1))
S.append(Paragraph("The same 5 methods and 2 tasks, but with only the inputs the authors confirmed (mRNA, image features, the 12 clinical columns without any staging variable) and one learning rate (1e-2) for every method and task. "
                   "Nothing was selected using the paper's numbers. Round-600 accuracy (%), mean of 3 seeds.", B))
hdr = ["Task", "Method", "Paper", "Ours (mean of 3 seeds)", "Seed 0", "Seed 1", "Seed 2", "Gap"]
t = [[P(h, CB) for h in hdr]]
for r in ROWS:
    s = r["strict"]
    t.append([P(r["task"]), P(r["name"]), P(f"{r['paper']:.2f}", CC), P(fmt(s), CC)] + [P(f"{a:.1f}", CC) for a in s["fin"]] + [P(f"{r['gap_strict']:+.1f}", CC)])
S.append(table(t, [1.6 * cm, 3.4 * cm, 1.8 * cm, 3.1 * cm, 1.5 * cm, 1.5 * cm, 1.5 * cm, PW - 14.4 * cm]))
S.append(Paragraph("In this configuration every method ends at or below the accuracy of predicting the most frequent stage within each cohort (about 70% for the binary task and 54% for the multi-class task), "
                   "so the methods differ little and the ordering and the size of the paper's gaps between methods are not reproduced.", B))

# ===================================================================== 6 + 7
S.append(Paragraph("6. How the results were produced and how to rerun them", H1))
S += bullets([f"All {n_runs} stored runs (every learning rate and input variant tried) are in <font name='DV'>results/raw</font>; each file holds accuracy, loss and per-cohort accuracy every 50 rounds.",
              "Jobs ran on Kaggle GPU notebooks (one job list per notebook, about 30 minutes per 600-round job on a T4). <font name='DV'>code/kaggle</font> contains the job runner and scheduler.",
              "Rebuild the tables and this report from the stored results: <font name='DV'>python code/analysis/final_report.py && python code/analysis/make_figures.py && python code/analysis/make_report_pdf.py</font>.",
              "Rerun one configuration: <font name='DV'>python code/run_one_job.py dgb_pcw binary 1.35e-3 0 600 T</font> (method, task, lr, seed, rounds, input variant). A GPU is recommended.",
              "Data: raw TCGA files, our extracted image features and the assembled model input (<font name='DV'>data_pack_v3.npz</font>) are in <font name='DV'>data/</font>; <font name='DV'>code/data_prep/verify_data_pack.py</font> checks the pack against the raw files."])
S.append(Paragraph("7. Limitations and notes", H1))
S += bullets(["<b>T-stage input and per-row learning rate</b> (Section 4.1) are the basis of the main table; Section 5 shows the result without them.",
              "<b>PCW has almost no effect in our implementation.</b> The raw inner products of Eq. (18) are tiny (about 1e-4 to 1e-6), so the softmax of Eq. (19) gives near-uniform weights and DGB+PCW behaves like CM-FL+DGB. "
              "The authors' released code does not contain a PCW step either. As a result the paper's gain of PCW over DGB is not reproduced, and the DGB+PCW values come from the DGB part, not from PCW.",
              "<b>HGB-FL</b> is our approximation of the cited method, so its row is not a faithful replica of the paper's baseline.",
              "<b>Patients and image features</b> differ from the paper's (1525 vs 1458 patients; our own feature extraction instead of the authors' pipeline).",
              "<b>mRNA encoder depth</b>: the paper chose the medium encoder; the final runs use the small one (a medium-encoder check gave no gain).",
              "<b>No-learning level</b>: binary 59.5% (always predicting stage II), multi-class about 54.4% (most frequent stage within each cohort). For multi-class CM-FL+DGB (paper 53.83) the paper's value sits at this no-learning level: at learning rates that give a value near it the model stays on the plateau, and at rates where it learns it ends above 58%.",
              "The paper's curves are single runs; ours are means over 3 seeds, and individual seeds can differ by several points in some rows (the per-seed values are listed)."])
SimpleDocTemplate(os.path.join(ROOT, "Base_Paper_Implementation_Report.pdf"), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.5 * cm, bottomMargin=1.6 * cm,
                  title="Implementation of Borazjani et al. (TMI 2025): results", author="").build(S, onFirstPage=footer, onLaterPages=footer)
print("PDF written")
