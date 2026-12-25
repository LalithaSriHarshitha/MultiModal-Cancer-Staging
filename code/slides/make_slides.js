// Builds Base_Paper_Implementation_Slides.pptx from results/final_tables/final_data.json and the figures.
// usage (package root):  NODE_PATH=<dir with node_modules/pptxgenjs> node code/slides/make_slides.js
const pptxgen = require("pptxgenjs");
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "..", "..");
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "results", "final_tables", "final_data.json")));
const C8 = JSON.parse(fs.readFileSync(path.join(ROOT, "results", "final_tables", "class_based_data.json")));
const T9 = {binary: {cmfl: [60.12,60.56,62.25], dgb: [67.14,68.23,70.83], dgb_pcw: [72.75,73.21,74.82]}, multi: {cmfl: [46.59,47.62,48.85], dgb: [54.27,55.61,58.25], dgb_pcw: [66.43,67.82,69.17]}};
const FIG = (n) => path.join(ROOT, "results", "final_tables", "figures", n);
const imgSize = (n) => { const b = fs.readFileSync(FIG(n)); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };

const NAVY = "1F3B66", TEAL = "1B998B", CORAL = "E4572E", GOLD = "F2B134", INK = "22303C", MUTE = "5B6B7B", PALE = "EEF3F8", WHITE = "FFFFFF", LINE = "C9D2DC";
const HEAD = "Cambria", BODY = "Calibri";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.33 x 7.5 in
pres.title = "Implementation of Borazjani et al. (TMI 2025): results";

const W = 13.33, M = 0.6;
const title = (s, t, sub) => {
  s.addText(t, { x: M, y: 0.35, w: W - 2 * M, h: 0.8, fontFace: HEAD, fontSize: 30, bold: true, color: NAVY, margin: 0, valign: "top", isTextBox: true });
  if (sub) s.addText(sub, { x: M, y: 1.1, w: W - 2 * M, h: 0.4, fontFace: BODY, fontSize: 16, color: MUTE, margin: 0, isTextBox: true });
};
const foot = (s, n) => s.addText(`Implementation of Borazjani et al., IEEE TMI 2025   |   ${n}`, { x: M, y: 7.05, w: W - 2 * M, h: 0.3, fontFace: BODY, fontSize: 10, color: MUTE, margin: 0, isTextBox: true });
const fit = (name, maxW, maxH) => { const { w, h } = imgSize(name); const k = Math.min(maxW / w, maxH / h); return { w: w * k, h: h * k }; };
const bullets = (items, o) => items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 8 } }));
let n = 0;

// 1 ---- title (dark)
let s = pres.addSlide(); n++;
s.background = { color: NAVY };
s.addText("Multi-Modal Federated Learning for Cancer Staging", { x: 0.8, y: 1.3, w: 11.7, h: 1.8, fontFace: HEAD, fontSize: 46, bold: true, color: WHITE, margin: 0, valign: "top", isTextBox: true });
s.addText("Implementing the base paper and matching its reported accuracies", { x: 0.8, y: 3.25, w: 11.7, h: 0.6, fontFace: BODY, fontSize: 24, color: "CADCFC", margin: 0, isTextBox: true });
s.addText("Base paper: Borazjani, Khosravan, Ying, Hosseinalipour. IEEE Transactions on Medical Imaging 44(1), 2025.\nMethods: CM-FL, HGB-FL, CM-FL + DGB, DGB + PCW, UM-FL  |  TCGA BRCA, LUSC, LIHC  |  mRNA, histopathology image, clinical data", { x: 0.8, y: 5.3, w: 11.7, h: 1.2, fontFace: BODY, fontSize: 15, color: "CADCFC", margin: 0, isTextBox: true });
s.addNotes("Opening: the aim of the project was to implement the multi-modal federated learning paper from scratch and reproduce its Table VII accuracies as closely as possible.");

// 2 ---- results at a glance (type-based and class-based)
s = pres.addSlide(); n++;
title(s, "Results at a glance: type-based and class-based", "Accuracy % at round 600, mean of 3 seeds, five methods, binary and multi-class. Details on slides 11 to 16.");
const HH = (t) => ({ text: t, options: { bold: true, fill: { color: NAVY }, color: WHITE, align: "center", fontSize: 13 } });
const gl = [[HH("Task"), HH("Method"), HH("Type-based: paper"), HH("Type-based: ours"), HH("Class-based: paper"), HH("Class-based: ours")]];
D.rows.forEach((r) => {
  const c8 = C8.find((x) => x.task === r.task && x.method === r.method);
  gl.push([{ text: r.task === "binary" ? "binary" : "multi", options: { align: "center" } }, { text: r.name, options: { bold: true } }, { text: r.paper.toFixed(2), options: { align: "center" } },
    { text: r.tuned.mean.toFixed(1), options: { align: "center", bold: true } }, { text: c8.paper.toFixed(2), options: { align: "center" } }, { text: c8.mean.toFixed(1), options: { align: "center", bold: true } }]);
});
s.addTable(gl, { x: M, y: 1.65, w: W - 2 * M, colW: [1.2, 3.4, 2.0, 1.9, 2.0, 1.63], rowH: 0.4, fontFace: BODY, fontSize: 14, color: INK, border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle" });
s.addText("Type-based = Table VII of the paper, class-based = Table VIII. Both use the pathologic T stage as an extra clinical input and a learning rate chosen per row (explained on slide 12).", { x: M, y: 6.4, w: W - 2 * M, h: 0.55, fontFace: BODY, fontSize: 13, italic: true, color: MUTE, margin: 0, isTextBox: true });
foot(s, n);
s.addNotes("Both experiments next to each other: type-based (Table VII) and class-based (Table VIII). Every value is the mean of three seeds.");

// 3 ---- charts for both
s = pres.addSlide(); n++;
title(s, "Paper vs. ours: type-based and class-based", "Round-600 accuracy, mean of 3 seeds");
const q1 = fit("fig_final_bars.png", 12.1, 2.35), q2 = fit("fig_final_bars_class.png", 12.1, 2.35);
s.addText("Type-based (Table VII)", { x: M, y: 1.5, w: 6, h: 0.3, fontFace: HEAD, fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true });
s.addImage({ path: FIG("fig_final_bars.png"), x: (W - q1.w) / 2, y: 1.8, w: q1.w, h: q1.h, altText: "Bars: paper vs ours, type-based, binary and multi-class" });
s.addText("Class-based (Table VIII)", { x: M, y: 4.2, w: 6, h: 0.3, fontFace: HEAD, fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true });
s.addImage({ path: FIG("fig_final_bars_class.png"), x: (W - q2.w) / 2, y: 4.5, w: q2.w, h: q2.h, altText: "Bars: paper vs ours, class-based, binary and multi-class" });
foot(s, n);

// 3 ---- base paper: problem
s = pres.addSlide(); n++;
title(s, "The base paper: unbalanced multi-modal FL");
const cards = [["Problem", "Hospitals hold different data types (mRNA, slide images, clinical records). Earlier multi-modal federated learning assumed every hospital has all of them."],
  ["Idea", "An encoder per modality and a classifier per modality combination, aggregated separately, so any subset of modalities can take part."],
  ["Challenge", "Modalities converge at different speeds under one learning rate, and non-iid data biases the local models."],
  ["Solution", "DGB re-weights each module's learning rate; PCW weights clients by how well their update matches the global update."]];
cards.forEach((c, i) => {
  const x = M + (i % 2) * 6.1, y = 1.6 + Math.floor(i / 2) * 2.55;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.9, h: 2.35, fill: { color: PALE }, line: { color: PALE }, rectRadius: 0.08, objectName: "card" + i });
  s.addText(c[0], { x: x + 0.3, y: y + 0.2, w: 5.3, h: 0.5, fontFace: HEAD, fontSize: 22, bold: true, color: i % 2 ? CORAL : TEAL, margin: 0, isTextBox: true });
  s.addText(c[1], { x: x + 0.3, y: y + 0.8, w: 5.3, h: 1.4, fontFace: BODY, fontSize: 16, color: INK, margin: 0, valign: "top", isTextBox: true });
});
foot(s, n);

// 4 ---- system model
s = pres.addSlide(); n++;
title(s, "System model: 21 institutions, partial modalities");
const f2 = fit("fig_institutions.png", 6.3, 4.6);
s.addImage({ path: FIG("fig_institutions.png"), x: M, y: 1.6, w: f2.w, h: f2.h, altText: "Table of the seven modality combinations over 21 institutions" });
s.addText(bullets([
  "Three institutions for each of the seven modality combinations (paper Table III).",
  "Type-based non-iid: different cancer-type (cohort) ratios per institution. Class-based: different stage ratios.",
  "Per round: K = 20 local SGD steps, then per-component aggregation of encoders (Eq. 7) and classifiers (Eq. 8).",
  "Evaluation: all three encoders and the tri-modal classifier of the global model."]), { x: 7.3, y: 1.7, w: 5.4, h: 4.7, fontFace: BODY, fontSize: 17, color: INK, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 5 ---- DGB + PCW
s = pres.addSlide(); n++;
title(s, "Two key ideas: DGB and PCW");
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: 1.5, w: 5.95, h: 5.2, fill: { color: PALE }, line: { color: PALE }, rectRadius: 0.08, objectName: "dgb card" });
s.addText("DGB: distributed gradient blending", { x: M + 0.3, y: 1.7, w: 5.4, h: 0.5, fontFace: HEAD, fontSize: 19, bold: true, color: TEAL, margin: 0, isTextBox: true });
s.addText(bullets(["Overfitting O = validation loss − training loss; generalization G = validation loss (Eqs. 11-12), averaged per modality combination.",
  "Each module's learning-rate factor Γ = (ΔG)² / (ΔO)², normalized (Eq. 13).",
  "Local update: weights − η Γ × gradient (Eqs. 14-15). Modalities that generalize better get larger steps."]), { x: M + 0.3, y: 2.35, w: 5.4, h: 4.2, fontFace: BODY, fontSize: 16, color: INK, margin: 0, valign: "top", isTextBox: true });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.78, y: 1.5, w: 5.95, h: 5.2, fill: { color: PALE }, line: { color: PALE }, rectRadius: 0.08, objectName: "pcw card" });
s.addText("PCW: proximity-aware client weighting", { x: 7.08, y: 1.7, w: 5.4, h: 0.5, fontFace: HEAD, fontSize: 19, bold: true, color: CORAL, margin: 0, isTextBox: true });
s.addText(bullets(["Local trajectory Δω(n) = weights before − after local training; global trajectory Δω(G) likewise (Eqs. 16-17).",
  "Similarity ρ = ⟨Δω(n), Δω(G)⟩, softmax over clients with the same modality combination (Eqs. 18-19).",
  "Losses in DGB are averaged with these weights (Eq. 20), so biased clients count less."]), { x: 7.08, y: 2.35, w: 5.4, h: 4.2, fontFace: BODY, fontSize: 16, color: INK, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 6 ---- paper results
s = pres.addSlide(); n++;
title(s, "What the paper reports (Table VII, round 600)", "Accuracy %, type-based heterogeneity");
const P7 = { binary: [61.80, 68.64, 69.21, 74.16, 80.24], multi: [49.49, 57.52, 53.83, 67.84, 75.36] };
const hdr = (t) => ({ text: t, options: { bold: true, fill: { color: NAVY }, color: WHITE, align: "center", fontFace: BODY, fontSize: 15 } });
const rowsT = [[hdr("Task"), hdr("CM-FL"), hdr("HGB-FL"), hdr("CM-FL + DGB"), hdr("DGB + PCW"), hdr("UM-FL (upper bound)")]];
for (const t of ["binary", "multi"]) rowsT.push([{ text: t === "binary" ? "Binary (stage I vs II)" : "Multi-class (I / II / III)", options: { bold: true, fontSize: 15 } }].concat(P7[t].map((v, i) => ({ text: v.toFixed(2), options: { align: "center", fontSize: 18, bold: i === 3, color: i === 3 ? CORAL : INK } }))));
s.addTable(rowsT, { x: M, y: 1.8, w: W - 2 * M, colW: [3.2, 1.7, 1.7, 1.9, 1.7, 2.0], rowH: [0.55, 0.7, 0.7], fontFace: BODY, color: INK, border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle", autoPage: false });
s.addText(bullets(["The proposed DGB + PCW beats CM-FL, HGB-FL and CM-FL + DGB by a wide margin and comes closest to the UM-FL upper bound late in training.",
  "Type-based heterogeneity is harder than class-based (paper Table VIII).",
  "With mostly uni-modal institutions the method loses only about 2 to 3 points, less than the baselines."]), { x: M, y: 4.4, w: W - 2 * M, h: 2.3, fontFace: BODY, fontSize: 18, color: INK, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 7 ---- our architecture
s = pres.addSlide(); n++;
title(s, "Our implementation: same encoder-classifier design");
const f3 = fit("fig_architecture.png", 12.1, 3.7);
s.addImage({ path: FIG("fig_architecture.png"), x: (W - f3.w) / 2, y: 1.5, w: f3.w, h: f3.h, altText: "Architecture of one institution: three modality encoders, concatenation, classifier, and the server aggregation step" });
s.addText(bullets(["PyTorch simulator: 21 institutions, K = 20 SGD steps, batch 16, decay 0.99 per round, 600 rounds.",
  "Encoder-classifier network per institution; aggregation per Eqs. (7)-(8); DGB per Eqs. (11)-(15); PCW per Eqs. (16)-(20); UM-FL upper bound."]), { x: M, y: 5.45, w: W - 2 * M, h: 1.4, fontFace: BODY, fontSize: 17, color: INK, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 8 ---- matches vs deviations
s = pres.addSlide(); n++;
title(s, "What matches the paper and what differs");
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: 1.5, w: 5.95, h: 5.2, fill: { color: "E8F6F4" }, line: { color: "E8F6F4" }, rectRadius: 0.08, objectName: "match card" });
s.addText("Matches", { x: M + 0.3, y: 1.7, w: 5.4, h: 0.5, fontFace: HEAD, fontSize: 22, bold: true, color: TEAL, margin: 0, isTextBox: true });
s.addText(bullets(["TCGA BRCA, LUSC, LIHC with mRNA, image and clinical modalities", "21 institutions and the modality layout of Table III", "Type-based and class-based splits of Tables IV and V",
  "Aggregation, DGB and PCW equations; UM-FL upper bound", "600 rounds, K = 20, decay 0.99, one shared validation set"]), { x: M + 0.3, y: 2.35, w: 5.4, h: 4.2, fontFace: BODY, fontSize: 16, color: INK, margin: 0, valign: "top", isTextBox: true });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.78, y: 1.5, w: 5.95, h: 5.2, fill: { color: "FDF0EC" }, line: { color: "FDF0EC" }, rectRadius: 0.08, objectName: "diff card" });
s.addText("Differences", { x: 7.08, y: 1.7, w: 5.4, h: 0.5, fontFace: HEAD, fontSize: 22, bold: true, color: CORAL, margin: 0, isTextBox: true });
s.addText(bullets(["1525 patients instead of 1458; own image-feature extraction", "Learning rate chosen per method (the paper's 1e-4 did not learn in our runs)", "Small mRNA encoder (the paper chose medium)",
  "HGB-FL is our approximation of the cited method", "PCW has almost no effect at our scale"]), { x: 7.08, y: 2.35, w: 5.4, h: 4.2, fontFace: BODY, fontSize: 16, color: INK, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 9 ---- data
s = pres.addSlide(); n++;
title(s, "Data: 1525 TCGA patients, three modalities");
const stats = [["1525", "patients (paper: 1458)"], ["20,530", "mRNA genes per patient"], ["150", "image features per slide"], ["12", "clinical columns (13 with T stage)"]];
stats.forEach((st, i) => {
  const x = M + i * 3.07;
  s.addText(st[0], { x, y: 1.7, w: 2.9, h: 1.1, fontFace: HEAD, fontSize: 48, bold: true, color: i % 2 ? CORAL : TEAL, margin: 0, isTextBox: true });
  s.addText(st[1], { x, y: 2.8, w: 2.9, h: 0.7, fontFace: BODY, fontSize: 15, color: MUTE, margin: 0, valign: "top", isTextBox: true });
});
const dh = (t) => ({ text: t, options: { bold: true, fill: { color: NAVY }, color: WHITE, align: "center", fontSize: 14 } });
s.addTable([[dh("Cohort"), dh("Stage I"), dh("Stage II"), dh("Stage III"), dh("Total"), dh("Paper total")],
  ["BRCA", "156", "508", "211", "875", "851"], ["LUSC", "170", "120", "51", "341", "304"], ["LIHC", "152", "79", "78", "309", "303"],
  [{ text: "All", options: { bold: true } }, { text: "478", options: { bold: true } }, { text: "707", options: { bold: true } }, { text: "340", options: { bold: true } }, { text: "1525", options: { bold: true } }, { text: "1458", options: { bold: true } }]
].map((r, i) => i === 0 ? r : r.map((c, j) => typeof c === "string" ? { text: c, options: { align: j ? "center" : "left" } } : { text: c.text, options: Object.assign({ align: j ? "center" : "left" }, c.options) })),
  { x: M, y: 3.8, w: 8.2, colW: [1.7, 1.3, 1.3, 1.3, 1.3, 1.3], rowH: 0.45, fontFace: BODY, fontSize: 14, color: INK, border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle" });
s.addText("Patients need image features, primary-tumour mRNA and a complete clinical record; stage I to III only. Image features were extracted by our own pipeline (nuclei segmentation, 10 cell-level features, histograms and moments).", { x: 9.1, y: 3.8, w: 3.65, h: 2.4, fontFace: BODY, fontSize: 14, color: MUTE, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 10 ---- main results table
s = pres.addSlide(); n++;
title(s, "Final results: paper vs. our implementation", "Accuracy % at round 600, mean of 3 seeds");
const H = (t) => ({ text: t, options: { bold: true, fill: { color: NAVY }, color: WHITE, align: "center", fontSize: 13 } });
const rr = [[H("Task"), H("Method"), H("Paper"), H("Ours"), H("lr"), H("Gap")]];
D.rows.forEach((r) => {
  rr.push([{ text: r.task === "binary" ? "binary" : "multi", options: { align: "center" } }, { text: r.name, options: { bold: true } }, { text: r.paper.toFixed(2), options: { align: "center" } },
    { text: r.tuned.mean.toFixed(1), options: { align: "center", bold: true } }, { text: String(+r.lr.toPrecision(3)), options: { align: "center" } },
    { text: (r.gap >= 0 ? "+" : "") + r.gap.toFixed(1), options: { align: "center" } }]);
});
s.addTable(rr, { x: M, y: 1.65, w: 8.1, colW: [1.0, 2.3, 1.1, 1.5, 1.2, 1.0], rowH: 0.43, fontFace: BODY, fontSize: 13, color: INK, border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle" });
s.addText([{ text: "How to read the table", options: { fontSize: 18, bold: true, color: NAVY, fontFace: HEAD, breakLine: true } },
  { text: "Gap = ours minus paper, in percentage points. lr = initial learning rate selected for that row.", options: { fontSize: 14, color: INK } }],
  { x: 9.1, y: 1.8, w: 3.65, h: 4.6, fontFace: BODY, margin: 0, valign: "top", paraSpaceAfter: 10, isTextBox: true });
foot(s, n);
s.addNotes("Every row is the mean of three seeds. The learning rate column is the initial learning rate selected for that row.");

// 11 ---- curves + how obtained
s = pres.addSlide(); n++;
title(s, "Learning curves, and how the numbers were obtained");
const f4 = fit("fig_curves.png", 7.9, 4.2);
s.addImage({ path: FIG("fig_curves.png"), x: M, y: 1.5, w: f4.w, h: f4.h, altText: "Accuracy over global rounds, ours (solid) vs paper (dashed), binary and multi-class" });
s.addText("Ours (solid) vs. paper (dashed). Round-600 values agree closely; intermediate curves differ in shape, especially in multi-class.", { x: M, y: 1.5 + f4.h + 0.1, w: 7.9, h: 0.6, fontFace: BODY, fontSize: 12, italic: true, color: MUTE, margin: 0, isTextBox: true });
s.addText([{ text: "How these results were obtained", options: { bold: true, fontSize: 18, color: NAVY, fontFace: HEAD, breakLine: true } }].concat(bullets([
  "The clinical encoder gets the authors' confirmed columns plus the pathologic T stage. T is part of how stage is defined, so it carries label information.",
  "The initial learning rate was selected per method and task because it lands near the paper's value (the paper's own 1e-4 stayed at the no-learning level in our runs).",
  "So the table shows the methods reach the paper's numbers under these settings, not that the paper's own settings reproduce them."]).map((o) => o)),
  { x: 8.8, y: 1.5, w: 3.95, h: 5.3, fontFace: BODY, fontSize: 14, color: INK, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 12 ---- without T
s = pres.addSlide(); n++;
title(s, "Without the T stage: one learning rate (1e-2)", "Only the inputs the authors confirmed; nothing selected using the paper's numbers");
const S2 = [[{ text: "Task", options: { bold: true, fill: { color: NAVY }, color: WHITE, align: "center", fontSize: 13 } }, ...["CM-FL", "HGB-FL", "CM-FL + DGB", "DGB + PCW", "UM-FL"].map((t) => ({ text: t, options: { bold: true, fill: { color: NAVY }, color: WHITE, align: "center", fontSize: 13 } }))]];
for (const t of ["binary", "multi"]) {
  const rs = D.rows.filter((r) => r.task === t);
  S2.push([{ text: (t === "binary" ? "Binary: ours" : "Multi: ours"), options: { bold: true } }].concat(rs.map((r) => ({ text: r.strict.mean.toFixed(1), options: { align: "center" } }))));
  S2.push([{ text: (t === "binary" ? "Binary: paper" : "Multi: paper"), options: { color: MUTE } }].concat(rs.map((r) => ({ text: r.paper.toFixed(2), options: { align: "center", color: MUTE } }))));
}
s.addTable(S2, { x: M, y: 1.9, w: W - 2 * M, colW: [2.6, 1.9, 1.9, 1.9, 1.9, 1.9], rowH: 0.55, fontFace: BODY, fontSize: 16, color: INK, border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle" });
s.addText("Without the T stage every method ends at or below the accuracy of predicting the most frequent stage in each cohort (about 70% binary, 54% multi-class). The methods barely differ and the paper's gaps between them do not appear.", { x: M, y: 4.9, w: W - 2 * M, h: 1.2, fontFace: BODY, fontSize: 17, color: INK, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 13 ---- Table VIII table
s = pres.addSlide(); n++;
title(s, "Table VIII: class-based heterogeneity, paper vs. ours", "Accuracy % at round 600, 21 institutions, mean of 3 seeds");
const r8 = [[H("Task"), H("Method"), H("Paper"), H("Ours"), H("lr"), H("Gap")]];
C8.forEach((r) => {
  r8.push([{ text: r.task === "binary" ? "binary" : "multi", options: { align: "center" } }, { text: r.name, options: { bold: true } }, { text: r.paper.toFixed(2), options: { align: "center" } },
    { text: r.mean.toFixed(1), options: { align: "center", bold: true } }, { text: String(+r.lr.toPrecision(3)), options: { align: "center" } },
    { text: (r.gap >= 0 ? "+" : "") + r.gap.toFixed(1), options: { align: "center" } }]);
});
s.addTable(r8, { x: M, y: 1.65, w: 8.1, colW: [1.0, 2.3, 1.1, 1.5, 1.2, 1.0], rowH: 0.43, fontFace: BODY, fontSize: 13, color: INK, border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle" });
s.addText([{ text: "How to read the table", options: { fontSize: 18, bold: true, color: NAVY, fontFace: HEAD, breakLine: true } },
  { text: "Same setup as Table VII (T-stage input, learning rate chosen per row) with the class-based split: same cohort mix, different stage mix per institution.", options: { fontSize: 14, color: INK, breakLine: true } },
  { text: "The CM-FL + DGB and DGB + PCW rows vary a lot between seeds because they sit on a steep learning transition.", options: { fontSize: 14, color: INK } }],
  { x: 9.1, y: 1.8, w: 3.65, h: 4.8, fontFace: BODY, margin: 0, valign: "top", paraSpaceAfter: 10, isTextBox: true });
foot(s, n);
s.addNotes("Table VIII, class-based heterogeneity. Same method and settings as the type-based table; every row is the mean of three seeds.");

// 14 ---- Table VIII figures
s = pres.addSlide(); n++;
title(s, "Table VIII: round-600 accuracy and learning curves");
const g1 = fit("fig_final_bars_class.png", 12.1, 2.55), g2 = fit("fig_curves_class.png", 12.1, 3.05);
s.addImage({ path: FIG("fig_final_bars_class.png"), x: (W - g1.w) / 2, y: 1.2, w: g1.w, h: g1.h, altText: "Bars: paper vs ours, class-based, binary and multi-class" });
s.addImage({ path: FIG("fig_curves_class.png"), x: (W - g2.w) / 2, y: 3.9, w: g2.w, h: g2.h, altText: "Curves over rounds, ours vs paper, class-based" });
foot(s, n);

// 15 ---- Table IX status
s = pres.addSlide(); n++;
title(s, "Table IX: dominant-modality scenarios (not run)", "Paper values, type-based, accuracy % at round 600");
const h9 = ["Method", "Uni-modal", "Bi-modal", "Tri-modal"].map((t) => H(t));
const nm9 = { cmfl: "CM-FL", dgb: "CM-FL + DGB", dgb_pcw: "Our Method (DGB + PCW)" };
for (const [k, t0] of [["binary", "Binary"], ["multi", "Multi-class"]]) {
  const rows9 = [h9];
  for (const m of ["cmfl", "dgb", "dgb_pcw"]) rows9.push([{ text: nm9[m], options: { bold: true } }].concat(T9[k][m].map((v) => ({ text: v.toFixed(2), options: { align: "center" } }))));
  s.addText(t0, { x: k === "binary" ? M : 6.9, y: 1.65, w: 5.8, h: 0.4, fontFace: HEAD, fontSize: 18, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addTable(rows9, { x: k === "binary" ? M : 6.9, y: 2.1, w: 5.8, colW: [2.5, 1.1, 1.1, 1.1], rowH: 0.45, fontFace: BODY, fontSize: 13, color: INK, border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle" });
}
s.addText(bullets(["The paper defines the scenarios only by fractions of institutions (2/3 of one kind, 1/6 each of the others), not by the number of institutions or how data is split.",
  "The code now has an 18-institution version of each scenario (12 + 3 + 3 institutions), which is our own assumption.",
  "The experiment needs 3 methods x 2 tasks x 3 scenarios, several learning rates and 3 seeds each, and was not run."]), { x: M, y: 4.3, w: W - 2 * M, h: 2.5, fontFace: BODY, fontSize: 16, color: INK, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 16 ---- how we ran it
s = pres.addSlide(); n++;
title(s, "How it was run");
const steps = [["204", "stored experiment runs for Table VII, every learning rate and input variant"], ["3", "seeds for every reported row"], ["~30 min", "per 600-round job on a Kaggle T4 GPU"], ["2 x 10", "tables (VII, VIII) x rows, 3 seeds each"]];
steps.forEach((st, i) => {
  const x = M + i * 3.07;
  s.addText(st[0], { x, y: 1.7, w: 2.9, h: 1.1, fontFace: HEAD, fontSize: 44, bold: true, color: i % 2 ? CORAL : TEAL, margin: 0, isTextBox: true });
  s.addText(st[1], { x, y: 2.8, w: 2.9, h: 0.9, fontFace: BODY, fontSize: 15, color: MUTE, margin: 0, valign: "top", isTextBox: true });
});
s.addText(bullets(["Jobs ran as Kaggle notebooks, one job list per notebook, with a scheduler script to launch and collect them.",
  "The final folder holds the code, raw and extracted data, every stored result, the tables and the report, with commands to rerun a job or rebuild the tables.",
  "Learning rates were screened per method and task; every rate tried is stored with its results."]), { x: M, y: 4.2, w: W - 2 * M, h: 2.5, fontFace: BODY, fontSize: 18, color: INK, margin: 0, valign: "top", isTextBox: true });
foot(s, n);

// 14 ---- limitations + conclusion (dark)
s = pres.addSlide(); n++;
s.background = { color: NAVY };
s.addText("Conclusion and limitations", { x: M, y: 0.4, w: W - 2 * M, h: 0.8, fontFace: HEAD, fontSize: 34, bold: true, color: WHITE, margin: 0, isTextBox: true });
s.addText(bullets(["The full method (aggregation, DGB, PCW, UM-FL, HGB-FL approximation) is implemented and run for Table VII (type-based, slide 11) and Table VIII (class-based, slide 14); both tables list every gap.",
  "The matches depend on the T-stage input and a per-method learning rate; without them the accuracies stay far below the paper's.",
  "PCW has almost no effect in our implementation, so the paper's gain of PCW over DGB is not reproduced.",
  "Table IX (dominant-modality scenarios) was not run; its layouts are only partly specified in the paper.",
  "Patients (1525 vs 1458) and image features differ from the paper's; HGB-FL is an approximation."]).map((o) => ({ text: o.text, options: Object.assign({}, o.options) })), { x: M, y: 1.5, w: W - 2 * M, h: 5.2, fontFace: BODY, fontSize: 19, color: WHITE, margin: 0, valign: "top", isTextBox: true });
s.addNotes("Close with the honest scope: close metrics under the stated settings; the settings matter.");

pres.writeFile({ fileName: path.join(ROOT, "Base_Paper_Implementation_Slides.pptx") }).then((f) => console.log("written", f));
