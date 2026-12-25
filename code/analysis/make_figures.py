"""Figures for the report and the slides. Reads results/final_tables/final_data.json (written by final_report.py).
usage (package root):  python code/analysis/make_figures.py      -> results/final_tables/figures/*.png"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "results", "final_tables", "figures")
os.makedirs(OUT, exist_ok=True)
D = json.load(open(os.path.join(ROOT, "results", "final_tables", "final_data.json")))

NAVY, TEAL, CORAL, GOLD, GRAY, INK, PALE = "#1F3B66", "#1B998B", "#E4572E", "#F2B134", "#8D99AE", "#22303C", "#EEF3F8"
MCOL = {"cmfl": GRAY, "hgb": GOLD, "dgb": TEAL, "dgb_pcw": CORAL, "umfl": NAVY}
MNAME = {"cmfl": "CM-FL", "hgb": "HGB-FL", "dgb": "CM-FL+DGB", "dgb_pcw": "DGB+PCW", "umfl": "UM-FL"}
MODC = {"mRNA": "#2E86AB", "Image": "#A23B72", "Clinical": "#F18F01"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#888", "axes.spines.top": False, "axes.spines.right": False})


def box(ax, x, y, w, h, text, fc, ec=None, fs=9, tc="white", bold=False, r=0.04):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.005,rounding_size={r}", fc=fc, ec=ec or fc, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc, fontweight="bold" if bold else "normal", linespacing=1.25)


def arrow(ax, p, q, color=INK, lw=1.4):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, color=color, lw=lw))


# ---- 1. architecture of one institution + server aggregation ----------------------------------------------------------
fig, ax = plt.subplots(figsize=(11, 4.6)); ax.set_xlim(0, 11); ax.set_ylim(0, 4.6); ax.axis("off")
ax.text(0.05, 4.4, "Institution n (holds a subset of modalities; the tri-modal case is shown)", fontsize=10.5, color=NAVY, fontweight="bold")
rows = [("mRNA  (20,530 genes)", MODC["mRNA"], "FC 4096-2048-512-128-64-32\n(ReLU, dropout 0.3 on layer 1)"),
        ("Image  (150 nuclei features)", MODC["Image"], "FC 64 (ReLU)"),
        ("Clinical\nage, radiation, gender,\nrace, site\n(+ T stage in tuned runs)", MODC["Clinical"], "FC 64 (ReLU)")]
for i, (lab, c, enc) in enumerate(rows):
    y = 3.0 - i * 1.15
    box(ax, 0.1, y, 2.5, 0.85, lab, c, fs=7.6 if lab.startswith('Clinical') else 8.5, bold=True)
    box(ax, 3.0, y, 2.35, 0.85, "Encoder\n" + enc, "white", ec=c, fs=7.8, tc=INK)
    arrow(ax, (2.6, y + 0.42), (3.0, y + 0.42))
    arrow(ax, (5.35, y + 0.42), (5.95, 2.45 if i == 0 else (2.0 if i == 1 else 1.55)), color=c)
box(ax, 5.95, 1.35, 1.0, 1.35, "concat\nfeatures\n(32+64+64)", PALE, ec=NAVY, fs=8, tc=INK)
arrow(ax, (6.95, 2.02), (7.35, 2.02))
box(ax, 7.35, 1.55, 1.55, 0.95, "Classifier\nFC 32 (ReLU)\nFC 2 or 3", NAVY, fs=8.5, bold=True)
arrow(ax, (8.9, 2.02), (9.3, 2.02))
box(ax, 9.3, 1.55, 1.5, 0.95, "log-softmax\nstage I/II(/III)\ncross-entropy", "white", ec=NAVY, fs=8, tc=INK)
ax.text(7.35, 1.2, "one classifier per modality combination", fontsize=8, color=GRAY)
box(ax, 5.95, 0.02, 4.85, 1.0, "Server, every round:\nFedAvg per encoder (Eq. 7), per classifier combination (Eq. 8)\nDGB: learning-rate factor Gamma per module (Eqs. 11-15)\nPCW: similarity-weighted losses (Eqs. 16-20)",
    CORAL, fs=7.3, bold=True)
fig.savefig(os.path.join(OUT, "fig_architecture.png"), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---- 2. the 21 institutions (paper Table III) --------------------------------------------------------------------------
combos = [("mRNA+Image+Clinical", (1, 1, 1), "1-3"), ("mRNA+Image", (1, 1, 0), "4-6"), ("mRNA+Clinical", (1, 0, 1), "7-9"),
          ("Image+Clinical", (0, 1, 1), "10-12"), ("mRNA only", (1, 0, 0), "13-15"), ("Image only", (0, 1, 0), "16-18"), ("Clinical only", (0, 0, 1), "19-21")]
fig, ax = plt.subplots(figsize=(7.4, 3.9)); ax.set_xlim(0, 7.4); ax.set_ylim(0, 3.9); ax.axis("off")
for j, (m, c) in enumerate(MODC.items()):
    ax.add_patch(Rectangle((1.9 + j * 0.9, 3.45), 0.8, 0.3, fc=c, ec=c)); ax.text(2.3 + j * 0.9, 3.6, m, ha="center", va="center", fontsize=8, color="white", fontweight="bold")
ax.text(5.15, 3.6, "institutions", fontsize=8.5, color=NAVY, fontweight="bold")
for i, (name, bits, ids) in enumerate(combos):
    y = 3.0 - i * 0.46
    ax.text(0.05, y + 0.14, name, fontsize=8.5, va="center", color=INK)
    for j, (b, c) in enumerate(zip(bits, MODC.values())):
        ax.add_patch(Rectangle((1.9 + j * 0.9, y), 0.8, 0.3, fc=c if b else "#F1F1F1", ec="#BBB" if not b else c))
        ax.text(2.3 + j * 0.9, y + 0.14, "yes" if b else "-", ha="center", va="center", fontsize=8, color="white" if b else "#AAA")
    ax.text(5.15, y + 0.14, ids, fontsize=8.5, va="center", color=INK)
fig.savefig(os.path.join(OUT, "fig_institutions.png"), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---- 3. learning curves: paper vs ours ---------------------------------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(11, 4.3))
for ax, task, ttl in ((axs[0], "binary", "Binary (stage I vs II)"), (axs[1], "multi", "Multi-class (stage I / II / III)")):
    for r in [x for x in D["rows"] if x["task"] == task]:
        c = MCOL[r["method"]]
        ax.plot(range(0, 601, 100), r["paper_curve"], ls="--", marker="o", ms=4, color=c, lw=1.3, alpha=0.9)
        ax.plot(r["tuned"]["curve"]["rounds"], r["tuned"]["curve"]["mean"], color=c, lw=2.0)
    ax.set_title(ttl, color=NAVY, fontweight="bold", fontsize=11); ax.set_xlabel("global round"); ax.set_ylabel("accuracy (%)"); ax.grid(alpha=0.25)
handles = [plt.Line2D([], [], color=MCOL[k], lw=2.4, label=MNAME[k]) for k in MCOL] + [
    plt.Line2D([], [], color="#555", lw=2, label="ours (mean of 3 seeds)"), plt.Line2D([], [], color="#555", lw=1.3, ls="--", marker="o", ms=4, label="paper, Table VII")]
fig.legend(handles=handles, loc="lower center", ncol=7, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.04))
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(os.path.join(OUT, "fig_curves.png"), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---- 4. final accuracy at round 600: paper vs ours ---------------------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(11, 4.0), sharey=False)
for ax, task, ttl in ((axs[0], "binary", "Binary"), (axs[1], "multi", "Multi-class")):
    rs = [x for x in D["rows"] if x["task"] == task]
    xs = range(len(rs))
    ax.bar([x - 0.2 for x in xs], [r["paper"] for r in rs], 0.4, color="#C9D2DC", label="paper (Table VII)")
    ax.bar([x + 0.2 for x in xs], [r["tuned"]["mean"] for r in rs], 0.4, yerr=[r["tuned"]["std"] for r in rs], color=[MCOL[r["method"]] for r in rs],
           error_kw=dict(ecolor="#333", lw=1, capsize=2), label="ours")
    for x, r in zip(xs, rs):
        ax.text(x - 0.2, r["paper"] + 1, f"{r['paper']:.1f}", ha="center", fontsize=7.5, color="#555")
        ax.text(x + 0.2, r["tuned"]["mean"] + r["tuned"]["std"] + 1, f"{r['tuned']['mean']:.1f}", ha="center", fontsize=7.5, color=INK, fontweight="bold")
    ax.set_xticks(list(xs)); ax.set_xticklabels([MNAME[r["method"]] for r in rs], fontsize=8.5); ax.set_ylim(30, 92); ax.set_ylabel("accuracy at round 600 (%)")
    ax.set_title(ttl, color=NAVY, fontweight="bold", fontsize=11); ax.grid(axis="y", alpha=0.25)
axs[0].legend(frameon=False, fontsize=8.5, loc="upper left")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_final_bars.png"), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---- 5. class-based (Table VIII): curves and final bars ----------------------------------------------------------------------
cpath = os.path.join(ROOT, "results", "final_tables", "class_based_data.json")
if os.path.exists(cpath):
    C8 = json.load(open(cpath))
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.3))
    for ax, task, ttl in ((axs[0], "binary", "Binary (stage I vs II), class-based"), (axs[1], "multi", "Multi-class (stage I / II / III), class-based")):
        for r in [x for x in C8 if x["task"] == task]:
            c = MCOL[r["method"]]
            ax.plot(range(0, 601, 100), r["paper_curve"], ls="--", marker="o", ms=4, color=c, lw=1.3, alpha=0.9)
            ax.plot(range(0, 601, 100), r["curve"], color=c, lw=2.0)
        ax.set_title(ttl, color=NAVY, fontweight="bold", fontsize=11); ax.set_xlabel("global round"); ax.set_ylabel("accuracy (%)"); ax.grid(alpha=0.25)
    handles = [plt.Line2D([], [], color=MCOL[k], lw=2.4, label=MNAME[k]) for k in MCOL] + [
        plt.Line2D([], [], color="#555", lw=2, label="ours (mean of 3 seeds)"), plt.Line2D([], [], color="#555", lw=1.3, ls="--", marker="o", ms=4, label="paper, Table VIII")]
    fig.legend(handles=handles, loc="lower center", ncol=7, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(OUT, "fig_curves_class.png"), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(11, 4.0))
    for ax, task, ttl in ((axs[0], "binary", "Binary, class-based"), (axs[1], "multi", "Multi-class, class-based")):
        rs = [x for x in C8 if x["task"] == task]; xs = range(len(rs))
        ax.bar([x - 0.2 for x in xs], [r["paper"] for r in rs], 0.4, color="#C9D2DC", label="paper (Table VIII)")
        ax.bar([x + 0.2 for x in xs], [r["mean"] for r in rs], 0.4, yerr=[r["std"] for r in rs], color=[MCOL[r["method"]] for r in rs], error_kw=dict(ecolor="#333", lw=1, capsize=2), label="ours")
        for x, r in zip(xs, rs):
            ax.text(x - 0.2, r["paper"] + 1, f"{r['paper']:.1f}", ha="center", fontsize=7.5, color="#555")
            ax.text(x + 0.2, r["mean"] + r["std"] + 1, f"{r['mean']:.1f}", ha="center", fontsize=7.5, color=INK, fontweight="bold")
        ax.set_xticks(list(xs)); ax.set_xticklabels([MNAME[r["method"]] for r in rs], fontsize=8.5); ax.set_ylim(30, 95); ax.set_ylabel("accuracy at round 600 (%)")
        ax.set_title(ttl, color=NAVY, fontweight="bold", fontsize=11); ax.grid(axis="y", alpha=0.25)
    axs[0].legend(frameon=False, fontsize=8.5, loc="upper left"); fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_final_bars_class.png"), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)
print("figures written to", OUT, os.listdir(OUT))
