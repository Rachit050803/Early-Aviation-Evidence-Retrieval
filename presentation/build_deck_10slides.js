// Progress-update deck for the CS6200 aviation evidence-retrieval project. All figures come from the project files.
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require(process.env.SKILL_DIR + "/scripts/apply_theme.js");

const OUT = process.argv[2];
const THEME = {
  name: "Spruce and Brass",
  headFontFace: "Georgia",
  bodyFontFace: "Arial",
  colors: {
    dk1: "1B1F23", lt1: "FFFFFF", dk2: "22333B", lt2: "EEF2F3",
    accent1: "C8963E", accent2: "5E7C88", accent3: "A44A3F", accent4: "7A9A6B",
    accent5: "6B7378", accent6: "D8C39A", hlink: "2F6F8F", folHlink: "6B5B95",
  },
};
const HEX = THEME.colors;

async function icon(Comp, color, px = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: px }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
  pres.title = "Finding Evidence for Contested Claims in Early Aviation: progress update";
  pres.author = "Team 19";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---------- layouts ----------
  pres.defineSlideMaster({
    title: "Title dark",
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 9.6, h: 2.0, fontSize: 40, bold: true,
        color: C.background1, valign: "bottom", align: "left" }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.25, w: 9.6, h: 1.1, fontSize: 18,
        color: C.background2, valign: "top", align: "left" }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "Content",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 34, bold: true,
        color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: "CS6200 · Team 19 · Progress update", options: { x: 0.6, y: 7.0, w: 6, h: 0.3, fontSize: 10,
        color: C.accent5, margin: 0 } } },
    ],
    slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
  });
  pres.defineSlideMaster({
    title: "Closing dark",
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.55, w: 11.7, h: 1.0, fontSize: 36, bold: true,
        color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    ],
  });

  const ico = {
    plane: await icon(fa.FaPlane, HEX.dk2), list: await icon(fa.FaListUl, "FFFFFF"), search: await icon(fa.FaSearch, "FFFFFF"),
    book: await icon(fa.FaBook, "FFFFFF"), layers: await icon(fa.FaLayerGroup, "FFFFFF"), quote: await icon(fa.FaQuoteRight, "FFFFFF"),
    clip: await icon(fa.FaClipboardList, "FFFFFF"), ban: await icon(fa.FaBan, "FFFFFF"), flask: await icon(fa.FaFlask, "FFFFFF"),
    check: await icon(fa.FaCheck, "FFFFFF"),
  };
  const iconCircle = (slide, x, y, d, img, name, fill = C.accent1) => {
    slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: name + " circle" });
    const pad = d * 0.25;
    slide.addImage({ data: img, x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad, objectName: name + " icon" });
  };
  const card = (slide, x, y, w, h, name, fill = C.background2) =>
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill },
      objectName: name });
  const T = (slide, text, opts) => slide.addText(text, { isTextBox: true, margin: 0, ...opts });

  // ---------- 1. Title ----------
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "Title dark", sectionTitle: "Introduction" });
  s.addText("Finding Evidence for Contested Claims in Early Aviation", { placeholder: "title" });
  s.addText("Progress update · CS6200 · Team 19 · Rachit Nagula · December 2026", { placeholder: "body" });
  s.addShape(pres.shapes.OVAL, { x: 10.9, y: 0.8, w: 1.6, h: 1.6, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "plane circle" });
  s.addImage({ data: ico.plane, x: 11.3, y: 1.2, w: 0.8, h: 0.8, objectName: "plane icon" });
  s.addNotes("This is a progress update on my retrieval project: finding evidence in Wikipedia for disputed claims about early aviation, mostly the 'who flew first' disputes. I'll cover what is built so far, the five systems that have run, and one finding from the data that surprised me. No relevance judgments exist yet, so there are no scores today.");

  // ---------- 2. Task ----------
  pres.addSection({ title: "What we built" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "What we built" });
  s.addText("The task: rank evidence, not topic matches", { placeholder: "title" });
  card(s, 0.6, 1.55, 6.2, 3.1, "claim card");
  T(s, "EXAMPLE QUERY · Q01", { x: 0.9, y: 1.75, w: 5.6, h: 0.35, fontSize: 12, bold: true, color: C.accent1, charSpacing: 2 });
  T(s, "“The claimed aviation event for which Whitehead is now best known reportedly took place in Fairfield, Connecticut, on 14 August 1901 and was described at length in an article in the edition of 18 August 1901 of the weekly Bridgeport Herald newspaper.”",
    { x: 0.9, y: 2.15, w: 5.6, h: 1.7, fontSize: 17, italic: true, color: C.text1, fontFace: THEME.headFontFace, valign: "top" });
  T(s, "Source: the Gustave Whitehead article, which is excluded from this query's results", { x: 0.9, y: 3.95, w: 5.6, h: 0.5, fontSize: 12, color: C.accent5 });
  T(s, "The system ranks passages from the other articles by how useful they are as evidence: supporting, qualifying or contradicting the claim. It does not decide whether the claim is true.",
    { x: 0.6, y: 5.0, w: 6.2, h: 1.3, fontSize: 16, color: C.text1, valign: "top" });
  T(s, "Relevance scale (my own)", { x: 7.3, y: 1.55, w: 5.4, h: 0.45, fontSize: 20, bold: true, color: C.text2 });
  const grades = [
    ["3", "Direct evidence", "Supports or contradicts the claim", C.accent1],
    ["2", "Partial evidence", "A caveat, qualification or partial support", C.accent2],
    ["1", "On topic only", "Same aviator or event, but doesn't help settle it", C.accent4],
    ["0", "Irrelevant", "Not about the claim", C.accent5],
  ];
  grades.forEach(([g, name, desc, col], i) => {
    const y = 2.2 + i * 1.02;
    s.addShape(pres.shapes.OVAL, { x: 7.3, y, w: 0.75, h: 0.75, fill: { color: col }, line: { color: col }, objectName: `grade ${g} circle` });
    T(s, g, { x: 7.3, y, w: 0.75, h: 0.75, fontSize: 24, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: THEME.headFontFace });
    T(s, [{ text: name, options: { bold: true, fontSize: 16, color: C.text1, breakLine: true } },
          { text: desc, options: { fontSize: 14, color: C.accent5 } }],
      { x: 8.3, y: y - 0.05, w: 4.4, h: 0.85, valign: "middle" });
  });
  T(s, "The problem studied: grade-1 passages crowding out grades 2 and 3", { x: 7.3, y: 6.3, w: 5.4, h: 0.5, fontSize: 14, italic: true, color: C.accent3 });
  s.addNotes("Each query is one sentence from a Wikipedia article. A passage earns credit only if it helps check the claim. The hard case is grade 1: a passage about the same aviator but a different event. Keyword search loves those because the names match, and they push real evidence down the list. That is the problem this project studies.");

  // ---------- 3. Status ----------
  s = pres.addSlide({ masterName: "Content", sectionTitle: "What we built" });
  s.addText("Where the project stands", { placeholder: "title" });
  const stats = [["120", "Wikipedia articles"], ["2,674", "paragraph passages"], ["20", "claims with narratives"], ["5", "retrieval systems run"], ["461", "passages to judge"]];
  stats.forEach(([n, lab], i) => {
    const x = 0.6 + i * 2.46;
    card(s, x, 1.55, 2.26, 1.75, `stat ${lab}`);
    T(s, n, { x, y: 1.7, w: 2.26, h: 0.95, fontSize: 40, bold: true, color: C.text2, align: "center", valign: "middle", fontFace: THEME.headFontFace });
    T(s, lab, { x: x + 0.1, y: 2.65, w: 2.06, h: 0.5, fontSize: 14, color: C.accent5, align: "center", valign: "top" });
  });
  T(s, "Progress by phase", { x: 0.6, y: 3.6, w: 6, h: 0.45, fontSize: 20, bold: true, color: C.text2 });
  const phases = [
    ["1", "Collection", "Done", "done"], ["2", "Queries", "Done · under review", "done"], ["3", "BM25", "Done", "done"],
    ["4", "Cross-encoder", "Done", "done"], ["5", "Pool and judge", "Next", "next"], ["6", "Dense retrievers", "Done", "done"],
    ["7", "Narrative reranker", "Done", "done"], ["8", "LLM judge", "Later", "later"], ["9", "Significance test", "Later", "later"],
    ["10", "Failures and repo", "Later", "later"],
  ];
  phases.forEach(([n, name, st, kind], i) => {
    const x = 0.6 + (i % 5) * 2.46, y = 4.2 + Math.floor(i / 5) * 1.15;
    const fill = kind === "done" ? C.text2 : kind === "next" ? C.accent1 : C.background1;
    const line = kind === "later" ? C.accent5 : fill;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 2.26, h: 0.95, rectRadius: 0.08, fill: { color: fill }, line: { color: line, width: 1 }, objectName: `phase ${n}` });
    const tc = kind === "done" ? C.background1 : kind === "next" ? C.text1 : C.accent5;
    T(s, [{ text: `${n}  ${name}`, options: { bold: true, fontSize: 15, color: tc, breakLine: true } },
          { text: st, options: { fontSize: 12, color: tc } }],
      { x: x + 0.15, y, w: 2.0, h: 0.95, valign: "middle" });
  });
  T(s, "Phases 6 and 7 ran before judging, so the whole pool can be judged in one round.", { x: 0.6, y: 6.5, w: 12.1, h: 0.4, fontSize: 14, color: C.accent5 });
  s.addNotes("Phases 1 to 4 built the collection, the queries, BM25 and the cross-encoder. I then ran the two dense retrievers and my narrative reranker before judging, so I judge one combined pool of 461 passages instead of three separate batches. The queries are under review because the narratives were drafted with AI help and I am still checking them.");

  // ---------- 4. Collection ----------
  s = pres.addSlide({ masterName: "Content", sectionTitle: "What we built" });
  s.addText("Building the collection", { placeholder: "title" });
  const steps = [
    [ico.list, "40", "seed titles, giving 38 unique articles"],
    [ico.search, "652 + 1,674", "candidate titles screened in two rounds"],
    [ico.book, "120", "articles chosen (cap raised from 80)"],
    [ico.layers, "2,674", "paragraph passages, median 70 words"],
  ];
  steps.forEach(([img, n, desc], i) => {
    const x = 0.7 + i * 3.1;
    card(s, x, 1.6, 2.6, 2.65, `step ${i + 1}`);
    iconCircle(s, x + 0.25, 1.85, 0.7, img, `step ${i + 1}`);
    T(s, n, { x: x + 0.25, y: 2.7, w: 2.2, h: 0.6, fontSize: i === 1 ? 24 : 30, bold: true, color: C.text2, fontFace: THEME.headFontFace, valign: "middle" });
    T(s, desc, { x: x + 0.25, y: 3.3, w: 2.2, h: 0.85, fontSize: 14, color: C.text1, valign: "top" });
    if (i < 3) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.68, y: 2.75, w: 0.35, h: 0.35, fill: { color: C.accent2 }, line: { color: C.accent2 }, objectName: `arrow ${i + 1}` });
  });
  card(s, 0.7, 4.6, 5.85, 2.15, "rules card");
  T(s, [{ text: "Splitting rules", options: { bold: true, fontSize: 16, color: C.text2, breakLine: true } },
        { text: "Reference sections dropped (References, Notes, See also, External links and similar)", options: { bullet: true, fontSize: 14, breakLine: true, paraSpaceBefore: 4 } },
        { text: "One passage per paragraph, keeping its section path", options: { bullet: true, fontSize: 14, breakLine: true, paraSpaceBefore: 4 } },
        { text: "Paragraphs under 20 words merged into the next one", options: { bullet: true, fontSize: 14, paraSpaceBefore: 4 } }],
    { x: 0.95, y: 4.75, w: 5.4, h: 1.9, color: C.text1, valign: "top" });
  card(s, 6.85, 4.6, 5.85, 2.15, "size card");
  T(s, [{ text: "A size check changed the design", options: { bold: true, fontSize: 16, color: C.text2, breakLine: true } },
        { text: "80 articles gave only about 2,300 paragraphs, short of the planned 3,000. Raising the cap to 120 and merging fragments gave 2,674 passages, so the target became about 2,500–5,000.", options: { fontSize: 14, paraSpaceBefore: 4 } }],
    { x: 7.1, y: 4.75, w: 5.4, h: 1.9, color: C.text1, valign: "top" });
  s.addNotes("I started from 40 seed titles; Wilbur and Orville Wright both redirect to the Wright brothers article, so that gave 38. I screened candidates from the seeds' links and from API searches in two rounds, and settled on 120 articles. Before fetching, I estimated paragraph counts and found that 80 articles would give only about 2,300 paragraphs, so the article cap was raised. The final collection is 2,674 passages, with a median of 70 words.");

  // ---------- 5. Queries ----------
  s = pres.addSlide({ masterName: "Content", sectionTitle: "What we built" });
  s.addText("20 claims, each a verbatim sentence", { placeholder: "title" });
  const qrows = [
    [ico.quote, "Verbatim claims", "Each query is one sentence copied from an article. Three add a bracketed edit naming the subject."],
    [ico.clip, "Narratives with grade rules", "Each narrative says what earns a 3, a 2 and a 1."],
    [ico.ban, "Source article excluded", "Removed from that query's results in every system, before any cutoff."],
    [ico.flask, "One control query", "Q10, on the Flyer's engine, is uncontested."],
  ];
  qrows.forEach(([img, h, d], i) => {
    const y = 1.6 + i * 1.15;
    iconCircle(s, 0.6, y + 0.1, 0.65, img, h);
    T(s, [{ text: h, options: { bold: true, fontSize: 16, color: C.text1, breakLine: true } },
          { text: d, options: { fontSize: 14, color: C.accent5 } }],
      { x: 1.5, y, w: 5.0, h: 1.0, valign: "middle" });
  });
  T(s, "Claims per pioneer", { x: 6.9, y: 1.55, w: 5.8, h: 0.45, fontSize: 18, bold: true, color: C.text2, fontFace: THEME.headFontFace });
  [["Wright brothers", 8], ["Whitehead", 2], ["Santos-Dumont", 2], ["Langley", 2], ["Pearse", 1], ["Ader", 1], ["Vuia", 1], ["du Temple", 1], ["Lilienthal", 1], ["Montgomery", 1]].forEach(([lab, v], i) => {
    const y = 2.15 + i * 0.41;
    T(s, lab, { x: 6.9, y, w: 1.85, h: 0.33, fontSize: 14, color: C.text1, align: "right", valign: "middle" });
    s.addShape(pres.shapes.RECTANGLE, { x: 8.95, y: y + 0.03, w: v * 0.4, h: 0.27, fill: { color: i === 0 ? C.accent1 : C.accent2 }, line: { color: i === 0 ? C.accent1 : C.accent2 }, objectName: `bar ${lab}` });
    T(s, String(v), { x: 8.95 + v * 0.4 + 0.1, y, w: 0.4, h: 0.33, fontSize: 14, bold: true, color: C.text1, valign: "middle" });
  });
  T(s, "Q01–Q10 adapt the progress-report examples. The narratives were drafted with AI assistance and are under author review.", { x: 0.6, y: 6.45, w: 12.1, h: 0.45, fontSize: 12, italic: true, color: C.accent5 });
  s.addNotes("Claims are copied word for word from the articles, and a script checks that each sentence really appears in its source passage. The narratives define my grades for each query. The Wright brothers dominate because they are at the center of most disputes, but the set also covers Whitehead, Santos-Dumont, Langley, Pearse, Ader, Vuia, du Temple, Lilienthal and Montgomery. In the interest of transparency: the narratives were drafted with AI help and I am reviewing them.");

  // ---------- 6. Systems ----------
  s = pres.addSlide({ masterName: "Content", sectionTitle: "What we built" });
  s.addText("Five systems, one set of rules", { placeholder: "title" });
  const box = (x, y, w, h, title, sub, name, fill = C.background2, tc = C.text1) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill }, objectName: name });
    T(s, [{ text: title, options: { bold: true, fontSize: 16, color: tc, breakLine: true } }, { text: sub, options: { fontSize: 14, color: tc } }],
      { x: x + 0.15, y, w: w - 0.3, h, valign: "middle" });
  };
  const arrow = (x1, y1, x2, y2, name) => s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.max(Math.abs(y2 - y1), 0.001),
    flipV: (y2 < y1) !== (x2 < x1), line: { color: C.accent2, width: 1.5, endArrowType: "triangle" }, objectName: name });
  box(0.6, 2.75, 2.3, 1.6, "Collection", "2,674 passages", "collection box", C.text2, C.background1);
  box(3.5, 1.6, 2.5, 1.1, "bm25", "keyword baseline", "bm25 box");
  box(6.7, 1.5, 2.7, 1.05, "ce", "cross-encoder · claim", "ce box");
  box(6.7, 2.75, 2.7, 1.05, "ce_narr  (my variant)", "cross-encoder · claim + narrative", "ce_narr box", C.accent1, C.text1);
  box(3.5, 4.3, 2.5, 1.05, "dense_minilm", "all-MiniLM-L6-v2", "dense minilm box");
  box(3.5, 5.5, 2.5, 1.05, "dense_bge", "bge-base-en-v1.5", "dense bge box");
  arrow(2.9, 3.3, 3.5, 2.15, "arrow to bm25");
  arrow(2.9, 3.8, 3.5, 4.8, "arrow to minilm");
  arrow(2.9, 4.1, 3.5, 6.0, "arrow to bge");
  arrow(6.0, 2.15, 6.7, 2.0, "arrow to ce");
  arrow(6.0, 2.35, 6.7, 3.25, "arrow to ce_narr");
  T(s, "top 50", { x: 5.55, y: 2.9, w: 0.8, h: 0.3, fontSize: 12, color: C.accent5, align: "center" });
  card(s, 9.85, 1.5, 2.85, 4.9, "rules panel");
  T(s, [{ text: "Same rules for every run", options: { bold: true, fontSize: 16, color: C.text2, breakLine: true } },
        { text: "Source article removed before the cutoff", options: { bullet: true, fontSize: 14, breakLine: true, paraSpaceBefore: 8 } },
        { text: "Laptop CPU, 12–40 seconds per run", options: { bullet: true, fontSize: 14, breakLine: true, paraSpaceBefore: 8 } },
        { text: "Deterministic: re-runs are byte-identical", options: { bullet: true, fontSize: 14, breakLine: true, paraSpaceBefore: 8 } },
        { text: "Model versions pinned in each run's metadata", options: { bullet: true, fontSize: 14, paraSpaceBefore: 8 } }],
    { x: 10.05, y: 1.7, w: 2.5, h: 4.5, color: C.text1, valign: "top" });
  T(s, "ce and ce_narr rerank the same BM25 top 50, so any difference between them comes from the narrative.", { x: 6.7, y: 4.3, w: 2.85, h: 2.1, fontSize: 14, italic: true, color: C.accent3, valign: "top" });
  s.addNotes("BM25 is the keyword baseline. The two cross-encoder runs rerank exactly the same BM25 top 50; the only difference is that ce_narr also reads my narrative, so the comparison isolates the narrative's effect. The two dense retrievers search the whole collection by embedding similarity, one small model and one larger one, as my instructor suggested in place of the inversion-count metric. Every run applies the exclusion rule, runs on a laptop CPU and reproduces exactly.");

  // ---------- 7. Disagreement ----------
  pres.addSection({ title: "Findings" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Findings" });
  s.addText("The systems find different passages", { placeholder: "title" });
  T(s, "Passages to judge as each system is added", { x: 0.6, y: 1.55, w: 7.4, h: 0.45, fontSize: 18, bold: true, color: C.text2, fontFace: THEME.headFontFace });
  T(s, "Top 10 per query from every system, deduplicated", { x: 0.6, y: 2.0, w: 7.4, h: 0.35, fontSize: 12, color: C.accent5 });
  [["bm25", 200], ["+ ce", 283], ["+ dense_minilm", 376], ["+ dense_bge", 420], ["+ ce_narr", 461]].forEach(([lab, v], i) => {
    const x = 0.75 + i * 1.47, h = v / 461 * 3.2, base = 6.15;
    s.addShape(pres.shapes.RECTANGLE, { x, y: base - h, w: 1.05, h, fill: { color: i === 4 ? C.accent1 : C.accent2 }, line: { color: i === 4 ? C.accent1 : C.accent2 }, objectName: `pool bar ${lab}` });
    T(s, String(v), { x: x - 0.2, y: base - h - 0.4, w: 1.45, h: 0.35, fontSize: 14, bold: true, color: C.text1, align: "center", valign: "bottom" });
    T(s, lab, { x: x - 0.2, y: base + 0.08, w: 1.45, h: 0.35, fontSize: 12, color: C.text1, align: "center", valign: "top" });
  });
  s.addShape(pres.shapes.LINE, { x: 0.6, y: 6.15, w: 7.4, h: 0, line: { color: C.accent5, width: 1 }, objectName: "pool baseline" });
  const ov = [["4.3–4.8", "of the top 10 shared by BM25 and each dense model"], ["6.0", "shared by the two dense models"], ["6.5", "shared by ce and ce_narr"]];
  T(s, "Average overlap per query", { x: 8.5, y: 1.55, w: 4.2, h: 0.45, fontSize: 18, bold: true, color: C.text2 });
  ov.forEach(([n, lab], i) => {
    const y = 2.15 + i * 1.4;
    card(s, 8.5, y, 4.2, 1.2, `overlap ${i + 1}`);
    T(s, n, { x: 8.7, y, w: 1.75, h: 1.2, fontSize: n.length > 4 ? 24 : 30, bold: true, color: C.accent1, fontFace: THEME.headFontFace, valign: "middle" });
    T(s, lab, { x: 10.5, y, w: 2.05, h: 1.2, fontSize: 14, color: C.text1, valign: "middle" });
  });
  T(s, "Each new system surfaces passages the others missed, which is what drives judging cost.", { x: 8.5, y: 6.35, w: 4.2, h: 0.55, fontSize: 12, italic: true, color: C.accent5 });
  s.addNotes("Before any judging, the runs already tell us something: they disagree a lot. BM25 and a dense model share fewer than half of their top 10 passages. Even ce and ce_narr, which rerank the same 50 candidates, differ on about a third of the top 10, so the narrative is changing the ranking substantially. Whether for better or worse is what the judgments will show.");

  // ---------- 8. Interesting finding ----------
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Findings" });
  s.addText("Finding: one article is everywhere", { placeholder: "title" });
  T(s, "The article “Claims to the first airplane flight” summarizes all the disputed first flights in one place.", { x: 0.6, y: 1.35, w: 12.1, h: 0.5, fontSize: 16, color: C.text1 });
  const big = [["2.1%", "of the collection", "57 of 2,674 passages", C.accent2], ["13%", "of everything retrieved", "60 of 461 pooled passages", C.accent1], ["15 of 20", "queries retrieve it", "in at least one system's top 10", C.text2]];
  big.forEach(([n, l1, l2, col], i) => {
    const x = 0.6 + i * 4.25;
    card(s, x, 2.05, 3.6, 2.05, `finding stat ${i + 1}`);
    T(s, n, { x, y: 2.15, w: 3.6, h: 1.0, fontSize: 44, bold: true, color: col, align: "center", valign: "middle", fontFace: THEME.headFontFace });
    T(s, [{ text: l1, options: { fontSize: 16, bold: true, color: C.text1, breakLine: true } }, { text: l2, options: { fontSize: 12, color: C.accent5 } }],
      { x: x + 0.2, y: 3.15, w: 3.2, h: 0.85, align: "center", valign: "top" });
    if (i < 2) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 3.72, y: 2.9, w: 0.4, h: 0.35, fill: { color: C.accent5 }, line: { color: C.accent5 }, objectName: `finding arrow ${i + 1}` });
  });
  const why = [
    ["Retrievers favor summaries", "It restates many claims in short paragraphs, which likely explains why every system ranks it highly."],
    ["Exclusion cuts both ways", "It is the source of Q08 and Q13, so those two queries lose their richest evidence."],
    ["Evidence sits in odd places", "The 2013 Jane's editorial appears in the Whitehead and Claims articles, not in Jane's own; Whitehead is Q01's excluded source."],
  ];
  why.forEach(([h, d], i) => {
    const x = 0.6 + i * 4.25;
    T(s, [{ text: h, options: { bold: true, fontSize: 16, color: C.accent3, breakLine: true } }, { text: d, options: { fontSize: 14, color: C.text1, paraSpaceBefore: 4 } }],
      { x, y: 4.45, w: 3.6, h: 2.3, valign: "top" });
  });
  s.addNotes("This is the most interesting thing I found. One summary article makes up only 2.1 percent of the collection, but 13 percent of everything the five systems retrieved, and it shows up for 15 of the 20 queries. Two consequences. First, my exclusion rule bites hard when this article is the source: Q08 and Q13 lose it. Second, evidence is not where you would expect: the passage about the 2013 Jane's editorial is not in the Jane's article at all; it is in the Whitehead article, which is Q01's own excluded source, and in this summary article. Next I want to check whether any system's score depends heavily on this one article.");

  // ---------- 9. Q05 ----------
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Findings" });
  s.addText("The core problem in one query", { placeholder: "title" });
  T(s, [{ text: "Q05 · ", options: { bold: true } }, { text: "“Some consider the Éole to have been the first true aeroplane …” Source article Ader Éole is excluded. Article of each system's top 3 passages:" }],
    { x: 0.6, y: 1.35, w: 12.1, h: 0.6, fontSize: 16, color: C.text1 });
  const red = new Set(["Du Temple Monoplane", "Félix du Temple de la Croix", "Preston Watson", "Santos-Dumont 14-bis", "Richard Pearse"]);
  const gold = new Set(["Clément Ader"]);
  const rows = [
    ["bm25", "Du Temple Monoplane", "Félix du Temple de la Croix", "Preston Watson"],
    ["ce", "Early flying machines", "Santos-Dumont 14-bis", "Steam-powered aircraft"],
    ["ce_narr", "Clément Ader", "Claims to the first airplane flight", "Early flying machines"],
    ["dense_minilm", "Steam-powered aircraft", "Félix du Temple de la Croix", "Aviation in the pioneer era"],
    ["dense_bge", "Steam-powered aircraft", "Richard Pearse", "Clément Ader"],
  ];
  const cell = (t) => ({ text: t, options: red.has(t) ? { fill: { color: C.accent3 }, color: C.background1, bold: true } : gold.has(t) ? { fill: { color: C.accent1 }, color: C.text1, bold: true } : { fill: { color: C.background2 }, color: C.text1 } });
  const head = ["System", "#1", "#2", "#3"].map((t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 } } }));
  s.addTable([head, ...rows.map((r) => [{ text: r[0], options: { bold: true, color: C.text2, fill: { color: C.background1 } } }, cell(r[1]), cell(r[2]), cell(r[3])])], {
    x: 0.6, y: 2.1, w: 12.1, colW: [2.2, 3.3, 3.3, 3.3], rowH: 0.52, fontSize: 14, fontFace: THEME.bodyFontFace, valign: "middle",
    border: { type: "solid", pt: 2, color: HEX.lt1 }, margin: [0, 0.12, 0, 0.12], objectName: "Q05 top-3 table",
  });
  const legend = [[C.accent1, "About Ader, the claim's subject"], [C.accent3, "About a different aviator"], [C.background2, "General history"]];
  legend.forEach(([col, lab], i) => {
    const x = 0.6 + i * 4.0;
    s.addShape(pres.shapes.RECTANGLE, { x, y: 5.45, w: 0.3, h: 0.3, fill: { color: col }, line: { color: HEX.accent5, width: 0.5 }, objectName: `legend ${i + 1}` });
    T(s, lab, { x: x + 0.45, y: 5.4, w: 3.4, h: 0.4, fontSize: 14, color: C.text1, valign: "middle" });
  });
  T(s, "Colors show each passage's article only. Relevance has not been judged yet.", { x: 0.6, y: 6.2, w: 12.1, h: 0.4, fontSize: 12, italic: true, color: C.accent5 });
  s.addNotes("Here is the research problem in a single query about Ader's 1890 Eole. BM25's top three all come from articles about other aviators: du Temple and Preston Watson. They share the vocabulary of 'first powered flight' but not the event. The plain cross-encoder removes those, and only ce_narr, given the narrative, puts the Clement Ader article first. A caution: this colors passages by article only. I have not judged them yet, and a general-history passage can still be strong evidence.");

  // ---------- 10. Next steps ----------
  pres.addSection({ title: "Next steps" });
  s = pres.addSlide({ masterName: "Closing dark", sectionTitle: "Next steps" });
  s.addText("Next steps", { placeholder: "title" });
  const next = [
    "Judge the 461 pooled passages in a blind tool (no system, rank or score shown)",
    "Report nDCG@10 and P@10 for all five systems",
    "Test ce_narr against ce: paired randomization test, 10,000 permutations",
    "Check my labels: an LLM grades a random 25%, compared by weighted Cohen's kappa",
    "Group ten reranker failures by cause; publish the code, data and judgments",
  ];
  next.forEach((t, i) => {
    const y = 1.85 + i * 0.98;
    s.addShape(pres.shapes.OVAL, { x: 0.8, y, w: 0.62, h: 0.62, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `step ${i + 1} circle` });
    T(s, String(i + 1), { x: 0.8, y, w: 0.62, h: 0.62, fontSize: 18, bold: true, color: C.text1, align: "center", valign: "middle", fontFace: THEME.headFontFace });
    T(s, t, { x: 1.7, y, w: 10.8, h: 0.62, fontSize: 18, color: C.background1, valign: "middle" });
  });
  s.addNotes("The next step is the biggest: judging the 461 pooled passages, which I estimate at two to four hours. The judging tool hides which system found a passage. After that come the metrics, the significance test between my narrative reranker and the plain cross-encoder, an LLM check on my labels, and the failure analysis. Questions?");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
