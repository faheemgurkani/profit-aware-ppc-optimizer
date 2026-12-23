/* DataFlow: an animated, step-by-step walk-through of how the project's data is loaded, cleaned,
   rolled up into features, transformed and regularised, split, used to train and select the models,
   and finally used to decide and evaluate. Every number comes from the committed tables.

   Shared by frontend/static/index.html (loaded as a file) and presentation/index.html (inlined,
   so the deck stays a single offline file). Keep the two copies identical.

   Usage: const flow = DataFlow(svgElement); flow.show(i) for i in 0 .. flow.steps - 1; flow.stop(). */
window.DataFlow = (svg) => {
  const NS = 'http://www.w3.org/2000/svg', RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const EZ = 'cubic-bezier(.2,.7,.2,1)';
  const el = (tag, at = {}, par) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (par) par.appendChild(e); return e; };
  const T = (par, x, y, s, cls = 'df-s', a = 'start') => { const t = el('text', { x, y, 'text-anchor': a, class: cls }, par); t.textContent = s; return t; };
  const anim = (e, kf, o = {}) => (RM || !e.animate) ? null : e.animate(kf, { duration: 700, easing: EZ, fill: 'backwards', ...o });
  const fade = (e, d = 0, y = 10) => anim(e, [{ opacity: 0, transform: `translateY(${y}px)` }, { opacity: 1, transform: 'none' }], { delay: d });
  const slide = (e, d = 0, x = -16) => anim(e, [{ opacity: 0, transform: `translateX(${x}px)` }, { opacity: 1, transform: 'none' }], { delay: d });
  const grow = (e, d = 0, o = '0 50%', ax = 'X', dur = 800) => { e.style.transformBox = 'fill-box'; e.style.transformOrigin = o; anim(e, [{ transform: `scale${ax}(0)` }, { transform: 'none' }], { delay: d, duration: dur }); };
  const draw = (p, d = 0, dur = 800) => {
    if (RM || !p.animate) return; const L = p.getTotalLength(); p.style.strokeDasharray = L;
    const a = p.animate([{ strokeDashoffset: L }, { strokeDashoffset: 0 }], { delay: d, duration: dur, easing: EZ, fill: 'backwards' });
    a.onfinish = () => { p.style.strokeDasharray = ''; };
  };
  let timers = [];
  const later = (f, ms) => { timers.push(setTimeout(f, RM ? 0 : ms)); };
  const count = (t, to, d = 0, fmt = v => Math.round(v).toLocaleString('en-US')) => {
    if (RM) { t.textContent = fmt(to); return; }
    t.textContent = fmt(0); const t0 = performance.now() + d, dur = 900;
    const step = now => { const k = Math.min(1, Math.max(0, (now - t0) / dur)); t.textContent = fmt(to * (1 - Math.pow(1 - k, 3))); if (k < 1) raf.push(requestAnimationFrame(step)); };
    raf.push(requestAnimationFrame(step));
  };
  let raf = [];
  const tick = (par, x, y, d) => { const p = el('path', { d: `M${x},${y} l6,6 l12,-14`, class: 'df-tick' }, par); draw(p, d, 400); return p; };
  const lock = (par, x, y) => { const g = el('g', { class: 'df-lock' }, par); el('rect', { x, y: y + 7, width: 14, height: 11, rx: 2 }, g); el('path', { d: `M${x + 3},${y + 7} v-3 a4,4 0 0 1 8,0 v3` }, g); return g; };
  const arrow = (par, d, cls = 'df-ln') => el('path', { d, class: cls, 'marker-end': 'url(#df-ah)' }, par);

  svg.setAttribute('viewBox', '0 0 1600 560');
  svg.innerHTML = '';
  const style = el('style', {}, svg);
  style.textContent = `
    .df-t{fill:var(--ink);font-size:20px;font-weight:600;letter-spacing:-.01em}
    .df-s{fill:var(--soft);font-size:16px}
    .df-d{fill:var(--dim);font-size:14px}
    .df-k{fill:var(--ink);font-size:16px;font-weight:600}
    .df-n{fill:var(--ink);font-size:32px;font-weight:600;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
    .df-m{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:14px;fill:var(--soft)}
    .df-box{fill:none;stroke:var(--line2);stroke-width:1}
    .df-boxk{fill:none;stroke:var(--ink);stroke-width:1.5}
    .df-ink{fill:var(--ink)} .df-mid{fill:var(--soft)} .df-low{fill:var(--faint)} .df-line{fill:var(--line2)}
    .df-ln{fill:none;stroke:var(--line2);stroke-width:1.5} .df-lnk{fill:none;stroke:var(--ink);stroke-width:1.5}
    .df-dash{fill:none;stroke:var(--dim);stroke-width:1.2;stroke-dasharray:4 4}
    .df-tick{fill:none;stroke:var(--ink);stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
    .df-strike{stroke:var(--ink);stroke-width:1.5}
    .df-lock rect{fill:none;stroke:var(--soft);stroke-width:1.5} .df-lock path{fill:none;stroke:var(--soft);stroke-width:1.5}
    .df-chip text{fill:var(--dim);font-size:14px} .df-chip rect{fill:var(--line2)}
    .df-chip.done rect{fill:var(--soft)} .df-chip.on rect{fill:var(--ink)} .df-chip.on text{fill:var(--ink);font-weight:600}
    .df-hatch{fill:url(#df-hatch);stroke:var(--line2)}
    .df-pk{fill:var(--ink)}`;
  const defs = el('defs', {}, svg);
  const mk = el('marker', { id: 'df-ah', viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto' }, defs);
  el('path', { d: 'M0 0L10 5L0 10z', fill: 'var(--soft)' }, mk);
  const ht = el('pattern', { id: 'df-hatch', width: 6, height: 6, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' }, defs);
  el('line', { x1: 0, y1: 0, x2: 0, y2: 6, stroke: 'var(--faint)', 'stroke-width': 2 }, ht);

  const STEPS = [
    { k: 'Load', t: 'Load two sources', d: 'Real text from Amazon’s ESCI dataset, and simulated ad performance for 60 of its products. The true conversion rates are locked away.' },
    { k: 'Clean', t: 'Clean and validate', d: 'Amazon-style report headers are mapped to one schema. Ratio columns are dropped, because ratios must be recomputed from sums.' },
    { k: 'Features', t: 'Weekly roll-up and features', d: 'Days become weeks. Each row then looks back over 1, 2, 4 and 8 weeks, using only weeks before the one it predicts.' },
    { k: 'Transform', t: 'Transform and regularise', d: 'Skewed counts are log-scaled, rates logit-scaled, gaps filled, everything standardised. Thin evidence is shrunk toward the product.' },
    { k: 'Split', t: 'Split without leakage', d: 'The forecaster is split by time, relevance by query, and the rule sets by simulated world. The final test is opened once.' },
    { k: 'Train', t: 'Train and select', d: 'Five forecasters compete on validation log loss. A more complex model wins only if it is significantly better.' },
    { k: 'Use', t: 'Decide and evaluate', d: 'The chosen models score every term each week. The rule sets act, and the simulator scores them against the hidden truth.' },
  ];
  const sw = 1600 / STEPS.length;
  const strip = el('g', {}, svg);
  const chips = STEPS.map((s, i) => { const g = el('g', { class: 'df-chip' }, strip); el('rect', { x: i * sw, y: 0, width: sw - 10, height: 3 }, g); T(g, i * sw, 28, `${String(i + 1).padStart(2, '0')}  ${s.k}`, ''); return g; });
  const stage = el('g', { transform: 'translate(0,78)' }, svg);

  /* 1 · load */
  const s1 = g => {
    const card = (x, title, sub, nums, rows, hdr, d0) => {
      const c = el('g', {}, g); fade(c, d0);
      T(c, x, 18, title, 'df-t'); T(c, x, 44, sub, 'df-d');
      nums.forEach(([v, lab, fmt], i) => { const t = T(c, x + i * 250, 104, '0', 'df-n'); count(t, v, d0 + 200 + i * 120, fmt); T(c, x + i * 250, 130, lab, 'df-d'); });
      el('line', { x1: x, x2: x + 720, y1: 168, y2: 168, stroke: 'var(--line2)' }, c);
      hdr.forEach(([h, dx, a]) => T(c, x + dx, 160, h, 'df-d', a || 'start'));
      rows.forEach((r, i) => { const rg = el('g', {}, c); r.forEach(([s, dx, a, cls]) => T(rg, x + dx, 198 + i * 34, s, cls || 'df-s', a || 'start')); el('line', { x1: x, x2: x + 720, y1: 210 + i * 34, y2: 210 + i * 34, stroke: 'var(--line)' }, rg); slide(rg, d0 + 700 + i * 160); });
    };
    card(0, 'ESCI · real text', 'Amazon Shopping Queries dataset · Apache-2.0 · US, small version',
      [[601354, 'search–product pairs'], [29844, 'unique searches'], [4, 'labels: E, S, C, I']],
      [[['mini projector', 0], ['CiBest video projector', 300], ['E', 720, 'end', 'df-k']], [['card games for adults', 0], ['party card game', 300], ['E', 720, 'end', 'df-k']],
       [['apple charger', 0], ['braided Lightning cable', 300], ['S', 720, 'end', 'df-k']], [['phone case', 0], ['screen protector', 300], ['C', 720, 'end', 'df-k']],
       [['garden hose nozzle', 0], ['iPhone 11 case', 300], ['I', 720, 'end', 'df-k']]],
      [['Search', 0], ['Product (title, shortened)', 300], ['Label', 720, 'end']], 0);
    card(880, 'Simulator · synthetic ad performance', 'search_term_report.parquet · laid out like Amazon’s Search Term report',
      [[27069, 'rows × 16 columns'], [182, 'days = 26 weeks'], [1058, 'search terms, 60 products']],
      [[['2026-01-05', 0, '', 'df-m'], ['mini projector', 130], ['2', 470, 'end'], ['$1.06', 580, 'end'], ['0', 720, 'end']],
       [['2026-02-14', 0, '', 'df-m'], ['whey protein', 130], ['1', 470, 'end'], ['$0.96', 580, 'end'], ['1', 720, 'end']],
       [['2026-02-25', 0, '', 'df-m'], ['mini projector', 130], ['5', 470, 'end'], ['$3.29', 580, 'end'], ['1', 720, 'end']],
       [['2026-03-17', 0, '', 'df-m'], ['picture frame', 130], ['11', 470, 'end'], ['$11.07', 580, 'end'], ['1', 720, 'end']],
       [['2026-05-14', 0, '', 'df-m'], ['star wars lego', 130], ['1', 470, 'end'], ['$0.94', 580, 'end'], ['0', 720, 'end']]],
      [['Date', 0], ['Search term', 130], ['Clicks', 470, 'end'], ['Spend', 580, 'end'], ['Orders', 720, 'end']], 250);
    const f = el('g', {}, g); fade(f, 1700);
    el('line', { x1: 0, x2: 1600, y1: 410, y2: 410, stroke: 'var(--line)' }, f);
    lock(f, 0, 430); T(f, 28, 446, 'ground_truth.parquet holds each term’s true conversion rate. Only the evaluation reads it; no model ever sees it.', 'df-s');
  };

  /* 2 · clean */
  const s2 = g => {
    T(g, 0, 18, 'Amazon export header', 'df-d'); T(g, 470, 18, 'Canonical column', 'df-d');
    const M = [['Customer Search Term', 'search_term'], ['Match Type', 'match_type  (lower-cased)'], ['Impressions', 'impressions'], ['Clicks', 'clicks'], ['Spend   "$1.06"', 'spend   1.06'],
      ['7 Day Total Orders (#)', 'orders'], ['7 Day Total Sales', 'sales'], ['Click-Thru Rate (CTR)', null], ['Cost Per Click (CPC)', null], ['ACOS · ROAS · Conversion Rate', null]];
    M.forEach(([a, b], i) => {
      const y = 56 + i * 36, r = el('g', {}, g); slide(r, 100 + i * 90);
      const ta = T(r, 0, y, a, b ? 'df-s' : 'df-d');
      if (b) { const p = arrow(r, `M330,${y - 5} L450,${y - 5}`); draw(p, 300 + i * 90, 500); T(r, 470, y, b, 'df-k'); }
      else { const s = el('line', { x1: 0, x2: (ta.getComputedTextLength ? ta.getComputedTextLength() : 300) + 4, y1: y - 5, y2: y - 5, class: 'df-strike' }, r); grow(s, 900 + i * 120); T(r, 470, y, 'dropped: recomputed from sums later', 'df-d'); }
      void ta;
    });
    el('line', { x1: 860, x2: 860, y1: 0, y2: 420, stroke: 'var(--line)' }, g);
    T(g, 920, 18, 'Checks on every row', 'df-d');
    ['Money, percentages and dates parsed into numbers', 'Search terms lower-cased, spaces normalised', 'Counts must be ≥ 0', 'clicks ≤ impressions: violations flagged, not deleted', 'Duplicate rows summed and logged', 'Campaign and ad-group names hashed into IDs', 'Types enforced by a pandera schema']
      .forEach((s, i) => { const y = 56 + i * 48; const r = el('g', {}, g); fade(r, 500 + i * 140, 6); tick(r, 920, y - 10, 600 + i * 140); T(r, 960, y, s, 'df-s'); });
    const n = el('g', {}, g); fade(n, 1700);
    T(n, 0, 446, 'Why drop the ratios? The average of daily CTRs is not the CTR of the week. Only additive columns are kept, and every rate is recomputed after summing.', 'df-s');
  };

  /* 3 · weekly roll-up and features */
  const s3 = g => {
    T(g, 0, 18, '182 daily rows of one search term', 'df-d');
    const x0 = 0, dw = 1600 / 182;
    const H = i => 4 + Math.abs(Math.sin(i * 1.7) * 18 + Math.sin(i * .31) * 10);
    for (let i = 0; i < 182; i++) { const r = el('rect', { x: x0 + i * dw + .5, y: 76 - H(i), width: Math.max(1, dw - 1.5), height: H(i), class: 'df-low' }, g); grow(r, i * 4, '50% 100%', 'Y', 400); }
    T(g, 0, 120, '→ 26 weekly rows: additive columns summed, every ratio recomputed, the last week marked provisional', 'df-d');
    const ww = 1600 / 26;
    for (let w = 0; w < 26; w++) {
      let s = 0; for (let i = w * 7; i < w * 7 + 7; i++) s += H(i);
      const h = s / 4.2, r = el('rect', { x: w * ww + 3, y: 196 - h, width: ww - 6, height: h, class: w === 25 ? 'df-hatch' : 'df-mid' }, g); grow(r, 900 + w * 30, '50% 100%', 'Y', 500);
    }
    // windows
    const t = 18, cw = 1600 / 26, y0 = 250;
    T(g, 0, y0, 'Features for one row: predict week 18 from weeks before it', 'df-d');
    for (let w = 1; w <= 26; w++) {
      const r = el('rect', { x: (w - 1) * cw + 3, y: y0 + 120, width: cw - 6, height: 26, class: w < t ? 'df-mid' : w === t ? 'df-ink' : 'df-low' }, g); fade(r, 1500 + w * 15, 0);
      if (w % 2 === 1 || w === t) T(g, (w - .5) * cw, y0 + 168, String(w), w === t ? 'df-k' : 'df-d', 'middle');
    }
    [[1, 'last week'], [2, '2 weeks'], [4, '4 weeks'], [8, '8 weeks']].forEach(([k, lab], i) => {
      const xa = (t - 1 - k) * cw + 3, xb = (t - 1) * cw - 3, y = y0 + 104 - i * 22;
      const p = el('path', { d: `M${xa},${y + 8} L${xa},${y} L${xb},${y} L${xb},${y + 8}`, class: 'df-lnk' }, g); draw(p, 1900 + i * 200, 500);
      const l = T(g, xa - 10, y + 5, lab, 'df-d', 'end'); fade(l, 2000 + i * 200, 0);
    });
    const fu = el('g', {}, g); fade(fu, 2700);
    T(fu, (t + .2) * cw, y0 + 112, 'target: week 18 sales ÷ clicks', 'df-k'); T(fu, (t + 1.6) * cw, y0 + 205, 'later weeks: never used', 'df-d');
    T(fu, 0, y0 + 205, 'Model table: 33,621 rows × 67 columns · 52 features', 'df-k');
  };

  /* 4 · transform and regularise */
  const s4 = g => {
    const P = 5, pw = 1600 / P, ph = 220;
    const panel = (i, title, formula, note) => {
      const x = i * pw, c = el('g', {}, g); fade(c, i * 220);
      T(c, x, 18, title, 'df-k'); T(c, x, 42, formula, 'df-m');
      note.forEach((n, j) => T(c, x, 316 + j * 22, n, 'df-d'));
      el('line', { x1: x, x2: x + pw - 40, y1: 290, y2: 290, stroke: 'var(--line)' }, c);
      return { c, x, y: 60, w: pw - 40, h: ph };
    };
    // 1 log1p
    { const { c, x, y, w, h } = panel(0, 'Log-scale counts and money', 'x → log(1 + x)', ['clicks, orders, spend, sales,', 'price: long right tails']);
      const A1 = [60, 34, 20, 13, 9, 6, 4, 3, 2, 2, 1, 1], A2 = [10, 18, 26, 32, 30, 25, 19, 13, 9, 6, 4, 2], bw = w / A1.length;
      const bars = A1.map((v, j) => el('rect', { x: x + j * bw + 2, y: y + h - v * 3, width: bw - 4, height: v * 3, class: 'df-mid' }, c));
      bars.forEach((b, j) => grow(b, 200 + j * 30, '50% 100%', 'Y', 500));
      later(() => bars.forEach((b, j) => { b.setAttribute('y', y + h - A2[j] * 3); b.setAttribute('height', A2[j] * 3); b.setAttribute('class', 'df-ink'); b.style.transition = 'y .9s, height .9s'; }), 1300);
      el('line', { x1: x, x2: x + w, y1: y + h, y2: y + h, stroke: 'var(--line2)' }, c); }
    // 2 logit
    { const { c, x, y, w, h } = panel(1, 'Logit-scale the rates', 'p → log(p / (1 − p))', ['CVR, CTR and priors, clipped', 'to [0.0001, 0.9999] first']);
      el('line', { x1: x, x2: x + w, y1: y + h / 2, y2: y + h / 2, stroke: 'var(--line)' }, c); el('line', { x1: x + w / 2, x2: x + w / 2, y1: y, y2: y + h, stroke: 'var(--line)' }, c);
      let d = ''; for (let k = 0; k <= 60; k++) { const p = .01 + .98 * k / 60, l = Math.log(p / (1 - p)); d += `${k ? 'L' : 'M'}${x + p * w},${y + h / 2 - l * h / 10}`; }
      const p = el('path', { d, class: 'df-lnk', 'stroke-width': 2.5 }, c); draw(p, 500, 1100);
      T(c, x + w, y + h + 18, 'rate 1', 'df-d', 'end'); T(c, x, y + h + 18, '0', 'df-d'); }
    // 3 impute
    { const { c, x, y, w } = panel(2, 'Fill gaps with the median', 'NaN → median of training rows', ['ACOS is undefined with no sales;', 'a “missing ACOS” share is kept']);
      const cs = (w - 10) / 6;
      for (let r = 0; r < 5; r++) for (let q = 0; q < 6; q++) {
        const gap = (r * 6 + q) % 7 === 3, cell = el('rect', { x: x + q * cs + 2, y: y + 20 + r * 38, width: cs - 6, height: 30, class: gap ? 'df-dash' : 'df-low' }, c);
        if (gap) later(() => { cell.setAttribute('class', 'df-ink'); fade(cell, 0, 0); }, 1200 + r * 120);
      } }
    // 4 standardise
    { const { c, x, y, w, h } = panel(3, 'Standardise', 'z = (x − mean) / std', ['every feature on the same scale,', 'so one penalty fits all weights']);
      const bell = (cx, s, k) => { let d = ''; for (let i = -40; i <= 40; i++) { const u = i / 10; d += `${i === -40 ? 'M' : 'L'}${cx + u * s},${y + h - k * Math.exp(-u * u / 2)}`; } return d; };
      el('line', { x1: x, x2: x + w, y1: y + h, y2: y + h, stroke: 'var(--line2)' }, c);
      const zx = x + w / 2; el('line', { x1: zx, x2: zx, y1: y + 10, y2: y + h + 6, stroke: 'var(--line2)', 'stroke-dasharray': '3 3' }, c); T(c, zx, y + h + 22, '0', 'df-d', 'middle');
      const g1 = el('path', { d: bell(x + w * .78, 14, 70), class: 'df-ln', 'stroke-width': 2 }, c); draw(g1, 300, 700);
      const g2 = el('path', { d: bell(zx, 32, 150), class: 'df-lnk', 'stroke-width': 2.5 }, c); g2.style.opacity = 0;
      later(() => { g2.style.opacity = 1; draw(g2, 0, 900); g1.style.transition = 'opacity .6s'; g1.style.opacity = .35; }, 1200); }
    // 5 shrinkage
    { const { c, x, y, w, h } = panel(4, 'Shrink thin evidence', 'empirical-Bayes Beta prior', ['few clicks: pulled to the product’s', 'rate · many clicks: stay put']);
      const py = y + h * .55; el('line', { x1: x, x2: x + w, y1: py, y2: py, class: 'df-dash' }, c); T(c, x, py + 22, 'product prior', 'df-d');
      [[.08, 1, .05], [.2, 2, .9], [.34, 25, .62], [.48, 1, .02], [.62, 60, .42], [.76, 3, .95], [.9, 12, .3]].forEach(([fx, n, r], j) => {
        const cy0 = y + h - r * h, cy1 = py + (cy0 - py) * (n / (n + 6)), d = el('circle', { cx: x + fx * w, cy: cy0, r: 3 + Math.sqrt(n) * 1.3, class: n >= 12 ? 'df-ink' : 'df-mid' }, c);
        fade(d, 300 + j * 80, 0); later(() => { d.style.transition = 'cy 1s cubic-bezier(.2,.7,.2,1)'; d.setAttribute('cy', cy1); }, 1400 + j * 60);
      }); }
    const n = el('g', {}, g); fade(n, 1600);
    T(n, 0, 410, 'Regularisation', 'df-k');
    T(n, 0, 436, 'L2 penalty on the logistic weights (C = 1) · empirical-Bayes prior per product · LightGBM: early stopping (51 rounds) and at least 50 rows per leaf · intervals widen when evidence is thin', 'df-s');
  };

  /* 5 · split */
  const s5 = g => {
    const x0 = 230, cw = 44, W25 = 25 * cw;
    T(g, 0, 18, 'Forecaster · split by time, never shuffled (target weeks 1–25)', 'df-k');
    const lg = el('g', {}, g); [['df-mid', 'train'], ['df-boxk', 'validation (dev)'], ['df-low', 'not used in this fold'], ['df-hatch', 'final test']].forEach(([c, l], i) => { el('rect', { x: 760 + i * 190, y: 4, width: 16, height: 16, class: c }, lg); T(lg, 784 + i * 190, 18, l, 'df-d'); });
    const rows = [['Fold 1', 15, [16, 17], '7,320 train · 1,027 val'], ['Fold 2', 17, [18, 19], '8,347 · 1,092'], ['Fold 3', 19, [20, 21], '9,439 · 1,046']];
    rows.forEach(([lab, tr, va, n], i) => {
      const y = 44 + i * 40, r = el('g', {}, g); fade(r, 200 + i * 300, 0);
      T(r, 0, y + 20, lab, 'df-s');
      for (let w = 1; w <= 25; w++) {
        const cls = w <= tr ? 'df-mid' : va.includes(w) ? 'df-boxk' : w >= 22 ? 'df-hatch' : 'df-low';
        const c = el('rect', { x: x0 + (w - 1) * cw + 2, y, width: cw - 4, height: 28, class: cls }, r); grow(c, 200 + i * 300 + w * 18, '0 50%', 'X', 300);
      }
      T(r, x0 + W25 + 24, y + 20, n, 'df-d');
    });
    const tr = el('g', {}, g); fade(tr, 1300, 0);
    T(tr, 0, 184, 'Final test', 'df-k');
    for (let w = 22; w <= 25; w++) el('rect', { x: x0 + (w - 1) * cw + 2, y: 164, width: cw - 4, height: 28, class: 'df-hatch' }, tr);
    lock(tr, x0 + 21 * cw - 30, 168); T(tr, x0 + W25 + 24, 184, '2,178 rows · opened once', 'df-d');
    for (let w = 1; w <= 25; w += 4) T(tr, x0 + (w - .5) * cw, 212, String(w), 'df-d', 'middle');
    // relevance
    const ry = 262, rw = W25 + x0;
    T(g, 0, ry, 'Relevance · ESCI split by query, so no search appears in two parts', 'df-k');
    [[0, .7, 'df-mid', 'train · 3,500 searches · 70,759 pairs'], [.7, .15, 'df-boxk', 'validation · 750 · 14,685'], [.85, .15, 'df-hatch', 'test · 750 · 15,258']].forEach(([a, b, c, l], i) => {
      const r = el('rect', { x: a * rw + 2, y: ry + 16, width: b * rw - 4, height: 30, class: c }, g); grow(r, 1600 + i * 200, '0 50%', 'X', 600);
      const t = T(g, a * rw + 2, ry + 70, l, 'df-d'); fade(t, 1700 + i * 200, 0);
    });
    T(g, rw + 24, ry + 36, 'calibration + threshold', 'df-d'); T(g, rw + 24, ry + 56, 'fitted on validation only', 'df-d');
    // seeds
    const sy = 378;
    T(g, 0, sy, 'Rule sets · split by simulated world (seed)', 'df-k');
    [['Development · seeds 2000–2009', 'design and tuning only'], ['Confirmation · seeds 3000–3019', 'held out, run once, hypotheses fixed'], ['Stress tests · 5 worlds per scenario', 'noisier, shorter, weaker relevance']].forEach(([a, b], i) => {
      const x = i * 540, r = el('g', {}, g); fade(r, 2200 + i * 200);
      el('rect', { x, y: sy + 16, width: 500, height: 58, class: i === 1 ? 'df-boxk' : 'df-box' }, r);
      T(r, x + 16, sy + 41, a, i === 1 ? 'df-k' : 'df-s'); T(r, x + 16, sy + 62, b, 'df-d');
    });
  };

  /* 6 · train and select */
  const s6 = g => {
    T(g, 0, 18, 'Chosen on the validation folds: a more complex model must lower log loss significantly (paired bootstrap)', 'df-k');
    const M = [['M0', 'Global rate', .3506, ''], ['M1', 'Rolling mean', .6197, 'rejected: worse than M0 on validation'], ['M2', 'Empirical Bayes', .3248, 'accepted: log loss 0.029 lower than M0'],
      ['M3', 'Logistic regression', .3193, 'accepted: 0.0040 lower than M2, 95% CI [0.0015, 0.0066]'], ['M4', 'LightGBM', .3202, 'rejected: 0.0009 lower, but the CI includes 0']];
    const bx = 260, bmax = 520, sc = v => (v - .28) / (.64 - .28) * bmax;
    M.forEach(([id, nm, v, note], i) => {
      const y = 54 + i * 56, sel = id === 'M3', r = el('g', {}, g); fade(r, 150 + i * 160, 0);
      T(r, 0, y + 20, `${id} · ${nm}`, sel ? 'df-k' : 'df-s');
      const b = el('rect', { x: bx, y: y + 4, width: sc(v), height: 22, class: sel ? 'df-ink' : 'df-low' }, r); grow(b, 300 + i * 160);
      T(r, bx + sc(v) + 10, y + 21, v.toFixed(4), sel ? 'df-k' : 'df-d');
      if (note) T(r, bx, y + 46, note, sel ? 'df-s' : 'df-d');
    });
    T(g, 0, 372, 'Bars: log loss on the final test (weeks 22–25), lower is better', 'df-d');
    // inside M3
    const x = 960, c = el('g', {}, g); fade(c, 900);
    T(c, x, 54, 'Inside the selected model (M3)', 'df-k');
    const B = ['52 features', 'log1p · logit', 'median imputation', 'standardise', 'logistic regression · L2, C = 1', 'p̂ with an 80% interval'];
    B.forEach((s, i) => {
      const y = 74 + i * 50, last = i === B.length - 1;
      const r = el('rect', { x, y, width: 380, height: 34, class: last ? 'df-boxk' : 'df-box' }, c); fade(r, 1000 + i * 120, 0);
      const t = T(c, x + 14, y + 23, s, last ? 'df-k' : 'df-s'); fade(t, 1000 + i * 120, 0);
      if (i < B.length - 1) { const a = arrow(c, `M${x + 190},${y + 34} L${x + 190},${y + 48}`); draw(a, 1100 + i * 120, 200); }
    });
    T(c, x + 400, 191, 'each row weighted by its clicks:', 'df-d'); T(c, x + 400, 211, 'sales count as 1s, the rest as 0s', 'df-d');
    T(c, x + 400, 341, 'Beta-posterior width, re-centred', 'df-d'); T(c, x + 400, 361, 'covers the true rate 82.6% of the time', 'df-d');
    const pk = el('circle', { cx: x + 190, cy: 74, r: 5, class: 'df-pk' }, c);
    if (!RM && pk.animate) pk.animate([{ transform: 'translateY(0)', opacity: 0 }, { opacity: 1, offset: .1 }, { transform: 'translateY(226px)', opacity: 1, offset: .9 }, { transform: 'translateY(226px)', opacity: 0 }], { duration: 2400, delay: 1800, iterations: Infinity });
    const n = el('g', {}, g); fade(n, 1800);
    el('line', { x1: 0, x2: 1600, y1: 404, y2: 404, stroke: 'var(--line)' }, n);
    T(n, 0, 434, 'Relevance: MiniLM sentence embeddings → cosine similarity → Platt calibration (validation) → threshold 0.7217 maximising macro-F1 (validation) → test macro-F1 0.609', 'df-s');
  };

  /* 7 · use and evaluate */
  const s7 = g => {
    const B = [['Trained models', 'forecaster M3 + MiniLM', 'log loss 0.319 vs 0.351 global'], ['Score every term', 'features as of last week', '1,523 terms in about 0.1 s'],
      ['Rule sets decide', 'EV gate · bid guardrails', 'terms waiting: v1 87% → v2_safe 67%'], ['Simulator replays', '4 weeks · same random draws', '20 worlds, seeds 3000–3019'],
      ['Scored vs hidden truth', 'true profit · wrong decisions', '+$659 per world vs v1 · 20/20']];
    const bw = 280, gap = (1600 - 5 * bw) / 4, y = 60;
    const paths = [];
    B.forEach(([a, b, m], i) => {
      const x = i * (bw + gap), r = el('g', {}, g); fade(r, i * 220);
      el('rect', { x, y, width: bw, height: 96, class: i === 4 ? 'df-boxk' : 'df-box' }, r);
      T(r, x + 16, y + 36, a, 'df-k'); T(r, x + 16, y + 64, b, 'df-d');
      T(r, x, y + 136, m, i === 4 ? 'df-k' : 'df-s');
      if (i < 4) { const p = arrow(g, `M${x + bw + 6},${y + 48} L${x + bw + gap - 6},${y + 48}`); draw(p, 200 + i * 220, 400); paths.push(p); }
    });
    paths.forEach((_, i) => { const c = el("circle", { r: 4.5, class: "df-pk" }, g);
      const x1 = i * (bw + gap) + bw + 6, x2 = (i + 1) * (bw + gap) - 6;
      c.setAttribute('cx', x1); c.setAttribute('cy', y + 48);
      if (!RM && c.animate) c.animate([{ transform: 'translateX(0)', opacity: 0 }, { opacity: 1, offset: .2 }, { opacity: 1, offset: .8 }, { transform: `translateX(${x2 - x1}px)`, opacity: 0 }], { duration: 1400, delay: 1200 + i * 350, iterations: Infinity });
    });
    const gt = el('g', {}, g); fade(gt, 1400);
    const xL = 4 * (bw + gap) + bw - 24, p = arrow(gt, `M60,330 L${xL},330 L${xL},${y + 102}`, 'df-dash'); draw(p, 1500, 900);
    lock(gt, 20, 316); T(gt, 60, 360, 'ground truth: the true conversion rates enter here and nowhere else', 'df-s');
    const n = el('g', {}, g); fade(n, 1900);
    el('line', { x1: 0, x2: 1600, y1: 404, y2: 404, stroke: 'var(--line)' }, n);
    T(n, 0, 434, 'Every policy sees the same worlds and the same random draws, so profit differences come from the rules, not from luck. Paired bootstrap, Wilcoxon and Holm correction test them.', 'df-s');
  };

  const scenes = [s1, s2, s3, s4, s5, s6, s7];
  const stop = () => { timers.forEach(clearTimeout); timers = []; raf.forEach(cancelAnimationFrame); raf = []; };
  const show = i => {
    stop(); stage.innerHTML = '';
    chips.forEach((c, j) => c.setAttribute('class', 'df-chip' + (j < i ? ' done' : '') + (j === i ? ' on' : '')));
    scenes[i](el('g', {}, stage));
  };
  return { steps: STEPS.length, meta: STEPS, show, stop };
};
