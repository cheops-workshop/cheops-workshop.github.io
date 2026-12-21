#!/usr/bin/env node
// Build editable PowerPoint versions of the call-for-papers flyers and slide from the
// JSON that flyers.py writes. flyers.py runs this script itself when
// pptxgenjs is installed (npm install --prefix _brand).
//
//   node _brand/flyers-pptx.js <flyer.json> <output dir>
//
// The files use Space Grotesk, Inter and JetBrains Mono. PowerPoint shows
// them as designed only where those fonts are installed (Google Fonts).

const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));

const d = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const OUT = process.argv[3] || path.dirname(process.argv[2]);

const hex = (c) => c.replace("#", "").toUpperCase();
const NAVY = hex(d.colors.navy), GOLD = hex(d.colors.gold_text), ACCENT = hex(d.colors.accent);
const INK = NAVY, MUTED = hex(d.colors.muted), LINE = hex(d.colors.line), PAPER = hex(d.colors.paper);
const BRIGHT = hex(d.colors.gold), SOFT = hex(d.colors.soft), WHITE = "FFFFFF";
const HEAD = "Space Grotesk", BODY = "Inter", MONO = "JetBrains Mono";
const TITLE = `CHEOPS’${d.yy}`;
const titleRuns = () => [{ text: "CHEOPS", options: { color: WHITE } }, { text: `’${d.yy}`, options: { color: BRIGHT } }];
const suffix = (style) => (style === "navy" ? "" : `-${style}`);
const NAME = `${d.edition} Workshop on Challenges and Opportunities of Efficient and Performant Storage Systems`;

function label(slide, text, opts) {
  slide.addText(text.toUpperCase(), {
    isTextBox: true, margin: 0, fontFace: MONO, bold: true, charSpacing: 2.5,
    valign: "top", ...opts,
  });
}

function mark(slide, x, y, w) {
  const s = w / d.mark.w;
  d.mark.faces.forEach((f, i) => {
    slide.addShape("custGeom", {
      x, y, w, h: d.mark.h * s,
      points: [...f.points.map(([px, py]) => ({ x: px * s, y: py * s })), { close: true }],
      fill: { color: hex(f.color) }, line: { type: "none" },
      objectName: `Pyramid course ${f.course} ${i % 2 ? "east" : "west"}`,
    });
  });
}

// "Full papers up to **6 pages**" -> runs with bold where marked.
function runs(text, base) {
  return text.split(/(\*\*.+?\*\*)/).filter(Boolean).map((t) =>
    t.startsWith("**") ? { text: t.slice(2, -2), options: { ...base, bold: true } }
                       : { text: t, options: { ...base } });
}

function newPres(w, h, title) {
  const pres = new pptxgen();
  pres.defineLayout({ name: "FLYER", width: w, height: h });
  pres.layout = "FLYER";
  pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };
  pres.title = title;
  pres.subject = "Call for papers";
  return pres;
}

// Rewrite the package after pptxgenjs: colour the bullets, which pptxgenjs
// cannot do apart from the text, and drop folder entries, which make some
// cloud drives refuse the file.
async function finish(file) {
  const src = await JSZip.loadAsync(fs.readFileSync(file));
  const out = new JSZip();
  for (const [name, entry] of Object.entries(src.files)) {
    if (entry.dir) continue;
    if (/^ppt\/slides\/slide\d+\.xml$/.test(name)) {
      const xml = await entry.async("string");
      out.file(name, xml.replace(/<a:buChar /g, `<a:buClr><a:srgbClr val="${ACCENT}"/></a:buClr><a:buChar `),
        { createFolders: false });
    } else {
      out.file(name, await entry.async("nodebuffer"), { createFolders: false });
    }
  }
  fs.writeFileSync(file, await out.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

async function a4(style) {
  const W = 8.27, H = 11.69, M = 0.63, CW = 3.3, C2 = M + 3.67;
  const pres = newPres(W, H, `${TITLE} call for papers (A4)`);
  const s = pres.addSlide();
  s.background = { color: WHITE };

  // Header
  const HH = 3.5;
  s.addShape("rect", { x: 0, y: 0, w: W, h: HH, fill: { color: NAVY }, line: { type: "none" }, objectName: "Header" });
  label(s, "Call for papers", { x: M, y: 0.42, w: 3, h: 0.2, fontSize: 9, color: BRIGHT });
  s.addText(d.host, { isTextBox: true, x: W - M - 3.5, y: 0.42, w: 3.5, h: 0.2, margin: 0, align: "right",
    fontFace: MONO, bold: true, fontSize: 9, charSpacing: 0.5, color: BRIGHT, valign: "top" });
  s.addText(titleRuns(), { isTextBox: true, x: M - 0.04, y: 0.72, w: 6.4, h: 1.0, margin: 0, fontFace: HEAD,
    bold: true, fontSize: 66, valign: "top", fit: "none", objectName: "Title" });
  s.addText(NAME, { isTextBox: true, x: M, y: 1.82, w: 4.7, h: 0.62, margin: 0, fontFace: HEAD,
    fontSize: 14, color: WHITE, valign: "top", lineSpacingMultiple: 1.1 });
  s.addText(`${d.workshop_date} · ${d.location}`, { isTextBox: true, x: M, y: 2.56, w: 4.7, h: 0.25,
    margin: 0, fontFace: BODY, bold: true, fontSize: 12, color: WHITE, valign: "top" });
  s.addText(`Held in conjunction with ${d.conference}`, { isTextBox: true, x: M, y: 2.86, w: 4.7, h: 0.24,
    margin: 0, fontFace: BODY, fontSize: 11, color: SOFT, valign: "top" });
  // The horizon style stands the pyramid just above the bottom edge of the header.
  const mw = 1.65;
  mark(s, W - M - mw, HH - (style === "horizon" ? 0.2 : 0.45) - d.mark.h * mw / d.mark.w, mw);

  // Introduction and topics
  s.addText(d.intro, { isTextBox: true, x: M, y: 3.78, w: 6.6, h: 0.72, margin: 0, fontFace: BODY,
    fontSize: 11, color: INK, valign: "top", lineSpacingMultiple: 1.1 });
  label(s, "Topics include, but are not limited to", { x: M, y: 4.68, w: 6, h: 0.2, fontSize: 9, color: GOLD });
  const half = Math.ceil(d.topics.length / 2);
  [d.topics.slice(0, half), d.topics.slice(half)].forEach((col, i) => {
    s.addText(col.map((t, j) => ({ text: t.long, options: {
      bullet: { code: "25A0", indent: 14 }, paraSpaceAfter: 4, breakLine: j < col.length - 1 } })),
      { isTextBox: true, x: i ? C2 : M, y: 4.98, w: CW, h: 2.9, margin: 0, fontFace: BODY, fontSize: 10,
        color: INK, valign: "top", objectName: `Topics ${i + 1}` });
  });

  // Dates and submission rules
  const Y = 8.12;
  for (const x of [M, C2]) {
    s.addShape("line", { x, y: Y, w: CW, h: 0, line: { color: NAVY, width: 1.2 } });
  }
  label(s, "Important dates (AoE)", { x: M, y: Y + 0.14, w: CW, h: 0.2, fontSize: 9, color: GOLD });
  s.addTable(d.deadlines.map((x) => {
    const o = { fontFace: BODY, fontSize: 10, color: x.key ? GOLD : INK, bold: x.key, margin: [0.04, 0, 0.04, 0],
      border: [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.5, color: LINE }, { type: "none" }] };
    return [{ text: x.title, options: o }, { text: x.short, options: { ...o, bold: true, align: "right" } }];
  }), { x: M, y: Y + 0.42, w: CW, colW: [2.1, 1.2], rowH: 0.27 });

  label(s, "Submissions", { x: C2, y: Y + 0.14, w: CW, h: 0.2, fontSize: 9, color: GOLD });
  const base = { fontFace: BODY, fontSize: 10, color: INK };
  const para = [];
  d.submission.forEach((t) => {
    const r = runs(t, base);
    r[r.length - 1].options.breakLine = true;
    r[0].options.paraSpaceAfter = 5;
    para.push(...r);
  });
  para.push({ text: d.osr, options: { ...base, fontSize: 9, color: MUTED } });
  s.addText(para, { isTextBox: true, x: C2, y: Y + 0.44, w: CW, h: 1.4, margin: 0, valign: "top",
    objectName: "Submissions" });

  // Footer with chairs and QR code
  const FY = 10.42;
  s.addShape("rect", { x: 0, y: FY, w: W, h: H - FY, fill: { color: PAPER }, line: { type: "none" }, objectName: "Footer" });
  s.addShape("line", { x: 0, y: FY, w: W, h: 0, line: { color: LINE, width: 0.5 } });
  d.chairs.forEach((c, i) => {
    const x = M + i * 1.9;
    label(s, c.role, { x, y: FY + 0.24, w: 1.8, h: 0.16, fontSize: 7.5, color: GOLD });
    s.addText([
      { text: c.name, options: { bold: true, fontSize: 10.5, color: INK, breakLine: true } },
      { text: c.org, options: { fontSize: 9, color: MUTED } },
    ], { isTextBox: true, x, y: FY + 0.45, w: 1.8, h: 0.7, margin: 0, fontFace: BODY, valign: "top",
      lineSpacingMultiple: 1.05 });
  });
  const Q = 0.85;
  s.addShape("roundRect", { x: W - M - Q, y: FY + 0.2, w: Q, h: Q, rectRadius: 0.06, fill: { color: WHITE },
    line: { color: LINE, width: 0.5 } });
  s.addImage({ data: "image/png;base64," + d.qr_png, x: W - M - Q + 0.07, y: FY + 0.27, w: Q - 0.14, h: Q - 0.14,
    altText: `QR code for ${d.url}` });

  const file = path.join(OUT, `cheops${d.yy}-cfp-a4${suffix(style)}.pptx`);
  await pres.writeFile({ fileName: file });
  await finish(file);
  return file;
}

async function social(style) {
  // 7.5 x 9.375 in exports at 1080 x 1350 px at 144 dpi.
  const W = 7.5, H = 9.375, M = 0.556;
  const pres = newPres(W, H, `${TITLE} call for papers (social)`);
  const s = pres.addSlide();
  const navy = style === "navy";
  // Below the title area: text colours on navy, or on paper for the horizon style.
  const c = navy
    ? { text: WHITE, muted: SOFT, label: BRIGHT, keyBox: BRIGHT, keyText: NAVY, rule: WHITE }
    : { text: INK, muted: MUTED, label: GOLD, keyBox: NAVY, keyText: WHITE, rule: NAVY };
  s.background = { color: navy ? NAVY : PAPER };
  if (!navy) {
    s.addShape("rect", { x: 0, y: 0, w: W, h: d.horizon, fill: { color: NAVY }, line: { type: "none" },
      objectName: "Horizon" });
  }

  label(s, "Call for papers", { x: M, y: 0.5, w: 3, h: 0.18, fontSize: 8.5, color: BRIGHT });
  s.addText(`${d.conference} workshop`, { isTextBox: true, x: W - M - 3, y: 0.5, w: 3, h: 0.18, margin: 0,
    align: "right", fontFace: MONO, bold: true, fontSize: 8.5, charSpacing: 0.5, color: BRIGHT, valign: "top" });
  s.addText(titleRuns(), { isTextBox: true, x: M - 0.04, y: 0.98, w: 6.5, h: 1.25, margin: 0, fontFace: HEAD, bold: true,
    fontSize: 82, valign: "top", fit: "none", objectName: "Title" });
  s.addText(NAME, { isTextBox: true, x: M, y: 2.47, w: 4.3, h: 0.98, margin: 0, fontFace: HEAD, fontSize: 18,
    color: WHITE, valign: "top", lineSpacingMultiple: 1.1 });
  s.addText(`${d.workshop_date} · ${d.location}`, { isTextBox: true, x: M, y: 3.64, w: 4.6, h: 0.26, margin: 0,
    fontFace: BODY, bold: true, fontSize: 14.5, color: WHITE, valign: "top" });
  s.addText(`Held in conjunction with ${d.conference}`, { isTextBox: true, x: M, y: 3.93, w: 4.6, h: 0.24, margin: 0,
    fontFace: BODY, fontSize: 12.5, color: SOFT, valign: "top" });
  const mw = 1.74;
  mark(s, W - M - mw, navy ? 3.06 : d.horizon - 0.15 - d.mark.h * mw / d.mark.w, mw);

  const shown = d.deadlines.filter((x) => d.social_dates.includes(x.title));
  const cw = (W - 2 * M) / 3;
  shown.forEach((x, i) => {
    const cx = M + i * cw;
    label(s, x.title, { x: cx, y: 4.55, w: cw - 0.1, h: 0.16, fontSize: 7.5, color: x.key ? c.label : c.muted });
    if (x.key) {
      s.addShape("roundRect", { x: cx - 0.11, y: 4.78, w: 1.68, h: 0.42, rectRadius: 0.055, fill: { color: c.keyBox },
        line: { type: "none" } });
    }
    s.addText(x.short, { isTextBox: true, x: cx, y: 4.8, w: cw - 0.1, h: 0.38, margin: 0, fontFace: HEAD, bold: true,
      fontSize: 20, color: x.key ? c.keyText : c.text, valign: "middle" });
  });

  label(s, "Topics include", { x: M, y: 5.62, w: 3, h: 0.16, fontSize: 8.5, color: c.label });
  const CH = 0.27, GAP = 0.07, CY = 5.92;
  for (const t of d.social_chips) {
    s.addText(t.text, { isTextBox: true, x: t.x, y: CY + t.row * (CH + GAP), w: t.w, h: CH, margin: [0, 0.12, 0, 0.12],
      fontFace: BODY, fontSize: 9.5, color: c.text, valign: "middle", align: "center",
      shape: "roundRect", rectRadius: CH / 2,
      fill: navy ? { color: WHITE, transparency: 93 } : { color: WHITE },
      line: navy ? { color: WHITE, width: 0.75, transparency: 72 } : { color: LINE, width: 0.75 },
      objectName: `Topic: ${t.text}` });
  }

  const FY = 8.17;
  s.addShape("line", { x: M, y: FY, w: W - 2 * M, h: 0,
    line: { color: c.rule, width: 1, transparency: navy ? 50 : 0 } });
  s.addText(d.host, { isTextBox: true, x: M, y: FY + 0.14, w: W - 2 * M, h: 0.34, margin: 0, fontFace: HEAD,
    bold: true, fontSize: 18, color: c.text, valign: "top" });
  s.addText(d.social_footer, { isTextBox: true, x: M, y: FY + 0.52, w: W - 2 * M, h: 0.22, margin: 0,
    fontFace: BODY, fontSize: 10, color: c.muted, valign: "top" });

  const file = path.join(OUT, `cheops${d.yy}-cfp-social${suffix(style)}.pptx`);
  await pres.writeFile({ fileName: file });
  await finish(file);
  return file;
}

async function slide() {
  // 13.333 x 7.5 in is 1920 x 1080 px at 144 dpi, as in the HTML slide.
  const W = 13.333, H = 7.5, M = 0.764;
  const pres = newPres(W, H, `${TITLE} call for papers (slide)`);
  const s = pres.addSlide();
  s.background = { color: NAVY };

  label(s, "Call for papers", { x: M, y: 0.556, w: 4, h: 0.2, fontSize: 10, color: BRIGHT });
  s.addText(`${d.conference} workshop`, { isTextBox: true, x: W - M - 4, y: 0.556, w: 4, h: 0.2, margin: 0,
    align: "right", fontFace: MONO, bold: true, fontSize: 10, charSpacing: 0.5, color: BRIGHT, valign: "top" });
  s.addText(titleRuns(), { isTextBox: true, x: M - 0.06, y: 1.02, w: 9, h: 1.5, margin: 0, fontFace: HEAD,
    bold: true, fontSize: 100, valign: "top", fit: "none", objectName: "Title" });
  s.addText(NAME, { isTextBox: true, x: M, y: 2.62, w: 7.3, h: 0.78, margin: 0, fontFace: HEAD, fontSize: 21,
    color: WHITE, valign: "top", lineSpacingMultiple: 1.1 });
  s.addText(`${d.workshop_date} · ${d.location}`, { isTextBox: true, x: M, y: 3.55, w: 7.3, h: 0.3, margin: 0,
    fontFace: BODY, bold: true, fontSize: 17, color: WHITE, valign: "top" });
  s.addText(`Held in conjunction with ${d.conference}`, { isTextBox: true, x: M, y: 3.9, w: 7.3, h: 0.28,
    margin: 0, fontFace: BODY, fontSize: 14, color: SOFT, valign: "top" });
  const mw = 2.78;
  mark(s, W - M - mw, 1.74, mw);

  const shown = d.deadlines.filter((x) => d.slide_dates.includes(x.title));
  const cw = 2.55;
  shown.forEach((x, i) => {
    const cx = M + i * cw;
    label(s, x.title, { x: cx, y: 5.0, w: cw - 0.15, h: 0.18, fontSize: 8.5, color: x.key ? BRIGHT : SOFT });
    if (x.key) {
      s.addShape("roundRect", { x: cx - 0.12, y: 5.26, w: 2.1, h: 0.5, rectRadius: 0.07, fill: { color: BRIGHT },
        line: { type: "none" } });
    }
    s.addText(x.short, { isTextBox: true, x: cx, y: 5.28, w: cw - 0.15, h: 0.46, margin: 0, fontFace: HEAD,
      bold: true, fontSize: 24, color: x.key ? NAVY : WHITE, valign: "middle" });
  });

  const FY = 6.06;
  s.addShape("line", { x: M, y: FY, w: W - 2 * M - 2.08, h: 0, line: { color: WHITE, width: 1, transparency: 50 } });
  s.addText(d.host, { isTextBox: true, x: M, y: FY + 0.16, w: 8, h: 0.38, margin: 0, fontFace: HEAD, bold: true,
    fontSize: 20, color: WHITE, valign: "top" });
  s.addText(d.social_footer, { isTextBox: true, x: M, y: FY + 0.6, w: 9, h: 0.26, margin: 0, fontFace: BODY,
    fontSize: 12, color: SOFT, valign: "top" });

  const Q = 1.39;
  s.addShape("roundRect", { x: W - M - Q, y: H - 0.5 - Q, w: Q, h: Q, rectRadius: 0.08, fill: { color: WHITE },
    line: { type: "none" } });
  s.addImage({ data: "image/png;base64," + d.qr_png, x: W - M - Q + 0.1, y: H - 0.5 - Q + 0.1, w: Q - 0.2,
    h: Q - 0.2, altText: `QR code for ${d.url}` });

  const file = path.join(OUT, `cheops${d.yy}-cfp-slide.pptx`);
  await pres.writeFile({ fileName: file });
  await finish(file);
  return file;
}

(async () => {
  for (const style of d.styles) {
    console.log(await a4(style));
    console.log(await social(style));
  }
  console.log(await slide());
})();
