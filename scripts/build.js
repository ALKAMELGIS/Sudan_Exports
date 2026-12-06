// Builds the paper as DOCX from paper.txt, the analysis tables and the figures.
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  HeadingLevel, BorderStyle, ShadingType, Header, Footer, PageNumber, TabStopType, PageBreak, LevelFormat,
  VerticalAlign, TableLayoutType, ExternalHyperlink
} = require('docx');

const ROOT = process.cwd();
let src = fs.readFileSync(path.join(ROOT, 'scripts/paper.txt'), 'utf8').split('\n');
// ANON=1 builds the anonymised review copy: no name, affiliation, repository links, contributions or acknowledgements
const ANON = process.env.ANON === '1';
if (ANON) {
  const drop = new Set(['HEAD|Author contributions', 'HEAD|Acknowledgements']);
  src = src.filter((l, i) => !drop.has(l) && !drop.has(src[i - 1]))
    .map(l => l.replace(/https:\/\/github\.com\/ALKAMELGIS\/Sudan_Exports/g, '[repository link removed for anonymised review]')
               .replace(/https:\/\/alkamelgis\.github\.io\/Sudan_Exports\/?/g, '[link removed for anonymised review]'));
}
const FONT = 'Times New Roman', SANS = 'Arial';
const INK = '16212B', GREY = '53606B', RULE = '16212B', LIGHT = 'D2D9DF', BAND = 'F2F4F6';
const PAGE_W = 11906, MARGIN = 1440, TEXT_W = PAGE_W - 2 * MARGIN; // A4, 1 inch margins

// ---------- inline text: *italic*, **bold**, URLs ----------
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|https?:\/\/\S+)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith('**')) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else if (t.startsWith('*')) out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    else {
      const url = t.replace(/[).,;]+$/, ''), tail = t.slice(url.length);
      out.push(new ExternalHyperlink({ link: url, children: [new TextRun({ text: url, color: '0F4C81', ...base })] }));
      if (tail) out.push(new TextRun({ text: tail, ...base }));
    }
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}
const P = (text, o = {}) => new Paragraph({ children: runs(text, o.run || {}), alignment: o.align ?? AlignmentType.JUSTIFIED, spacing: { after: o.after ?? 120, before: o.before ?? 0, line: o.line ?? 288 }, indent: o.indent, keepNext: o.keepNext, keepLines: o.keepLines });

// ---------- images ----------
function pngSize(f) { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
function figure(file, caption, narrow) {
  const f = path.join(ROOT, 'paper/figures', file); const [w, h] = pngSize(f); const jf = path.join(ROOT, 'build/jpg', file.replace(/\.png$/, '.jpg')); const useJ = fs.existsSync(jf);
  const maxW = narrow ? 230 : 601, maxH = 640;
  let W = maxW, H = Math.round(h * W / w); if (H > maxH) { H = maxH; W = Math.round(w * H / h); }
  const [lab, ...rest] = caption.split('. ');
  return [
    new Paragraph({ children: [new ImageRun({ type: useJ ? 'jpg' : 'png', data: fs.readFileSync(useJ ? jf : f), transformation: { width: W, height: H }, altText: { title: lab, description: rest.join('. '), name: file } })], alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true }),
    new Paragraph({ children: [new TextRun({ text: lab + '. ', bold: true, font: SANS, size: 17, color: INK }), ...runs(rest.join('. '), { font: SANS, size: 17, color: GREY })], alignment: AlignmentType.LEFT, spacing: { after: 240, line: 252 } })
  ];
}

// ---------- tables ----------
const cellBorder = { top: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, bottom: { style: BorderStyle.SINGLE, size: 2, color: LIGHT }, left: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, right: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' } };
function cell(text, w, o = {}) {
  return new TableCell({
    width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 50, bottom: 50, left: 80, right: 80 }, columnSpan: o.span,
    shading: o.fill ? { type: ShadingType.CLEAR, color: 'auto', fill: o.fill } : undefined,
    borders: { ...cellBorder, bottom: o.head ? { style: BorderStyle.SINGLE, size: 8, color: RULE } : o.rule ? { style: BorderStyle.SINGLE, size: 6, color: RULE } : cellBorder.bottom, top: o.top ? { style: BorderStyle.SINGLE, size: 12, color: RULE } : cellBorder.top },
    children: [new Paragraph({ keepNext: o.keep !== false, keepLines: true, children: runs(String(text), { font: SANS, size: o.size || 16, bold: !!o.bold || !!o.head, color: o.color || INK }), alignment: o.align || AlignmentType.LEFT, spacing: { after: 0, line: 240 } })]
  });
}
function table(caption, note, head, rows, widths, opts = {}) {
  const tot = widths.reduce((a, b) => a + b, 0); const W = widths.map(w => Math.round(w / tot * TEXT_W)); W[W.length - 1] += TEXT_W - W.reduce((a, b) => a + b, 0);
  const al = opts.align || head.map((_, i) => i === 0 ? AlignmentType.LEFT : AlignmentType.RIGHT);
  const trs = [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, W[i], { head: true, top: true, align: al[i] })) })];
  rows.forEach((r, ri) => {
    if (r.panel) { trs.push(new TableRow({ cantSplit: true, children: [cell(r.panel, TEXT_W, { span: W.length, bold: true, fill: BAND })] })); return; }
    if (r.sub) { trs.push(new TableRow({ cantSplit: true, children: r.sub.map((h, i) => cell(h, W[i], { bold: true, color: GREY, align: al[i], rule: true })) })); return; }
    trs.push(new TableRow({ cantSplit: true, children: r.map((v, i) => cell(v, W[i], { align: al[i], bold: opts.boldFirst && i === 0, rule: ri === rows.length - 1, keep: ri !== rows.length - 1 })) }));
  });
  const [lab, ...rest] = caption.split('. ');
  const out = [new Paragraph({ children: [new TextRun({ text: lab + '. ', bold: true, font: SANS, size: 18 }), new TextRun({ text: rest.join('. '), font: SANS, size: 18 })], spacing: { before: 200, after: 80 }, keepNext: true }),
    new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: W, layout: TableLayoutType.FIXED, rows: trs })];
  if (note) out.push(new Paragraph({ children: [new TextRun({ text: 'Note: ', italics: true, font: SANS, size: 15, color: GREY }), ...runs(note, { font: SANS, size: 15, color: GREY })], spacing: { before: 60, after: 240, line: 240 } }));
  else out.push(new Paragraph({ spacing: { after: 160 }, children: [] }));
  return out;
}

// ---------- data for tables ----------
const D = JSON.parse(fs.readFileSync(path.join(ROOT,'web/data.json')));
function csv(f) { const [h, ...r] = fs.readFileSync(path.join(ROOT, 'data/csv', f), 'utf8').trim().split('\n').map(l => l.split(',')); return r.map(x => Object.fromEntries(h.map((k, i) => [k, x[i]]))); }
const A = csv('annual.csv'), E = csv('eras.csv'), CH = csv('chow.csv'), TR = csv('trend.csv');
const m = v => (v / 1e3).toLocaleString('en', { maximumFractionDigits: 0 });
const m1 = v => (v / 1e3).toLocaleString('en', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const pc = (x, d = 0) => (x * 100).toFixed(d) + '%';
const f2 = x => (+x).toFixed(2), f3 = x => (+x).toFixed(3);
const PERIOD = { 'Jan-Dec': 'Jan–Dec', 'Jan-Mar': 'Jan–Mar', 'Jan-Sep': 'Jan–Sep' };
const SH = { ARE: 'UAE', USA: 'United States', GBR: 'United Kingdom', KOR: 'South Korea', CHN: 'China', TUR: 'Türkiye', SAU: 'Saudi Arabia' };
const nm = i => SH[i] || D.names[i]?.[1] || i;
const C = k => D.commodities[k]?.en || k;

const TABLES = {
  coverage: (cap, note) => table(cap, note, ['Year', 'Issue', 'Period', 'Total', 'Petroleum', 'Buyers', 'Goods × buyers', 'Quarterly buyers'],
    D.years.map(y => [y.year, (y.report || '').replace('Jan-Sep', 'Jan–Sep'), PERIOD[y.period] || y.period, m(y.total), pc((y.petroleum || 0) / y.total), Object.keys(y.countries).length, Object.keys(y.cc).length || '—', (y.quarters || []).filter(q => Object.keys(q.countries || {}).length).map(q => q.q).join(', ') || '—']),
    [6, 11, 8, 8, 9, 7, 11, 16], { align: ['left', 'left', 'left', 'right', 'right', 'right', 'right', 'left'].map(a => a === 'left' ? AlignmentType.LEFT : AlignmentType.RIGHT) }),
  eras: (cap, note) => table(cap, note, ['Period', 'Years', 'Mean (US$ bn)', 'Range (US$ bn)', 'CAGR', 'CV', 'Petrol. share', 'Top buyer', 'HHI buyers', 'HHI goods'],
    E.map(e => [e.era.replace(/ \d{4}–\d{4}/, ''), e.era.includes('War') ? '2024–2025' : e.years, (e.mean_total / 1e6).toFixed(2), (e.min_total / 1e6).toFixed(2) + '–' + (e.max_total / 1e6).toFixed(2), pc(+e.cagr, 1), (+e.cv).toFixed(2), pc(+e.pet_share), pc(+e.top1_share), f2(e.hhi_dest), f2(e.hhi_goods)]),
    [11, 11, 9, 14, 9, 6, 9, 9, 9, 9]),
  matrix: (cap, note) => {
    const rows = [];
    for (const yr of [2008, 2018, 2024]) {
      const [h, ...r] = fs.readFileSync(path.join(ROOT, 'data/csv', `matrix_${yr}.csv`), 'utf8').trim().split('\n').map(l => l.split(','));
      rows.push({ panel: String(yr) }); rows.push({ sub: ['Buyer', ...h.slice(1)] });
      r.forEach(x => rows.push([x[0], ...x.slice(1).map(v => +v === 0 ? '—' : (+v).toLocaleString('en', { minimumFractionDigits: 1, maximumFractionDigits: 1 }))]));
    }
    return table(cap, note, ['Year and buyer', '', '', '', '', '', ''], rows, [20, 13, 13, 13, 13, 13, 13]);
  },
  chow: (cap, note) => {
    const lab = { 'log total exports': 'Log total exports', 'petroleum share': 'Petroleum share of exports', 'HHI destinations': 'HHI, destinations' };
    const rows = [];
    for (const s of Object.keys(lab)) CH.filter(r => r.series === s).sort((a, b) => b.F - a.F).slice(0, 3).forEach((r, i) => rows.push([i ? '' : lab[s], r.break_year, (+r.F).toFixed(1), +r.p < 0.001 ? '< 0.001' : (+r.p).toFixed(3), +r.F > 11.79 ? 'yes' : 'no']));
    return table(cap, note, ['Series', 'Break year', 'F', 'p (single date)', 'Above 11.79'], rows, [30, 14, 12, 16, 14]);
  },
  trend: (cap, note) => {
    const T = TR.map(r => ({ ...r, r: +r.r }));
    const up = T.slice().sort((a, b) => b.r - a.r).slice(0, 8), dn = T.slice().sort((a, b) => a.r - b.r).slice(0, 8);
    return table(cap, note, ['Rising', 'r', 'Mean', '2025', 'Falling', 'r', 'Mean', '2025'],
      up.map((u, i) => { const d = dn[i]; return [u.country, u.r.toFixed(2), m1(+u.mean_value), m1(+u.last), d.country, d.r.toFixed(2), m1(+d.mean_value), m1(+d.last)]; }),
      [17, 8, 9, 9, 17, 8, 9, 9], { align: ['l', 'r', 'r', 'r', 'l', 'r', 'r', 'r'].map(a => a === 'l' ? AlignmentType.LEFT : AlignmentType.RIGHT) });
  },
  validate: (cap, note) => {
    const st = { 2011: 1441.7, 2012: 2158.0, 2013: 1048.4, 2014: 1271.3, 2015: 725.5, 2016: 1043.8, 2017: 1558.5, 2018: 832.2, 2019: 1223.0, 2020: 1480.0, 2021: 2848.2, 2022: 2021.9 };
    const rows = Object.entries(st).map(([yr, v]) => { const ours = D.years.find(y => y.year === +yr).commodities.gold / 1e3, d = v - ours; return [yr, ours.toFixed(1), v.toFixed(1), (d >= 0 ? '+' : '−') + Math.abs(d).toFixed(1), Math.abs(d) < 2.5 ? 'agrees' : 'later revision likely']; });
    return table(cap, note, ['Year', 'This dataset', 'STPT (2024)', 'Difference', 'Reading'], rows, [10, 16, 16, 14, 26], { align: [0, 1, 1, 1, 0].map(a => a ? AlignmentType.RIGHT : AlignmentType.LEFT) });
  },
  design: (cap, note) => table(cap, note, ['Element', 'Choice', 'Basis'], [
    ['Flow geometry', 'Curved, symmetric arcs by default; four alternative styles', 'Curved flows read more accurately and are preferred (Jenny et al., 2018)'],
    ['Flow width', 'Proportional to the square root of value; small flows drawn on top', 'Width scaled to quantity, small over large (Jenny et al., 2018)'],
    ['Direction', 'Single origin at Port Sudan; no arrowheads', 'Direction is unambiguous with one origin; arrowheads would add clutter where flows converge'],
    ['Bundling', 'None', 'Flows fan out from one origin and rarely cross (cf. Holten & van Wijk, 2009)'],
    ['Line style choice', 'User selects among five styles', 'The best symbol depends on the task (Koylu & Guo, 2017)'],
    ['Classes', 'Quantile bands of each year\'s buyers', 'Comparable maps in series (Brewer & Pickle, 2002)'],
    ['Colour', 'Categorical hue per good, tinted by value; separate sequential scale for value', 'Distinct schemes for categorical and ordered data (Harrower & Brewer, 2003)'],
    ['Projection', 'Orthographic globe; Equal Earth for whole-world comparison', 'Equal-area world map with a familiar shape (Šavrič et al., 2019)'],
    ['Views', 'Map, panel, timeline, legend and chart linked by one state', 'Overview first, then detail on demand (Shneiderman, 1996); coordinated views (Roberts, 2007)'],
    ['Openness', 'Static files, no server; data and code published', 'FAIR principles (Wilkinson et al., 2016)']
  ], [16, 40, 44], { align: [AlignmentType.LEFT, AlignmentType.LEFT, AlignmentType.LEFT], boldFirst: true }),
  users: (cap, note) => table(cap, note, ['User', 'Question', 'Where the system answers it'], [
    ['Farmer or trader', 'Who buys sesame, and is that market growing?', 'Tick Sesame; the chart ranks buyers by sesame\'s share of their purchases; trend view'],
    ['Exporter', 'Which countries buy livestock besides Saudi Arabia?', 'Tick Livestock; point at each buyer; legend highlight'],
    ['Investor', 'How dependent is Sudan on one buyer, and has that changed?', 'Era timeline with Play; panel sentence; buyers chart'],
    ['Journalist', 'Did gold sales really move to Egypt after the war?', 'Choose 2024, 2025, 2026; colour by main good; select Egypt'],
    ['Official or negotiator', 'What does a partner buy from us, by quarter?', 'Select the country; report selector (Q1–Q4)'],
    ['Student or citizen', 'What does Sudan sell, and to whom?', 'Default view and the About sheet with sources'],
    ['Researcher', 'Where does a figure come from?', 'About sheet links each year to its digest PDF; dataset download']
  ], [18, 38, 44], { align: [AlignmentType.LEFT, AlignmentType.LEFT, AlignmentType.LEFT], boldFirst: true }),
  robust: (cap, note) => {
    const [h, ...r] = fs.readFileSync(path.join(ROOT, 'data/csv', 'robust_era.csv'), 'utf8').trim().split('\n').map(l => l.split(','));
    return table(cap, note, ['Period', 'HHI', 'Normalised HHI', 'Square-root HHI', 'Top-5 share', 'Goods HHI without gold', 'Named buyers'],
      r.map(x => [x[0], f2(x[1]), f2(x[2]), f2(x[3]), pc(+x[4]), f2(x[5]), (+x[6]).toFixed(0)]), [16, 10, 14, 14, 12, 18, 12]);
  },
  annual: (cap, note) => table(cap, note, ['Year', 'Total', 'Pet.', 'Top buyer', 'Share', 'Top good', 'Share', 'HHI buyers', 'H*', 'HHI goods', 'Theil', 'Buyers'],
    A.map(r => [r.year, m(+r.total), pc(+r.pet_share), r.top1, pc(+r.top1_share), r.top_good, pc(+r.top_good_share), f2(r.hhi_dest), f2(r.hhi_dest_norm), f2(r.hhi_goods), f2(r.theil_dest), r.buyers]),
    [6, 8, 6, 11, 7, 10, 7, 8, 6, 8, 7, 7], { align: [0, 1, 1, 0, 1, 0, 1, 1, 1, 1, 1, 1].map(a => a ? AlignmentType.RIGHT : AlignmentType.LEFT) })
};


// ---------- native chart placeholders (filled by native_charts.py) ----------
function capPara(caption) {
  const [lab, ...rest] = caption.split('. ');
  return new Paragraph({ children: [new TextRun({ text: lab + '. ', bold: true, font: SANS, size: 17, color: INK }), ...runs(rest.join('. '), { font: SANS, size: 17, color: GREY })], alignment: AlignmentType.LEFT, spacing: { after: 240, line: 252 } });
}
const ph = (key, kind = 'CHART') => new Paragraph({ children: [new TextRun({ text: '§' + kind + ':' + key + '§' })], alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true, keepLines: true });
function chartFig(key, caption) { return [ph(key), capPara(caption)]; }
function swatchKey(spec, per = 4) {
  // legend under a chart grid: real shaded swatch cells, labels beside them, items in equal columns
  const items = spec.split(';').map(x => x.split('=')), sw = 300, lw = Math.floor(TEXT_W / per) - sw;
  const nb = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, ol = { style: BorderStyle.SINGLE, size: 2, color: 'B9C3CC' };
  const cell = (w, o) => new TableCell({ width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    borders: o.fill ? { top: ol, bottom: ol, left: ol, right: ol } : { top: nb, bottom: nb, left: nb, right: nb },
    margins: { top: 30, bottom: 30, left: o.fill ? 0 : 90, right: 0 }, shading: o.fill ? { type: ShadingType.CLEAR, color: 'auto', fill: o.fill } : undefined,
    children: [new Paragraph({ keepNext: true, keepLines: true, spacing: { after: 0, line: 220 }, children: [new TextRun({ text: o.text || '', font: SANS, size: 15, color: INK })] })] });
  const rows = [];
  for (let i = 0; i < items.length; i += per) {
    const r = items.slice(i, i + per); while (r.length < per) r.push(['', '']);
    rows.push(new TableRow({ cantSplit: true, children: r.flatMap(([t, c]) => [c ? cell(sw, { fill: c }) : cell(sw, {}), cell(lw, { text: t })]) }));
  }
  const W = Array(per).fill([sw, lw]).flat();
  return [new Table({ width: { size: W.reduce((a, c) => a + c, 0), type: WidthType.DXA }, columnWidths: W, layout: TableLayoutType.FIXED,
    borders: { top: nb, bottom: nb, left: nb, right: nb, insideHorizontal: nb, insideVertical: nb }, rows }),
    new Paragraph({ keepNext: true, spacing: { after: 0, line: 120 }, children: [] })];
}
function chartGrid(keys, cols, caption, key) {
  const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, b = { top: none, bottom: none, left: none, right: none };
  const W = Math.floor(TEXT_W / cols), rows = [];
  for (let i = 0; i < keys.length; i += cols) rows.push(new TableRow({ cantSplit: true, children: keys.slice(i, i + cols).map(k => new TableCell({ width: { size: W, type: WidthType.DXA }, borders: b, margins: { top: 40, bottom: 40, left: 0, right: 0 }, children: [ph(k)] })) }));
  return [new Table({ width: { size: W * cols, type: WidthType.DXA }, columnWidths: Array(cols).fill(W), layout: TableLayoutType.FIXED, borders: { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none }, rows }), ...(key ? swatchKey(key) : []), capPara(caption)];
}
function heatTable(caption) {
  const yrs = D.years, tot = {};
  yrs.forEach(y => Object.entries(y.countries).forEach(([k, v]) => tot[k] = (tot[k] || 0) + v));
  const top = Object.keys(tot).sort((a, b) => tot[b] - tot[a]).slice(0, 16);
  const ramp = ['FFFFFF', 'FDE9B5', 'F6B35B', 'E3713A', 'B63A2F', '6B1F3D'];
  const shade = v => { const t = Math.min(1, v / 80) * (ramp.length - 1), i = Math.floor(t), f = t - i; if (i >= ramp.length - 1) return ramp.at(-1);
    const a = parseInt(ramp[i], 16), c = parseInt(ramp[i + 1], 16), mix = (sh) => Math.round(((a >> sh) & 255) + ((((c >> sh) & 255) - ((a >> sh) & 255)) * f));
    return [16, 8, 0].map(sh => mix(sh).toString(16).padStart(2, '0')).join('').toUpperCase(); };
  const nameW = 1500, cw = Math.floor((TEXT_W - nameW) / yrs.length), W = [nameW, ...yrs.map(() => cw)];
  const none = { style: BorderStyle.SINGLE, size: 2, color: 'FFFFFF' }, b = { top: none, bottom: none, left: none, right: none };
  const tc = (text, w, o = {}) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders: b, verticalAlign: VerticalAlign.CENTER, margins: { top: 20, bottom: 20, left: 20, right: 20 },
    shading: o.fill ? { type: ShadingType.CLEAR, color: 'auto', fill: o.fill } : undefined,
    children: [new Paragraph({ keepNext: true, keepLines: true, alignment: o.align || AlignmentType.CENTER, spacing: { after: 0, line: 220 }, children: [new TextRun({ text: String(text), font: SANS, size: o.size || 13, bold: o.bold, color: o.color || INK })] })] });
  const rows = [new TableRow({ tableHeader: true, children: [tc('', nameW), ...yrs.map((y, i) => tc(String(y.year).slice(2), cw, { color: GREY, size: 13 }))] })];
  top.forEach(k => rows.push(new TableRow({ cantSplit: true, children: [tc(nm(k), nameW, { align: AlignmentType.RIGHT, size: 15 }), ...yrs.map(y => { const v = (y.countries[k] || 0) / (y.ctotal || y.total) * 100;
    return tc(v >= 5 ? Math.round(v) : '', cw, { fill: shade(v), color: v > 35 ? 'FFFFFF' : INK }); })] })));
  // colour key: a one-row table, each swatch a real shaded cell with its label beside it
  const kv = [0, 10, 20, 40, 60, 80], sw = 380, lw = 620, kW = [1700, ...kv.flatMap(() => [sw, lw])];
  const nb = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, kb = { top: nb, bottom: nb, left: nb, right: nb };
  const kc = (w, o) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders: o.fill ? { top: { style: BorderStyle.SINGLE, size: 2, color: 'B9C3CC' }, bottom: { style: BorderStyle.SINGLE, size: 2, color: 'B9C3CC' }, left: { style: BorderStyle.SINGLE, size: 2, color: 'B9C3CC' }, right: { style: BorderStyle.SINGLE, size: 2, color: 'B9C3CC' } } : kb,
    verticalAlign: VerticalAlign.CENTER, margins: { top: 30, bottom: 30, left: o.fill ? 0 : 70, right: 0 }, shading: o.fill ? { type: ShadingType.CLEAR, color: 'auto', fill: o.fill } : undefined,
    children: [new Paragraph({ keepNext: true, alignment: o.align || AlignmentType.LEFT, spacing: { after: 0, line: 220 }, children: [new TextRun({ text: o.text || '', font: SANS, size: 15, color: o.bold ? INK : GREY, bold: !!o.bold })] })] });
  const key = new Table({ width: { size: kW.reduce((a, c) => a + c, 0), type: WidthType.DXA }, columnWidths: kW, layout: TableLayoutType.FIXED, alignment: AlignmentType.RIGHT,
    borders: { top: nb, bottom: nb, left: nb, right: nb, insideHorizontal: nb, insideVertical: nb },
    rows: [new TableRow({ cantSplit: true, children: [kc(1700, { text: 'Share of exports', bold: true, align: AlignmentType.RIGHT }), ...kv.flatMap(v => [kc(sw, { fill: shade(v) }), kc(lw, { text: (v === 80 ? '≥ ' : '') + v + '%' })])] })] });
  const gap = new Paragraph({ keepNext: true, spacing: { after: 0, line: 120 }, children: [] });
  return [new Table({ width: { size: W.reduce((a, c) => a + c, 0), type: WidthType.DXA }, columnWidths: W, layout: TableLayoutType.FIXED, rows }), gap, key, capPara(caption)];
}

// ---------- body ----------
const front = [], body = [];

let meta = {}, inRefs = false, refs = [], appendix = [];
let target = body;
const H = (text, level) => new Paragraph({ heading: level, children: [new TextRun({ text })], keepNext: true });
for (const raw of src) {
  const line = raw.trimEnd(); if (!line) continue;
  const [tag, ...rest] = line.split('|');
  if (['TITLE', 'AUTHORS', 'AFFIL', 'ABSTRACT', 'KEYWORDS', 'HIGHLIGHTS'].includes(tag)) { meta[tag] = rest; continue; }
  if (line === 'REFERENCES') { inRefs = true; continue; }
  if (tag === 'REF') { refs.push(rest.join('|')); continue; }
  if (tag === 'APPENDIX') { target = appendix; target.push(H(rest[0], HeadingLevel.HEADING_1)); continue; }
  if (tag === 'CHART') { target.push(...chartFig(rest[0], rest[1])); continue; }
  // VEC: an SVG figure (map or diagram) turned into editable Word shapes by native_shapes.py
  if (tag === 'VEC') { target.push(ph(rest[0], 'VEC'), capPara(rest[1])); continue; }
  if (tag === 'CHARTGRID') { target.push(...chartGrid(rest[0].split(','), +rest[1], rest[2], rest[3])); continue; }
  if (tag === 'HEAT') { target.push(...heatTable(rest[0])); continue; }
  if (tag === 'FIG') { target.push(...figure(rest[0], rest[1], rest[2] === 'narrow')); continue; }
  if (tag === 'TAB') { target.push(...TABLES[rest[0]](rest[1], rest[2])); continue; }
  if (tag === 'EQ') {
    target.push(new Paragraph({ tabStops: [{ type: TabStopType.CENTER, position: TEXT_W / 2 }, { type: TabStopType.RIGHT, position: TEXT_W }], spacing: { before: 120, after: 160 },
      children: [new TextRun({ text: '\t' }), new TextRun({ text: rest[0], italics: true, font: 'Cambria Math', size: 22 }), new TextRun({ text: '\t' + rest[1] })] })); continue;
  }
  if (tag === 'HEAD') { target.push(new Paragraph({ children: [new TextRun({ text: rest[0], bold: true, font: SANS, size: 20 })], spacing: { before: 240, after: 80 }, keepNext: true })); continue; }
  if (line.startsWith('### ')) { target.push(H(line.slice(4), HeadingLevel.HEADING_3)); continue; }
  if (line.startsWith('## ')) { target.push(H(line.slice(3), HeadingLevel.HEADING_2)); continue; }
  if (line.startsWith('# ')) { target.push(H(line.slice(2), HeadingLevel.HEADING_1)); continue; }
  target.push(P(line));
}

// ---------- front matter ----------
front.push(new Paragraph({ children: [new TextRun({ text: 'Research article', font: SANS, size: 17, color: GREY, bold: true })], spacing: { after: 160 } }));
front.push(new Paragraph({ children: [new TextRun({ text: meta.TITLE[0], font: FONT, size: 36, bold: true, color: INK })], spacing: { after: 240, line: 300 } }));
if (!ANON) front.push(new Paragraph({ children: [new TextRun({ text: meta.AUTHORS[0], font: FONT, size: 24 })], spacing: { after: 60 } }));
front.push(new Paragraph({ children: [new TextRun({ text: ANON ? 'Author details removed for anonymised review' : meta.AFFIL[0], font: FONT, size: 18, color: GREY, italics: true })], spacing: { after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: RULE, space: 8 } } }));
front.push(new Paragraph({ children: [new TextRun({ text: 'Abstract', font: SANS, size: 20, bold: true })], spacing: { before: 240, after: 80 } }));
front.push(P(meta.ABSTRACT[0], { run: { size: 20 }, line: 264 }));
front.push(new Paragraph({ children: [new TextRun({ text: 'Keywords: ', font: SANS, size: 18, bold: true }), new TextRun({ text: meta.KEYWORDS[0], font: FONT, size: 20, italics: true })], spacing: { before: 120, after: 120 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: RULE, space: 8 } } }));
front.push(new Paragraph({ children: [new TextRun({ text: 'JEL classification: ', font: SANS, size: 18, bold: true }), new TextRun({ text: 'F14; O13; O55; Q32; C82', font: FONT, size: 20 })], spacing: { after: 120 } }));

const refParas = [H('References', HeadingLevel.HEADING_1), ...refs.sort((a, b) => a.localeCompare(b, 'en', { sensitivity: 'base' })).map(r => new Paragraph({ children: runs(r, { size: 19 }), indent: { left: 400, hanging: 400 }, spacing: { after: 80, line: 252 }, alignment: AlignmentType.LEFT }))];

const doc = new Document({
  creator: ANON ? '' : 'Mohamed Alkamel', title: meta.TITLE[0], description: 'Research article on Sudan\'s export destinations, 2003–2026',
  styles: {
    default: { document: { run: { font: FONT, size: 22, color: INK } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true, color: INK }, paragraph: { spacing: { before: 360, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 24, bold: true, italics: false, color: INK }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 22, bold: true, italics: true, color: INK }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 2 } }
    ]
  },
  numbering: { config: [{ reference: 'hl', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: 16838 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN, header: 708, footer: 708 } } },
    headers: { default: new Header({ children: [new Paragraph({ children: [new TextRun({ text: 'Sudan\'s export destinations, 2003–2026', font: SANS, size: 15, color: GREY })], alignment: AlignmentType.RIGHT })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ children: [new TextRun({ children: [PageNumber.CURRENT], font: SANS, size: 17, color: GREY })], alignment: AlignmentType.CENTER })] }) },
    children: [...front, new Paragraph({ children: [new PageBreak()] }), ...body, ...refParas, new Paragraph({ children: [new PageBreak()] }), ...appendix]
  }]
});
Packer.toBuffer(doc).then(b => { const out = path.join(ROOT, 'paper', ANON ? 'Sudan exports 2003-2026 paper anonymised.docx' : 'Sudan exports 2003-2026 paper.docx'); fs.writeFileSync(out, b); console.log('wrote', out, b.length); });
