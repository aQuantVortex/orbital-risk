const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell,
  AlignmentType, HeadingLevel, WidthType, BorderStyle, ShadingType, PageBreak,
  Footer, Header, PageNumber, LevelFormat, TabStopType, TabStopPosition, ExternalHyperlink,
} = require("docx");

const HERE = __dirname;
const FIG = path.join(HERE, "..", "figures");
const OUT = process.argv[2] || path.join(HERE, "..", "Pricing_Orbital_Risk_Report.docx");
const TOC_FILE = path.join(HERE, "toc_pages.json");
const tocPages = fs.existsSync(TOC_FILE) ? JSON.parse(fs.readFileSync(TOC_FILE, "utf8")) : {};

const FONT = "Times New Roman";
const BODY = 24;            // 12 pt
const PAGE_W = 11906, MARGIN = 1440;
const TEXT_W = PAGE_W - 2 * MARGIN;   // 9026 DXA
const PX_PER_IN = 96;

function imgSize(file) {
  const buf = fs.readFileSync(file);
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}

function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|\b[A-Za-z]_(?:\{[^}]+\}|[A-Za-z0-9]+))/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else if (t.startsWith("*")) out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    else {
      const [b, sub] = [t[0], t.slice(2).replace(/[{}]/g, "")];
      out.push(new TextRun({ text: b, italics: true, ...base }));
      out.push(new TextRun({ text: sub, italics: true, subScript: true, ...base }));
    }
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}

const P = (text, opts = {}) => new Paragraph({
  children: runs(text), alignment: AlignmentType.JUSTIFIED,
  spacing: { after: 160, line: 300 }, ...opts,
});

const headings = [];
function H1(text) {
  headings.push({ level: 1, text });
  return new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
}
function H2(text) {
  headings.push({ level: 2, text });
  return new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
}
function unnumbered(text) {
  headings.push({ level: 1, text });
  return new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
}

let figN = 0, tabN = 0;
const figList = [], tabList = [];
const FIG_SHORT = [
  "Debris density by shell and F10.7 solar flux",
  "Analysis pipeline",
  "Detection on Envisat and Terra",
  "Density hazard ratio across models and configurations",
  "Shell cessation rate against density and altitude",
  "Kaplan–Meier curves by altitude band",
  "Risk-loaded premium by shell",
];
function figure(file, caption, widthIn = 6.0) {
  figN += 1;
  figList.push({ key: `Figure ${figN}:`, title: FIG_SHORT[figN - 1] || caption });
  const { w, h } = imgSize(file);
  const width = Math.round(widthIn * PX_PER_IN);
  const height = Math.round(width * h / w);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { before: 120, after: 80 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: fs.readFileSync(file),
        transformation: { width, height },
        altText: { title: `Figure ${figN}`, description: caption, name: `figure${figN}` } })],
    }),
    new Paragraph({
      alignment: AlignmentType.JUSTIFIED, spacing: { after: 280, line: 260 }, indent: { left: 360, right: 360 },
      children: [new TextRun({ text: `Figure ${figN}: `, bold: true, size: 20 }), ...runs(caption, { size: 20 })],
    }),
  ];
}

function equation(name, num, widthIn) {
  const file = path.join(HERE, `${name}.png`);
  const { w, h } = imgSize(file);
  const width = Math.round(widthIn * PX_PER_IN);
  const height = Math.round(width * h / w);
  return new Paragraph({
    alignment: AlignmentType.LEFT, spacing: { before: 80, after: 160 },
    tabStops: [{ type: TabStopType.CENTER, position: Math.round(TEXT_W / 2) },
               { type: TabStopType.RIGHT, position: TEXT_W }],
    children: [
      new TextRun({ text: "\t" }),
      new ImageRun({ type: "png", data: fs.readFileSync(file), transformation: { width, height },
        altText: { title: `Equation ${num}`, description: `Equation ${num}`, name: name } }),
      new TextRun({ text: `\t(${num})` }),
    ],
  });
}

const RULE_THICK = { style: BorderStyle.SINGLE, size: 12, color: "000000" };
const RULE_THIN = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const noBorder = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };

function table(caption, header, rows, widths, opts = {}) {
  tabN += 1;
  tabList.push({ key: `Table ${tabN}:`, title: caption });
  const total = widths.reduce((a, b) => a + b, 0);
  const last = rows.length - 1;
  const cell = (text, i, r) => {
    const isHead = r < 0;
    return new TableCell({
      width: { size: widths[i], type: WidthType.DXA },
      margins: { top: isHead ? 80 : 50, bottom: isHead ? 80 : 50, left: 120, right: 120 },
      borders: {
        top: isHead ? RULE_THICK : noBorder,
        bottom: isHead ? RULE_THIN : (r === last ? RULE_THICK : noBorder),
        left: noBorder, right: noBorder,
      },
      children: [new Paragraph({
        alignment: i === 0 ? AlignmentType.LEFT : (opts.align || AlignmentType.CENTER),
        children: runs(String(text), { size: 20, bold: isHead || undefined }),
      })],
    });
  };
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { before: 200, after: 100 }, keepNext: true,
      children: [new TextRun({ text: `Table ${tabN}: `, bold: true, size: 20 }), ...runs(caption, { size: 20 })],
    }),
    new Table({
      width: { size: total, type: WidthType.DXA }, columnWidths: widths,
      alignment: AlignmentType.CENTER,
      borders: { top: noBorder, bottom: noBorder, left: noBorder, right: noBorder,
        insideHorizontal: noBorder, insideVertical: noBorder },
      rows: [
        new TableRow({ tableHeader: true, children: header.map((t, i) => cell(t, i, -1)) }),
        ...rows.map((row, r) => new TableRow({ cantSplit: true, children: row.map((t, i) => cell(t, i, r)) })),
      ],
    }),
    new Paragraph({ spacing: { after: 160 }, children: [] }),
  ];
}

const bullet = (text) => new Paragraph({
  numbering: { reference: "bullets", level: 0 }, alignment: AlignmentType.JUSTIFIED,
  spacing: { after: 80, line: 300 }, children: runs(text),
});
const numbered = (text, ref = "steps") => new Paragraph({
  numbering: { reference: ref, level: 0 }, alignment: AlignmentType.LEFT,
  spacing: { after: 60, line: 280 }, children: runs(text),
});

// ---------- title page ----------
const center = (children, after = 120) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after }, children });
const rule = (size, after = 0) => new Paragraph({ spacing: { after },
  border: { bottom: { style: BorderStyle.SINGLE, size, color: "000000", space: 1 } }, children: [] });
const titlePage = [
  center([], 240),
  center([new ImageRun({ type: "png", data: fs.readFileSync(path.join(FIG, "bits_logo.png")),
    transformation: { width: 140, height: 140 },
    altText: { title: "BITS Pilani logo", description: "BITS Pilani logo", name: "logo" } })], 300),
  center([new TextRun({ text: "Birla Institute of Technology and Science, Pilani", size: 28, smallCaps: true })], 40),
  center([new TextRun({ text: "Dubai Campus", size: 28, smallCaps: true })], 40),
  center([new TextRun({ text: "Department of Mathematics and Computing", size: 24, italics: true })], 900),
  rule(18, 40), rule(4, 360),
  center([new TextRun({ text: "Pricing Orbital Risk", bold: true, size: 48 })], 200),
  center([new TextRun({ text: "Survival Analysis of Satellite End-of-Life in Low Earth Orbit from Public Tracking Data", size: 28 })], 300),
  rule(4, 40), rule(18, 900),
  center([new TextRun({ text: "A project report submitted for the course", size: 24, italics: true })], 40),
  center([new TextRun({ text: "Foundations of Data Science", size: 26, bold: true })], 900),
  new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }], spacing: { after: 60 },
    children: [new TextRun({ text: "Submitted by", size: 22, italics: true }), new TextRun({ text: "\tSubmitted to", size: 22, italics: true })] }),
  new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }], spacing: { after: 40 },
    children: [new TextRun({ text: "Anindy Sharma", size: 26, bold: true }), new TextRun({ text: "\tProf. Mohit Kumar", size: 26, bold: true })] }),
  new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }], spacing: { after: 900 },
    children: [new TextRun({ text: "ID 2024ADPS0220U", size: 22 }), new TextRun({ text: "\tCourse Instructor", size: 22 })] }),
  center([new TextRun({ text: "December 2026", size: 24 })], 0),
  new Paragraph({ children: [new PageBreak()] }),
];

// ---------- front matter ----------
const front = [
  unnumbered("Acknowledgements"),
  P("I thank Prof. Mohit Kumar, instructor of Foundations of Data Science, for guidance on the scope of this project and for feedback at the proposal stage, and the Department of Mathematics and Computing at BITS Pilani, Dubai Campus, for the course and its facilities."),
  P("The orbital data used here were provided by the U.S. Space Force through Space-Track.org. CelesTrak, maintained by T. S. Kelso, provided catalogue records and current orbits, and the NOAA Space Weather Prediction Center provided the solar flux record. The validation cases rely on mission records published by the European Space Agency and NASA."),
  P("The analysis was built on open-source software: pandas, NumPy, SciPy, lifelines, scikit-learn and Matplotlib. I am grateful to their developers and maintainers."),
  new Paragraph({ children: [new PageBreak()] }),
  unnumbered("Abstract"),
  P("Satellite insurance is priced largely by mission phase and spacecraft heritage, with little adjustment for the orbital environment a satellite occupies. This project tests whether tracked-debris density in low Earth orbit (LEO) predicts the hazard of a satellite losing orbit maintenance, using only public data."),
  P("Because no unbiased public record of satellite failures exists, failure labels were derived from orbital behaviour. A detector tracks the fraction of days on which a satellite's altitude rises, sets a per-satellite baseline, and separates abrupt cessation (probable failure) from gradual wind-down (planned retirement). It classified all four satellites with documented outcomes correctly and dated the loss of Envisat to within seven days."),
  P("Applied to 535 stratified LEO satellites, the detector produced a counting-process panel of 264 satellites, 12,793 satellite-quarters and 83 failure events, with debris density and solar flux as time-varying covariates. Unadjusted, density is associated with higher hazard (HR = 1.035 per object/km, p = 0.003). After adjustment for altitude the association disappears (HR = 0.998, p = 0.90): density and altitude are correlated at r = −0.68, and altitude, solar flux and age carry the explained hazard. The adjusted result holds in 15 of 16 sensitivity configurations, and the single exception points away from the hypothesis."),
  P("Shell-level cessation rates range from 1.2% to 5.2% per satellite-year (2.59% pooled, exact 95% CI 2.06–3.21%). After a 40% loading, the 95% intervals of five of the seven priced shells lie entirely above the roughly 1.2% in-orbit renewal rate. Because the event is end of maintenance rather than insured loss, these are technical rates for a proxy event: they rank risk by shell but are not market prices."),
  new Paragraph({ spacing: { after: 160 }, children: [new TextRun({ text: "Keywords: ", bold: true }), new TextRun({ text: "survival analysis, Cox proportional hazards, censoring, space debris, satellite insurance, change detection", italics: true })] }),
  new Paragraph({ children: [new PageBreak()] }),
];

// ---------- body ----------
const body = [
  H1("1. Introduction"),
  H2("1.1 Motivation"),
  P("The space insurance market is small and volatile. In 2023 underwriters paid a record $995 million in claims against roughly $557 million in premiums [1], a loss ratio near 180%. Coverage of LEO satellites is thin: of roughly 10,000 active satellites, about 300 carry comprehensive in-orbit cover, and fewer than 50 of those are in LEO [2]."),
  P("Premiums are set by mission phase and heritage. Launch-plus-first-year cover for a mature design has been quoted at 2–3% of insured value [3], with broader ranges of roughly 5–20% depending on heritage [4]. Annual in-orbit renewal rates have recently roughly doubled, from about 0.6% to 1.2% [2]. None of these rates is tied explicitly to the debris environment of the orbit being insured, even though tracked-object density varies by more than an order of magnitude between LEO altitude bands (Figure 1). Collisional cascades have been a concern since the late 1970s [5]."),
  H2("1.2 Research question"),
  P("Can satellite end-of-life hazard be estimated from public orbital data, and does debris density predict it once other drivers are accounted for? The hypothesis under test is that satellites in more crowded shells stop being maintained sooner. The data are observational, so the claim tested is one of conditional association, not causation."),
  H2("1.3 Contributions"),
  numbered("A failure detector that labels end of orbit maintenance from element-set history, validated against documented outcomes.", "contrib"),
  numbered("A counting-process survival panel with time-varying debris density and solar flux for 264 LEO satellites.", "contrib"),
  numbered("A Cox model with an explicit confounding analysis, a logistic baseline, a 16-configuration sensitivity analysis and a synthetic recovery test.", "contrib"),
  numbered("Shell-level technical rates with exact confidence intervals, compared against market benchmarks, and an open pipeline that runs on any catalogued satellite.", "contrib"),

  H1("2. Data"),
  ...table("Data sources", ["Source", "Content", "Access"], [
    ["Space-Track gp_history [6]", "Historical element sets (semi-major axis, B*)", "Free account"],
    ["Space-Track satcat [6]", "Launch, decay, orbit and size of every catalogued object", "Free account"],
    ["CelesTrak [7]", "Catalogue, current orbit and operational status", "Open"],
    ["NOAA SWPC [8]", "F10.7 solar radio flux", "Open"],
    ["ESA, NASA [9, 10]", "Documented outcomes used for validation", "Open"],
  ], [2700, 4626, 1700]),
  H2("2.1 Sources and acquisition"),
  P("Table 1 lists the sources. Space-Track limits clients to 30 requests per minute and 300 per hour, so a full pull of the element-set archive is impractical and the sampling design is part of the method. Satellites were sampled evenly across altitude shells rather than in catalogue order, which would over-represent recent constellations; mega-constellations were excluded from the frame. Detection ran next to the data in the authenticated session, and only one summary record per satellite was transferred, giving 535 records. All downstream processing runs from those records in the published code."),
  H2("2.2 Robust aggregation"),
  P("Each object has several element sets per day, and individual orbit fits are occasionally wrong by kilometres. The signal of interest is much smaller: a station-keeping burn on Envisat raised semi-major axis by about 16 m. Element sets were therefore collapsed to one median altitude per day. The median tolerates up to half the values being corrupt, while a single bad fit can move the mean arbitrarily far."),
  H2("2.3 Debris environment and solar flux"),
  P("Tracked-object density per shell per quarter was reconstructed from the full catalogue. Every object launched before and decayed after a given quarter is counted in the shell containing its mean altitude, and the count is divided by the shell width (Figure 1a). The 400–500 km band rises from about 10 to 108 objects/km after 2020 as constellations are deployed; the other shells change slowly."),
  P("Solar activity drives upper-atmosphere density and hence drag, so F10.7 flux enters the model as a control (Figure 1b). NOAA's record of observed F10.7 used here begins in October 2004, which fixes the start of the modelling window."),
  ...figure(path.join(FIG, "fig_environment.png"), "(a) Tracked objects per km of altitude in each shell, 2002–2026, on a log colour scale. (b) Quarterly F10.7 solar radio flux, covering two solar maxima.", 4.6),

  H1("3. Methodology"),
  ...figure(path.join(HERE, "pipeline.png"), "Pipeline. Labels are derived from orbital behaviour (left), merged with environmental covariates into a counting-process panel (centre), and modelled (right). The single-satellite path reuses the same detector and fitted model.", 6.2),
  H2("3.1 Labelling end of maintenance"),
  P("A maintained LEO satellite loses altitude to drag every day and periodically burns to restore it. When maintenance stops, the burns stop and the altitude only falls. For each quarter q the detector computes"),
  equation("eq1", 1, 2.3),
  P("the fraction of consecutive-day pairs on which the daily median altitude h_d rose. Gaps longer than three days are skipped. An earlier version thresholded on the size of altitude jumps (0.3 km). Measured on Envisat, real burns move semi-major axis by about 0.016 km, so that version found no manoeuvres at all; the frequency statistic replaced it."),
  P("Maintenance rates differ between satellites (Envisat ran at f ≈ 0.21, Terra at 0.09), so each satellite is compared with its own baseline b, the median of f_q over its first eight quarters. The decision rule is:"),
  numbered("If the median altitude is below 400 km, or there are fewer than 16 quarters of history, abstain."),
  numbered("Set the baseline b as the median of f_1, …, f_8. If b < 0.04 or b > 0.45, abstain."),
  numbered("Set the cut-off τ = 0.35 b."),
  numbered("Cessation c is the first quarter (from the ninth) where f stays below τ for four consecutive quarters and more than 80% of all later quarters are below τ. If there is none, the satellite is **active**."),
  numbered("Let ℓ be the last quarter before c whose three-quarter rolling median is at least 0.8 b. If c − ℓ ≤ 4 the verdict is **failed (abrupt)**; otherwise it is **wound down (gradual)**."),
  P("The abruptness test exists because of Terra. Terra is still operating, but NASA wound down its orbit maintenance and moved it out of the morning constellation in October 2022 [10]. On f_q alone it looks like a dead satellite. What separates the two cases is the shape of the decline: a failure is a step, a retirement is a ramp.", { spacing: { before: 120, after: 160, line: 300 } }),
  P("The detector abstains in three regimes where the signal is unreliable. Below 400 km, drag decays every satellite quickly. A baseline under 0.04 means the object never station-kept. Above roughly 1000 km, drag is weaker than observation noise and f_q sits near 0.5 whether the satellite is alive or dead."),
  H2("3.2 Censoring and the survival panel"),
  P("Most satellites had not failed by the end of the window, so their failure times are right-censored. Table 2 gives the rule for each label. A satellite that wound down is censored at cessation rather than counted as a failure, because it was still operating and nothing is known about its fate afterwards."),
  ...table("Treatment of detector labels", ["Label", "Example", "In the panel"], [
    ["Failed (abrupt)", "Envisat", "Event at cessation"],
    ["Wound down (gradual)", "Terra", "Censored at cessation"],
    ["Active", "—", "Censored at study end"],
    ["Abstain", "GOCE", "Excluded"],
  ], [3200, 2400, 3426]),
  P("Each satellite contributes one row per quarter from October 2004 (or its first observation) to its event or censoring time, with columns for interval start, interval stop, event indicator and covariates. Density and F10.7 are attached per quarter, which makes them time-varying covariates."),
  H2("3.3 Models"),
  P("**Cox proportional hazards** [11]. The hazard for satellite i is"),
  equation("eq2", 2, 1.9),
  P("with covariates density (objects/km), F10.7 (sfu), age (years) and altitude (km). The baseline hazard h_0(t) is left unspecified, so no shape is assumed for how spacecraft age. The coefficients maximise the partial likelihood"),
  equation("eq3", 3, 2.4),
  P("where R(t_j) is the set of satellites at risk at the j-th event time. Censored satellites contribute through every risk set they belong to, and h_0 cancels, so it never needs estimating. The model is fitted unpenalised with lifelines [16]. The proportional-hazards assumption is checked with Schoenfeld residuals [12]."),
  P("**Weibull accelerated failure time** [13]. Pricing needs absolute survival probabilities, which Cox does not provide. A Weibull AFT model, with log λ linear in the covariates, gives them:"),
  equation("eq4", 4, 3.9),
  P("**Logistic baseline.** Each row is labelled by whether the satellite fails within the next 52 weeks, and a class-balanced logistic regression [17] is fitted to it. The baseline ignores censoring and timing; the survival models must beat it to justify their complexity."),
  P("**Evaluation.** Rows before 2020 train and rows after test. Splitting by time stops one satellite's quarters landing on both sides. Models are compared on Harrell's concordance index C [14]."),
  H2("3.4 Pricing"),
  P("For shell s with D_s events over E_s satellite-years of exposure,"),
  equation("eq5", 5, 2.7),
  P("where the loading θ is an assumed allowance for correlated losses (one fragmentation can damage many satellites at once), not a value derived from expenses or capital. Each rate carries an exact Poisson 95% interval, with lower limit χ²(0.025; 2D)/2E and upper limit χ²(0.975; 2D + 2)/2E, scaled by 1 + θ for the premium. Every event is treated as a total loss, so the premium is a fraction of insured value. Shells with fewer than ten satellites or no events are reported but not priced."),

  H1("4. Validation"),
  H2("4.1 Documented outcomes"),
  P("Table 3 and Figure 3 show the detector on four satellites with public outcomes. Envisat's activity falls from 0.26 to 0.04 within one quarter. Contact was lost on 8 April 2012 [9]; the detector places cessation at 1 April, the quarter boundary and the finest resolution a quarterly series allows. The large altitude drop in October 2010 was a planned orbit lowering, which a magnitude-based detector would have mistaken for an event."),
  P("Over Envisat's 29,574 element sets, maintained quarters average f = 0.244 and dead quarters f = 0.018, a 13.6-fold separation. Terra and Aura decline over eight and six quarters and are labelled wind-downs, which is correct. GOCE operated below 300 km and the detector abstains."),
  ...table("Detector against documented outcomes", ["Satellite", "Baseline", "Decline", "Detected", "Verdict", "Correct"], [
    ["Envisat", "0.212", "1 quarter", "Apr 2012", "Failed (abrupt)", "Yes"],
    ["Terra", "0.089", "8 quarters", "Jul 2022", "Wound down", "Yes"],
    ["Aura", "0.072", "6 quarters", "Apr 2023", "Wound down", "Yes"],
    ["GOCE", "—", "—", "—", "Abstain", "Yes"],
  ], [1500, 1200, 1400, 1400, 2026, 1500]),
  ...figure(path.join(FIG, "fig_detector.png"), "Detection on Envisat (left) and Terra (right). Top: daily median altitude. Bottom: quarterly fraction of days on which altitude rose, with each satellite's own baseline (dashed) and cut-off at 35% of baseline (dotted). The red line marks detected cessation. Envisat collapses in one quarter (failure); Terra fades over eight (planned wind-down).", 6.3),
  H2("4.2 Synthetic recovery test"),
  P("A null result is only informative if the pipeline could have detected a real effect. The full chain was therefore run on 160 synthetic satellites whose lifetimes shorten with shell density, at realistic burn and decay magnitudes. With all four covariates in the model, the planted effect is recovered (HR = 1.40 per unit density, p = 0.003)."),
  P("This test also exposed an error in an earlier version of the analysis. A ridge penalty (λ = 0.1) on unstandardised covariates shrank the coefficients so strongly that the planted effect disappeared. All results reported here are unpenalised."),

  H1("5. Results"),
  H2("5.1 Population and panel"),
  P("Of 535 satellites, the detector labelled 93 as failed, 115 as wound down and 79 as active, and abstained on 248 (46%), mostly below 400 km or above the noise threshold. The survival panel holds 264 satellites over 12,793 satellite-quarters with 83 events. Censoring is 68.6%, median follow-up is 43 quarters, and there are 20.8 events per covariate, above the common minimum of 10 [15]."),
  H2("5.2 Cox model"),
  P("Table 4 gives the adjusted model fitted on the 52 pre-2020 events. Density is not significant. Higher solar flux and lower altitude raise the hazard; both act through drag, which consumes station-keeping propellant faster. Older satellites in the panel have lower hazard, most likely through survivor selection: a satellite already old at study entry has demonstrated longevity."),
  P("The proportional-hazards test fails for F10.7 (p = 0.001) and age (p < 0.001), so these two coefficients are averages over time-varying effects and are not interpreted causally."),
  ...table("Adjusted Cox model (training period, 52 events)", ["Covariate (unit)", "Hazard ratio", "95% CI", "p"], [
    ["Density (1 object/km)", "1.029", "0.989–1.071", "0.159"],
    ["F10.7 (10 sfu)", "1.490", "1.323–1.677", "< 0.001"],
    ["Age (1 year)", "0.946", "0.904–0.989", "0.015"],
    ["Altitude (100 km)", "0.888", "0.788–1.000", "0.050"],
    ["Concordance: train 0.713, test (2020–2026) 0.515", "", "", ""],
  ], [3626, 1800, 2000, 1600]),
  H2("5.3 Density is confounded by altitude"),
  P("On its own, density predicts end of maintenance: HR = 1.035 per object/km, 95% CI 1.012–1.059, p = 0.003 (Table 5 and Figure 4). Adding altitude alone reduces this to HR = 0.998 (p = 0.90); with all controls, HR = 0.986 (p = 0.36). The two covariates are correlated at r = −0.68 in the panel, because the crowded 700–900 km shells sit below the sparse 1000–2000 km shells."),
  ...table("Density hazard ratio with and without adjustment (full panel)", ["Model", "Hazard ratio", "95% CI", "p"], [
    ["Density only", "1.035", "1.012–1.059", "0.003"],
    ["+ altitude", "0.998", "0.969–1.028", "0.900"],
    ["+ altitude, age, F10.7", "0.986", "0.957–1.016", "0.361"],
  ], [3626, 1800, 2000, 1600]),
  P("At shell level, the cessation rate is unrelated to density (r = −0.06) but falls clearly with altitude (r = −0.76; Figure 5). The Kaplan–Meier curves [18] in Figure 6 order the same way, with no model involved: satellites below 700 km lose maintenance fastest and those above 1000 km slowest, while the densest shells sit in between."),
  ...figure(path.join(FIG, "fig_forest.png"), "Hazard ratio for density with 95% confidence intervals. Top: full panel, unadjusted and with successive controls. Bottom: the fully adjusted model across sensitivity configurations. Red values are significant at p < 0.05.", 4.4),
  ...figure(path.join(FIG, "fig_confounding.png"), "Shell-level cessation rate against (a) median debris density and (b) median altitude, for shells with at least ten satellites. Marker area is proportional to exposure in satellite-years.", 4.8),
  ...figure(path.join(FIG, "fig_km.png"), "Kaplan–Meier estimate of the fraction of satellites still maintained, by altitude band, with 95% confidence bands. Time is measured from entry into the study window.", 4.8),
  H2("5.4 Robustness"),
  P("The adjusted model was refitted under 16 configurations: shell boundaries (five wider shells, edges shifted ±50 km), study-window start (2008, 2012, 2016) and population subsets (by launch era, altitude range and size, and with wind-downs excluded). Several configurations reproduce the baseline exactly, giving 13 distinct fits (Figure 4, bottom)."),
  P("The density HR stays between 0.946 and 1.006. One configuration, satellites launched in 2005 or later, reaches p = 0.027, but with HR below 1, the opposite of the hypothesis. With 16 tests at α = 0.05, about 0.8 false positives are expected by chance. No configuration supports density raising hazard."),
  H2("5.5 Model comparison"),
  P("On the training period Cox reaches C = 0.713 against 0.696 for the logistic baseline. This is a small margin; the main value of the survival model is that it handles censoring and time-varying covariates correctly. On 2020–2026 data the Cox model falls to C = 0.515, no better than chance. The post-2020 period differs from the training period in two ways: constellation deployment reshaped the 400–600 km environment, and the 2024 solar maximum was the strongest in two decades. The model does not transfer across that shift."),
  P("The Weibull AFT has shape ρ = 2.48, so hazard rises with age, consistent with propellant depletion and wear-out. Its absolute rates are 2.3–7.2 times the empirical shell rates because duration is measured from study entry rather than launch, so it is not used for pricing."),
  H2("5.6 Pricing"),
  P("The pooled cessation rate is 2.59% per satellite-year (95% CI 2.06–3.21%). Table 6 and Figure 7 give the risk-loaded rate for each shell with adequate data. Point rates range from 1.6% (1200–1500 km) to 7.3% (600–700 km). The intervals of these two shells do not overlap, so the spread across shells is not a small-sample artefact, but any single shell's rate is uncertain by roughly a factor of two in each direction. The ordering follows altitude rather than density: the densest shell, 700–800 km at 24.1 objects/km, has a rate of 3.5%."),
  ...table("Shell-level cessation rates and risk-loaded rates, with exact Poisson 95% intervals", ["Shell", "Sats", "Events", "Sat-yrs", "Obj/km", "Rate", "Premium", "vs 1.2%"], [
    ["500–600 km", "23", "13", "283", "9.0", "4.6 (2.4–7.9)", "6.4 (3.4–11.0)", "above"],
    ["600–700 km", "43", "19", "362", "13.8", "5.2 (3.2–8.2)", "7.3 (4.4–11.5)", "above"],
    ["700–800 km", "45", "11", "438", "24.1", "2.5 (1.3–4.5)", "3.5 (1.8–6.3)", "above"],
    ["800–900 km", "41", "17", "501", "23.1", "3.4 (2.0–5.4)", "4.8 (2.8–7.6)", "above"],
    ["900–1000 km", "33", "7", "343", "16.2", "2.0 (0.8–4.2)", "2.9 (1.1–5.9)", "overlaps"],
    ["1000–1200 km", "17", "8", "202", "6.2", "4.0 (1.7–7.8)", "5.5 (2.4–10.9)", "above"],
    ["1200–1500 km", "37", "7", "608", "5.7", "1.2 (0.5–2.4)", "1.6 (0.6–3.3)", "overlaps"],
  ], [1450, 700, 850, 900, 1000, 1450, 1550, 1126]),
  P("Rates and premiums are in % of insured value per year. The last column says whether the premium interval lies entirely above the in-orbit benchmark or overlaps it.", { spacing: { after: 160, line: 260 }, children: runs("*Rates and premiums are in % of insured value per year, with 95% intervals in brackets; Obj/km is median tracked-object density. The last column says whether the premium interval lies entirely above the in-orbit benchmark or overlaps it.*", { size: 20 }) }),
  P("The relevant benchmark is the annual in-orbit renewal rate of about 1.2% [2], because the panel contains no launch phase. Five of the seven intervals lie entirely above it and two overlap it. A flat 8.5% launch-phase rate, within the quoted range [4], is shown for reference only: every point estimate lies below it, but three intervals extend above it."),
  ...figure(path.join(FIG, "fig_pricing.png"), "Risk-loaded annual rate per shell (1.4 × empirical cessation rate) with exact Poisson 95% intervals, against the 1.2% in-orbit renewal rate and the 8.5% launch-phase rate (reference). Grey figures give median tracked-object density.", 4.8),

  H1("6. Discussion"),
  P("The hypothesis that tracked-debris density shortens satellite life is not supported once altitude is controlled. The unadjusted association is real, but it reflects where crowded shells sit, not crowding itself. The covariates that remain are all tied to drag: lower altitude and higher solar activity increase the propellant cost of staying in orbit, and end of maintenance in this population is dominated by propellant and age. Collision is a rare cause, and the signal used here cannot isolate it."),
  P("For pricing, a premium differentiated by altitude and solar-cycle phase would track observed risk better than one differentiated by debris counts. The shell rates themselves are technical rates for a proxy event, and their excess over the in-orbit benchmark should not be read as market mispricing. Four steps separate them from a price:"),
  bullet("*Event.* Abrupt end of maintenance includes operator decisions and satellites that were never insured, whereas an insurer pays only on covered losses, so the proxy overstates claim frequency."),
  bullet("*Severity.* Every event is treated as a total loss; real policies have partial losses, deductibles and limits."),
  bullet("*Loading.* θ = 0.4 is assumed rather than derived from expenses, cost of capital and the correlation of losses within a portfolio."),
  bullet("*Credibility.* With 7–19 events per shell, a pricing model would blend each shell's experience with the pooled rate."),
  P("What the analysis does establish is the relative risk between shells, about 4.6 times from lowest to highest, and the factor to rate on: altitude, not debris density."),

  H1("7. Limitations"),
  bullet("*Construct.* The event is abrupt end of maintenance, not insured loss. Retirements that happen to be abrupt are counted as failures."),
  bullet("*Tracked debris only.* The catalogue covers objects above roughly 10 cm. Untracked fragments are assumed to scale with tracked ones."),
  bullet("*Static altitude.* Catalogue apogee and perigee are a single snapshot, so each object's shell is fixed over its life."),
  bullet("*Time origin.* Duration starts at study entry, not launch. This biases the Weibull model, and the age coefficient reflects survivor selection."),
  bullet("*Proportional hazards* fails for F10.7 and age. A model with time-varying coefficients would be more faithful."),
  bullet("*Transfer.* Ranking performance does not carry over to the post-2020 regime."),
  bullet("*Pricing.* Severity, a derived loading and credibility weighting are not modelled; shell rates are technical rates, not quotes."),
  bullet("*Observational data.* No causal claim is made."),

  H1("8. Conclusion and Future Work"),
  P("Public tracking data are sufficient to label satellite end of maintenance accurately, and the resulting labels support a well-powered survival analysis. In this population, debris density does not predict end of maintenance once altitude is accounted for; altitude and solar activity do."),
  P("Future work should test a rarer and more debris-specific event class (fragmentations and anomalies), measure duration from launch, allow time-varying coefficients for solar flux, and replace the proxy event with claims data so that shell rates can be converted into prices."),
];

// ---------- references ----------
const refs = [
  ["R. Speed, “Space insurers make record-breaking loss as orbit gets cramped,” The Register, May 1, 2024.", "https://www.theregister.com/2024/05/01/space_insurer_record_loss"],
  ["New Space Economy, “The orbital insurance market: how underwriters are pricing constellation-scale risk,” Mar. 29, 2026.", "https://newspaceeconomy.ca/2026/03/29/the-orbital-insurance-market-how-underwriters-are-pricing-constellation-scale-risk/"],
  ["L. D. Chaney and N. S. Hirano, Satellite Insurance, white paper, Center for Space Policy and Strategy, The Aerospace Corporation, Nov. 2019.", "https://aerospace.org/sites/default/files/2019-11/Chaney_SatelliteInsurance_11132019.pdf"],
  ["R. Zisk, “The space insurance landscape,” Payload, Oct. 31, 2022.", "https://payloadspace.com/the-space-insurance-landscape/"],
  ["D. J. Kessler and B. G. Cour-Palais, “Collision frequency of artificial satellites: the creation of a debris belt,” J. Geophys. Res., vol. 83, no. A6, pp. 2637–2646, 1978.", null],
  ["U.S. Space Force, 18th Space Defense Squadron, Space-Track.org.", "https://www.space-track.org"],
  ["T. S. Kelso, CelesTrak SATCAT and GP data.", "https://celestrak.org"],
  ["NOAA Space Weather Prediction Center, “Observed solar cycle indices.”", "https://services.swpc.noaa.gov/json/solar-cycle/observed-solar-cycle-indices.json"],
  ["European Space Agency, “ESA declares end of mission for Envisat,” press release PR 15-2012, May 9, 2012.", "https://www.esa.int/Applications/Observing_the_Earth/Envisat/ESA_declares_end_of_mission_for_Envisat"],
  ["NASA Earthdata, “Update: Terra constellation exit maneuvers,” Oct. 2022.", "https://earthdata.nasa.gov/data/alerts-outages/update-terra-constellation-exit-maneuvers"],
  ["D. R. Cox, “Regression models and life-tables,” J. R. Stat. Soc. B, vol. 34, no. 2, pp. 187–220, 1972.", null],
  ["D. Schoenfeld, “Partial residuals for the proportional hazards regression model,” Biometrika, vol. 69, no. 1, pp. 239–241, 1982.", null],
  ["L. J. Wei, “The accelerated failure time model: a useful alternative to the Cox regression model in survival analysis,” Stat. Med., vol. 11, pp. 1871–1879, 1992.", null],
  ["F. E. Harrell, R. M. Califf, D. B. Pryor, K. L. Lee, and R. A. Rosati, “Evaluating the yield of medical tests,” JAMA, vol. 247, no. 18, pp. 2543–2546, 1982.", null],
  ["P. Peduzzi, J. Concato, E. Kemper, T. R. Holford, and A. R. Feinstein, “A simulation study of the number of events per variable in logistic regression analysis,” J. Clin. Epidemiol., vol. 49, no. 12, pp. 1373–1379, 1996.", null],
  ["C. Davidson-Pilon, “lifelines: survival analysis in Python,” J. Open Source Softw., vol. 4, no. 40, p. 1317, 2019.", null],
  ["F. Pedregosa et al., “Scikit-learn: machine learning in Python,” J. Mach. Learn. Res., vol. 12, pp. 2825–2830, 2011.", null],
  ["E. L. Kaplan and P. Meier, “Nonparametric estimation from incomplete observations,” J. Amer. Statist. Assoc., vol. 53, pp. 457–481, 1958.", null],
];
const refSection = [
  unnumbered("References"),
  ...refs.map(([text, url], i) => new Paragraph({
    spacing: { after: 100, line: 260 }, indent: { left: 567, hanging: 567 },
    children: [
      new TextRun({ text: `[${i + 1}]\t`, size: 22 }),
      new TextRun({ text, size: 22 }),
      ...(url ? [new TextRun({ text: " Available: ", size: 22 }),
        new ExternalHyperlink({ link: url, children: [new TextRun({ text: url, size: 22, color: "000000" })] })] : []),
    ],
    tabStops: [{ type: TabStopType.LEFT, position: 567 }],
  })),
];

// ---------- appendix ----------
const code = (text) => new Paragraph({
  spacing: { after: 0, line: 240 }, shading: { fill: "F3F3F3", type: ShadingType.CLEAR, color: "auto" },
  children: [new TextRun({ text, font: "Courier New", size: 19 })],
});
const appendix = [
  new Paragraph({ children: [new PageBreak()] }),
  unnumbered("Appendix A. Reproducing the Results"),
  P("The code, processed data, figures and console logs accompany this report in the submission folder. With Python 3.10 or newer, the following commands reproduce every number and figure in this report. No account or internet connection is needed apart from installing the libraries."),
  ...[
    "cd 3_Source_Code",
    "pip install -r requirements.txt",
    "python -m pytest tests -q",
    "python scripts/run_real_validation.py",
    "python scripts/envisat_case_study.py",
    "python scripts/run_full_analysis.py",
    "python scripts/sensitivity_analysis.py",
    "python scripts/pipeline_smoke_test.py",
    "python scripts/make_report_figures.py",
  ].map(code),
  new Paragraph({ spacing: { after: 160 }, children: [] }),
  P("The single-satellite pipeline runs offline on the committed Envisat and Terra histories, or live on any NORAD catalogue number with a free Space-Track account:"),
  code("python scripts/analyse_satellite.py 27386 --offline --history data/examples/27386_history.csv"),
  new Paragraph({ spacing: { after: 200 }, children: [] }),
  ...table("Main scripts", ["Script", "Purpose"], [
    ["run_real_validation.py", "Detector on four satellites with documented outcomes"],
    ["envisat_case_study.py", "Detection signal for Envisat in detail"],
    ["run_full_analysis.py", "Survival panel, Cox, Weibull and logistic models, pricing"],
    ["sensitivity_analysis.py", "Refits of the adjusted Cox model across 16 configurations"],
    ["pipeline_smoke_test.py", "Synthetic satellites with a planted density effect"],
    ["make_report_figures.py", "Figures used in this report"],
    ["analyse_satellite.py", "Full pipeline on a single satellite"],
  ], [3300, 5726], { align: AlignmentType.LEFT }),
];

// ---------- table of contents ----------
function tocLine(h) {
  const page = tocPages[h.text] != null ? String(tocPages[h.text]) : "";
  return new Paragraph({
    spacing: { after: h.level === 1 ? 80 : 40 }, indent: { left: h.level === 1 ? 0 : 400 },
    tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W, leader: "dot" }],
    children: [new TextRun({ text: h.text, bold: h.level === 1, size: h.level === 1 ? 24 : 22 }),
      new TextRun({ text: `\t${page}`, size: h.level === 1 ? 24 : 22 })],
  });
}

// build content first so headings are collected in order
const content = [...front, ...body, ...refSection, ...appendix];
const tocHeadings = headings.filter(h => h.text !== "Acknowledgements");
function listLine(e) {
  const page = tocPages[e.key] != null ? String(tocPages[e.key]) : "";
  return new Paragraph({
    spacing: { after: 60 }, indent: { left: 1100, hanging: 1100 },
    tabStops: [{ type: TabStopType.LEFT, position: 1100 }, { type: TabStopType.RIGHT, position: TEXT_W, leader: "dot" }],
    children: [new TextRun({ text: e.key.replace(":", ""), size: 22 }),
      new TextRun({ text: `\t${e.title}\t${page}`, size: 22 })],
  });
}
const plainHeading = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
const tocSection = [
  plainHeading("Contents"),
  ...headings.map(tocLine),
  new Paragraph({ children: [new PageBreak()] }),
  plainHeading("List of Figures"),
  ...figList.map(listLine),
  new Paragraph({ spacing: { after: 360 }, children: [] }),
  plainHeading("List of Tables"),
  ...tabList.map(listLine),
  new Paragraph({ children: [new PageBreak()] }),
];

const doc = new Document({
  creator: "Anindy Sharma",
  title: "Pricing Orbital Risk",
  description: "Foundations of Data Science project report",
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: "000000" },
        paragraph: { spacing: { before: 360, after: 200 }, keepNext: true, outlineLevel: 0,
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "000000", space: 4 } } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true, italics: true, color: "000000" },
        paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "steps", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "contrib", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ],
  },
  sections: [
    { properties: { titlePage: true,
        page: { size: { width: PAGE_W, height: 16838 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
      headers: {
        first: new Header({ children: [new Paragraph({ children: [] })] }),
        default: new Header({ children: [new Paragraph({
          tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }],
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "000000", space: 4 } },
          children: [new TextRun({ text: "Pricing Orbital Risk", size: 18, italics: true }),
            new TextRun({ text: "\tA. Sharma, 2024ADPS0220U", size: 18, italics: true })] })] }),
      },
      footers: {
        first: new Footer({ children: [new Paragraph({ children: [] })] }),
        default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
          children: [new TextRun({ children: [PageNumber.CURRENT], size: 20 })] })] }),
      },
      children: [...titlePage, ...tocSection, ...content] },
  ],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync(OUT, buf);
  fs.writeFileSync(path.join(HERE, "headings.json"), JSON.stringify(headings.map(h => h.text)));
  fs.writeFileSync(path.join(HERE, "captions.json"), JSON.stringify([...figList, ...tabList].map(e => e.key)));
  console.log("wrote", OUT, "headings", headings.length);
});
