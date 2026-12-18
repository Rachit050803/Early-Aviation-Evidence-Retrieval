// Two-slide progress update for the CS6200 aviation evidence-retrieval project. All figures come from the project files.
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

async function icon(Comp, color, px = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: px }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
  pres.title = "Retrieving Evidence for Contested Statements in Early Aviation History: progress update";
  pres.author = "Team 19";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  pres.defineSlideMaster({
    title: "Content",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 34, bold: true,
        color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: "Retrieving Evidence for Contested Statements in Early Aviation History · CS6200 · Team 19", options: { x: 0.6, y: 7.0, w: 9, h: 0.3, fontSize: 10,
        color: C.accent5, margin: 0 } } },
    ],
    slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
  });

  pres.defineSlideMaster({
    title: "Title and content",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 1.05, fontSize: 30, bold: true,
        color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 1.4, w: 12.1, h: 0.32, fontSize: 14,
        color: C.accent5, valign: "middle", align: "left", margin: 0 }, text: "" } },
    ],
    slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
  });

  const check = await icon(fa.FaCheck, "FFFFFF");
  const T = (slide, text, opts) => slide.addText(text, { isTextBox: true, margin: 0, ...opts });
  const card = (slide, x, y, w, h, name, fill = C.background2) =>
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill }, objectName: name });

  // ---------- 1. Progress ----------
  pres.addSection({ title: "Progress" });
  let s = pres.addSlide({ masterName: "Title and content", sectionTitle: "Progress" });
  s.addText([{ text: "Retrieving Evidence for Contested Statements", options: { breakLine: true } }, { text: "in Early Aviation History" }], { placeholder: "title" });
  s.addText("Progress update: what I’ve built so far · CS6200 · Team 19 · Rachit Nagula", { placeholder: "body" });
  T(s, [{ text: "Task: ", options: { bold: true } },
        { text: "given a factual sentence from a Wikipedia article on early aviation, rank passages from other Wikipedia articles by how useful they are as evidence for or against it: passages that support, qualify or contradict it. The system doesn't decide whether the sentence is true, and a passage that only mentions the same aviator doesn't count." }],
    { x: 0.6, y: 1.85, w: 12.1, h: 0.85, fontSize: 15, color: C.text1, valign: "top" });

  const stats = [["120", "Wikipedia articles"], ["2,674", "paragraph passages"], ["20", "claims with narratives"], ["5", "retrieval systems"], ["461", "passages to judge"]];
  stats.forEach(([n, lab], i) => {
    const x = 0.6 + i * 2.46;
    card(s, x, 2.82, 2.26, 0.9, `stat ${lab}`);
    T(s, n, { x, y: 2.84, w: 2.26, h: 0.52, fontSize: 28, bold: true, color: C.text2, align: "center", valign: "middle", fontFace: THEME.headFontFace });
    T(s, lab, { x: x + 0.1, y: 3.35, w: 2.06, h: 0.3, fontSize: 14, color: C.accent5, align: "center", valign: "top" });
  });

  T(s, "Done", { x: 0.6, y: 3.88, w: 3, h: 0.35, fontSize: 18, bold: true, color: C.text2, fontFace: THEME.headFontFace });
  const done = [
    ["Collection", "120 articles split into 2,674 paragraphs"],
    ["Cross-encoder (ce)", "Reranks BM25's top 50 using the claim"],
    ["Queries", "20 exact sentences + grading rules"],
    ["Dense retrievers", "all-MiniLM-L6-v2 and bge-base-en-v1.5"],
    ["BM25 baseline", "Own article removed before the cutoff"],
    ["Narrative reranker (ce_narr)", "My variant: claim + narrative"],
  ];
  done.forEach(([h, d], i) => {
    const x = 0.6 + (i % 2) * 4.0, y = 4.25 + Math.floor(i / 2) * 0.61;
    s.addShape(pres.shapes.OVAL, { x, y: y + 0.07, w: 0.46, h: 0.46, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `${h} circle` });
    s.addImage({ data: check, x: x + 0.12, y: y + 0.19, w: 0.22, h: 0.22, objectName: `${h} icon` });
    T(s, [{ text: h, options: { bold: true, fontSize: 15, color: C.text1, breakLine: true } }, { text: d, options: { fontSize: 13, color: C.accent5 } }],
      { x: x + 0.6, y, w: 3.3, h: 0.6, valign: "middle" });
  });

  card(s, 8.75, 3.88, 3.95, 2.2, "changes card");
  T(s, [{ text: "Since the progress report", options: { bold: true, fontSize: 16, color: C.text2, breakLine: true } },
        { text: "Second embedding model instead of the inversion count (instructor feedback)", options: { bullet: true, fontSize: 14, breakLine: true, paraSpaceBefore: 4 } },
        { text: "Cap raised to 120 articles; 2,674 passages, under the planned 3,000", options: { bullet: true, fontSize: 14, breakLine: true, paraSpaceBefore: 6 } },
        { text: "Claims are exact sentences; a few differ from the report's paraphrases", options: { bullet: true, fontSize: 14, paraSpaceBefore: 6 } }],
    { x: 8.95, y: 3.98, w: 3.6, h: 2.0, color: C.text1, valign: "top" });

  card(s, 0.6, 6.22, 12.1, 0.55, "next strip", C.text2);
  T(s, [{ text: "Next   ", options: { bold: true, color: C.accent1, fontFace: THEME.headFontFace } },
        { text: "Judge 461 passages blind  →  nDCG@10 and P@10  →  ce_narr vs ce significance test  →  LLM label check (kappa)", options: { color: C.background1 } }],
    { x: 0.85, y: 6.22, w: 11.7, h: 0.55, fontSize: 14, valign: "middle" });
  s.addNotes("My project is Retrieving Evidence for Contested Statements in Early Aviation History. Each query is one factual sentence from a Wikipedia article on early aviation, mostly about disputed first flights; one query is an uncontested control. The system ranks passages from other Wikipedia articles by how useful they are as evidence: passages that support, qualify or contradict the sentence. It doesn't decide whether the sentence is true, and a passage that only mentions the same aviator doesn't count. The sentence's own article is excluded, and the sources Wikipedia cites aren't in the collection, so the evidence is secondhand. I've built a collection of 120 articles split into 2,674 paragraphs, written 20 claims each with grading rules, and run five systems. Three things changed since my progress report. Following feedback, I added a second embedding model instead of the inversion count. I raised the article cap to 120, which still gave fewer passages than I first planned. And the claims are now exact sentences, so a few differ from my paraphrased examples. The five systems' top 10 results combine into 461 passages, which I'll now judge without seeing which system found them.");

  // ---------- 2. Finding ----------
  pres.addSection({ title: "Finding" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Finding" });
  s.addText("Interesting finding: one article is everywhere", { placeholder: "title" });
  T(s, "The article “Claims to the first airplane flight” summarizes the major disputed first flights in one place.", { x: 0.6, y: 1.3, w: 12.1, h: 0.45, fontSize: 16, color: C.text1 });
  const big = [["2.1%", "of the collection", "57 of 2,674 passages", C.accent2], ["13%", "of everything retrieved", "60 of 461 pooled passages", C.accent1], ["15 of 20", "queries retrieve it", "in at least one system's top 10", C.text2]];
  big.forEach(([n, l1, l2, col], i) => {
    const x = 0.6 + i * 4.25;
    card(s, x, 1.9, 3.6, 1.85, `finding stat ${i + 1}`);
    T(s, n, { x, y: 1.97, w: 3.6, h: 0.95, fontSize: 42, bold: true, color: col, align: "center", valign: "middle", fontFace: THEME.headFontFace });
    T(s, [{ text: l1, options: { fontSize: 16, bold: true, color: C.text1, breakLine: true } }, { text: l2, options: { fontSize: 12, color: C.accent5 } }],
      { x: x + 0.2, y: 2.92, w: 3.2, h: 0.75, align: "center", valign: "top" });
    if (i < 2) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 3.72, y: 2.65, w: 0.4, h: 0.35, fill: { color: C.accent5 }, line: { color: C.accent5 }, objectName: `finding arrow ${i + 1}` });
  });
  T(s, "It happens in every system: 13–17% of each system's top 10 passages come from this one article.", { x: 0.6, y: 3.92, w: 12.1, h: 0.4, fontSize: 15, italic: true, color: C.accent3 });
  const why = [
    ["Exclusion cuts both ways", "It is the source article for Q08 and Q13, so those two queries lose their richest evidence."],
    ["It may dominate the scores", "If much of the best evidence sits here, scores may mostly measure finding this one article. I'll check after judging."],
    ["Partly expected", "Most claims are about first-flight disputes, which is exactly this article's topic."],
  ];
  why.forEach(([h, d], i) => {
    const x = 0.6 + i * 4.25;
    T(s, [{ text: h, options: { bold: true, fontSize: 16, color: C.text2, breakLine: true } }, { text: d, options: { fontSize: 14, color: C.text1, paraSpaceBefore: 4 } }],
      { x, y: 4.45, w: 3.6, h: 1.45, valign: "top" });
  });
  card(s, 0.6, 6.0, 12.1, 0.8, "also spotted strip");
  T(s, [{ text: "Also spotted: ", options: { bold: true, color: C.accent3 } },
        { text: "Wikipedia contradicts itself. The Ader Éole article dates the Éole's hop to 8 October 1890; the Clément Ader article says 9 October 1890. Conflicting passages like these are exactly what this task should surface.", options: { color: C.text1 } }],
    { x: 0.85, y: 6.0, w: 11.7, h: 0.8, fontSize: 14, valign: "middle" });
  s.addNotes("One summary article is only 2.1 percent of the collection but 13 percent of everything retrieved, and it shows up for 15 of the 20 queries, in every system. That makes the exclusion rule matter a lot: when this article is a query's source, as for Q08 and Q13, the best evidence disappears. It may also dominate the final scores: if much of the best evidence sits in this one article, a system's score could mostly measure whether it finds this article, and I'll check that once judging is done. Part of this is expected: most of my claims are about first-flight disputes, which is exactly what this article covers. The five queries that miss it are Q08 and Q13, where it is excluded, and Q10, Q15 and Q20, which are about the engine, Lilienthal and the Flyer III. And Wikipedia contradicts itself: two articles give different dates for Ader's 1890 hop. That's exactly the kind of conflicting evidence this project is meant to find.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
