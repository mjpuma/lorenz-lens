// Lorenz lens explorer. Plain JS + SVG, no libraries.
(function () {
  const $ = id => document.getElementById(id);
  const NS = 'http://www.w3.org/2000/svg';
  const st = { ds: null, lens: null, mode: 'share', log: false, showEv: true, xs: 0.1, csv: null };

  // ---------- formatting ----------
  const pct = v => !isFinite(v) ? '–' : v === 0 ? '0%' : v < 0.001 ? '<0.1%' : v < 0.1 ? (100 * v).toFixed(1) + '%' : (100 * v).toFixed(0) + '%';
  function big(v) {
    if (!isFinite(v)) return '–';
    const a = Math.abs(v);
    if (a >= 1e15) return (v / 1e15).toPrecision(3) + ' × 10¹⁵';
    if (a >= 1e12) return (v / 1e12).toPrecision(3) + ' trillion';
    if (a >= 1e9) return (v / 1e9).toPrecision(3) + ' billion';
    if (a >= 1e6) return (v / 1e6).toPrecision(3) + ' million';
    if (a >= 1e3) return Math.round(v).toLocaleString('en-US');
    return +v.toPrecision(3) + '';
  }
  const supers = { '-': '⁻', 0: '⁰', 1: '¹', 2: '²', 3: '³', 4: '⁴', 5: '⁵', 6: '⁶', 7: '⁷', 8: '⁸', 9: '⁹' };
  const pow10 = e => '10' + String(e).split('').map(c => supers[c]).join('');

  // ---------- data loading ----------
  async function loadIndex() {
    const idx = await (await fetch('data/index.json')).json();
    const sel = $('example');
    for (const d of idx) { const o = document.createElement('option'); o.value = d.id; o.textContent = d.title; sel.appendChild(o); }
    const want = new URLSearchParams(location.search).get('example');
    if (want && idx.some(d => d.id === want)) sel.value = want;
    sel.onchange = () => loadExample(sel.value);
    await loadExample(sel.value);
  }
  async function loadExample(id) {
    const d = await (await fetch('data/' + id + '.json')).json();
    $('colpick').hidden = true;
    setData(d);
  }
  function setData(d) {
    st.ds = d;
    st.lens = Lens.build(d.units);
    st.log = !!d.log_default;
    st.mode = d.log_default ? 'abs' : 'share';
    $('logaxes').checked = st.log;
    syncMode();
    $('question').textContent = d.question || '';
    $('source').textContent = d.source || '';
    st.phrase = d.x_phrase || ('{x} of total ' + d.size_label.toLowerCase() + ' is disrupted');
    st.xs = d.default_share || 0.1;
    setSlider();
    render();
  }

  // ---------- CSV upload ----------
  function parseCSV(text) {
    const sep = text.indexOf('\t') > -1 && text.indexOf(',') === -1 ? '\t' : ',';
    const rows = []; let row = [], f = '', q = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
      else if (c === '"') q = true;
      else if (c === sep) { row.push(f); f = ''; }
      else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(f); rows.push(row); row = []; f = ''; }
      else f += c;
    }
    if (f.length || row.length) { row.push(f); rows.push(row); }
    return rows.filter(r => r.some(x => x.trim() !== ''));
  }
  $('file').onchange = async e => {
    const file = e.target.files[0]; if (!file) return;
    const rows = parseCSV(await file.text());
    if (rows.length < 3) { alertMsg('That file needs a header row and at least two data rows.'); return; }
    st.csv = { name: file.name, head: rows[0].map(h => h.trim()), rows: rows.slice(1) };
    const num = st.csv.head.map((_, j) => st.csv.rows.filter(r => isFinite(parseFloat(r[j]))).length > 0.8 * st.csv.rows.length);
    const fill = (id, opts, def, blank) => {
      const s = $(id); s.innerHTML = '';
      if (blank) { const o = document.createElement('option'); o.value = ''; o.textContent = '(none)'; s.appendChild(o); }
      opts.forEach(j => { const o = document.createElement('option'); o.value = j; o.textContent = st.csv.head[j]; s.appendChild(o); });
      s.value = def; s.onchange = useCSV;
    };
    const all = st.csv.head.map((_, j) => j), nums = all.filter(j => num[j]);
    if (nums.length < 2) { alertMsg('I need at least two numeric columns (size and value).'); return; }
    const text = all.filter(j => !num[j]);
    fill('c-name', all, text.length ? text[0] : '', true);
    fill('c-size', nums, nums[0]);
    fill('c-value', nums, nums[1]);
    fill('c-event', all, '', true);
    $('colpick').hidden = false;
    useCSV();
  };
  function useCSV() {
    const c = st.csv, js = +$('c-size').value, jv = +$('c-value').value;
    const jn = $('c-name').value, je = $('c-event').value;
    const units = [], names = [], ev = {};
    let dropped = 0;
    for (const r of c.rows) {
      const s = parseFloat(r[js]), v = parseFloat(r[jv]);
      if (!(s > 0) || !(v >= 0)) { dropped++; continue; }
      units.push([s, v]); names.push(jn === '' ? '' : r[+jn]);
      if (je !== '' && (r[+je] || '').trim()) { const k = r[+je].trim(); ev[k] = ev[k] || [0, 0]; ev[k][0] += s; ev[k][1] += v; }
    }
    setData({
      id: 'upload', title: c.name, unit_label: 'rows', unit_names: names,
      size_label: c.head[js], size_unit: '', value_label: c.head[jv], value_unit: '',
      source: `Your file ${c.name}: ${units.length} rows used` + (dropped ? `, ${dropped} skipped (size must be > 0, value ≥ 0).` : '.'),
      events_label: 'Events from your event column',
      units, events: Object.entries(ev).map(([name, [size, value]]) => ({ name, size, value })),
    });
  }
  function alertMsg(m) { $('question').textContent = m; }

  // ---------- controls ----------
  function syncMode() {
    $('mode-share').classList.toggle('on', st.mode === 'share');
    $('mode-abs').classList.toggle('on', st.mode === 'abs');
    $('mode-share').setAttribute('aria-pressed', st.mode === 'share');
    $('mode-abs').setAttribute('aria-pressed', st.mode === 'abs');
  }
  $('mode-share').onclick = () => { st.mode = 'share'; syncMode(); render(); };
  $('mode-abs').onclick = () => { st.mode = 'abs'; syncMode(); render(); };
  $('logaxes').onchange = e => { st.log = e.target.checked; setSlider(); render(); };
  $('showev').onchange = e => { st.showEv = e.target.checked; render(); };
  // slider: linear 0..1 on linear axes; log 1e-4..1 on log axes
  const sliderToX = p => st.log ? Math.pow(10, -4 + 4 * p / 1000) : p / 1000;
  const xToSlider = x => st.log ? Math.round(1000 * (Math.log10(Math.max(x, 1e-4)) + 4) / 4) : Math.round(1000 * x);
  function setSlider() { $('x').value = xToSlider(st.xs); }
  $('x').oninput = e => { st.xs = sliderToX(+e.target.value); render(); };

  // ---------- chart ----------
  function el(tag, attrs, parent, text) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }

  function render() {
    const d = st.ds, L = st.lens; if (!d) return;
    const abs = st.mode === 'abs', log = st.log;
    const fx = abs ? L.S : 1, fy = abs ? L.V : 1;
    const box = $('chart'); box.innerHTML = '';
    const W = Math.max(320, Math.min(box.clientWidth || 640, 760)), H = Math.round(W * (log ? 0.78 : 0.86));
    const m = { l: 92, r: 22, t: 14, b: 56 };
    const pw = W - m.l - m.r, ph = H - m.t - m.b;
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', class: 'plot' }, box);

    // scales (on shares; multiply for labels)
    const xmin = 1e-4, ymin = log ? Math.max(1e-6, Math.min(1e-4, lowestPositive(L))) : 0;
    const sx = log ? s => m.l + pw * (Math.log10(Math.max(s, xmin)) - Math.log10(xmin)) / -Math.log10(xmin)
                   : s => m.l + pw * s;
    const sy = log ? s => m.t + ph * (1 - (Math.log10(Math.max(s, ymin)) - Math.log10(ymin)) / -Math.log10(ymin))
                   : s => m.t + ph * (1 - s);
    const inv = log ? px => Math.pow(10, Math.log10(xmin) * (1 - (px - m.l) / pw)) : px => (px - m.l) / pw;

    // grid + axes
    const g = el('g', { class: 'axes' }, svg);
    // log ticks at powers of ten of whatever is shown (shares, or absolute totals)
    const ticks = (lo, f) => { const t = []; for (let e = Math.ceil(Math.log10(lo * f) - 1e-9); e <= Math.floor(Math.log10(f) + 1e-9); e++) t.push(Math.pow(10, e) / f); return t; };
    const xt = log ? ticks(xmin, fx) : [0, .2, .4, .6, .8, 1];
    const yt = log ? ticks(ymin, fy) : [0, .2, .4, .6, .8, 1];
    const lab = (s, f) => abs ? absLabel(s * f, log) : (log ? pct(s) : Math.round(s * 100) + '%');
    xt.forEach(s => { el('line', { x1: sx(s), x2: sx(s), y1: m.t, y2: m.t + ph, class: 'grid' }, g); el('text', { x: sx(s), y: m.t + ph + 18, 'text-anchor': 'middle' }, g, lab(s, fx)); });
    yt.forEach(s => { el('line', { x1: m.l, x2: m.l + pw, y1: sy(s), y2: sy(s), class: 'grid' }, g); el('text', { x: m.l - 8, y: sy(s) + 4, 'text-anchor': 'end' }, g, lab(s, fy)); });
    const unitS = abs && d.size_unit ? ` (${d.size_unit})` : abs ? '' : ' (share of total)';
    const unitV = abs && d.value_unit ? ` (${d.value_unit})` : abs ? '' : ' (share of total)';
    el('text', { x: m.l + pw / 2, y: H - 12, 'text-anchor': 'middle', class: 'axlab' }, g, (d.x_axis || d.size_label + ' disrupted') + unitS);
    el('text', { x: 14, y: m.t + ph / 2, 'text-anchor': 'middle', class: 'axlab', transform: `rotate(-90 14 ${m.t + ph / 2})` }, g, (d.y_axis || d.value_label + ' lost') + unitV);

    // curves sampled on a grid (dense where it matters)
    const xs = [];
    if (log) { for (let i = 0; i <= 400; i++) xs.push(Math.pow(10, Math.log10(xmin) * (1 - i / 400))); }
    else {
      const set = new Set(); for (let i = 0; i <= 400; i++) set.add(i / 400);
      if (L.n <= 400) { L.L.x.forEach(v => set.add(v / L.S)); L.D.x.forEach(v => set.add(v / L.S)); }
      xs.push(...[...set].sort((a, b) => a - b));
    }
    const lo = xs.map(x => L.lo(x)), hi = xs.map(x => L.hi(x));
    const pts = (ys) => xs.map((x, i) => `${sx(x).toFixed(1)},${sy(ys[i]).toFixed(1)}`).join(' ');
    const ok = (ys) => ys.map((y, i) => !log || y > 0);
    el('polygon', { points: pts(hi) + ' ' + xs.map((x, i) => `${sx(x).toFixed(1)},${sy(lo[i]).toFixed(1)}`).reverse().join(' '), class: 'lensfill' }, svg);
    if (!log) el('line', { x1: sx(0), y1: sy(0), x2: sx(1), y2: sy(1), class: 'diag' }, svg);
    else el('polyline', { points: xs.map(x => `${sx(x).toFixed(1)},${sy(x).toFixed(1)}`).join(' '), class: 'diag' }, svg);
    el('polyline', { points: pts(hi), class: 'cv hi' }, svg);
    el('polyline', { points: pts(lo), class: 'cv lo' }, svg);
    // direct labels
    // curve labels just inside the lens at mid-x
    const xm = log ? Math.sqrt(xmin) : 0.5;
    el('text', { x: sx(xm), y: sy(L.hi(xm)) + 20, 'text-anchor': 'middle', class: 'dl c-hi' }, svg, 'dual Lorenz curve: upper bound');
    el('text', { x: sx(xm), y: sy(Math.max(L.lo(xm), ymin)) - 10, 'text-anchor': 'middle', class: 'dl c-lo' }, svg, 'Lorenz curve: lower bound');

    // individual units as dots (absolute + log view, named units only)
    if (abs && log && d.unit_names && d.units.length <= 600) {
      const gu = el('g', { class: 'units' }, svg);
      d.units.forEach(([us, uv], i) => {
        if (us / L.S < xmin || uv / L.V < ymin) return;
        const c = el('circle', { cx: sx(us / L.S), cy: sy(uv / L.V), r: 3.2, class: 'unit' }, gu);
        c.addEventListener('mouseenter', ev => showTip(ev, `<b>${d.unit_names[i]}</b><br>${d.size_label}: ${big(us)} ${d.size_unit || ''}<br>${d.value_label}: ${big(uv)} ${d.value_unit || ''}`));
        c.addEventListener('mouseleave', hideTip);
      });
    }

    // events
    const evs = (d.events || []).map(e => ({ ...e, xs: e.size / L.S, ys: e.value / L.V }));
    evs.forEach(e => e.pos = L.position(e.xs, e.ys));
    if (st.showEv) {
      const ge = el('g', { class: 'events' }, svg);
      const labs = [];
      const big4 = [...evs].sort((a, b) => b.xs - a.xs).slice(0, 6).map(e => e.name);
      evs.forEach(e => {
        if (log && (e.xs < xmin || e.ys < ymin)) return;
        const c = el('circle', { cx: sx(e.xs), cy: sy(e.ys), r: 5, class: 'ev' }, ge);
        c.addEventListener('mouseenter', ev => showTip(ev, `<b>${e.name}</b><br>${d.size_label}: ${abs ? big(e.size) + ' ' + (d.size_unit || '') : pct(e.xs)}<br>${d.value_label}: ${abs ? big(e.value) + ' ' + (d.value_unit || '') : pct(e.ys)}<br>Position in lens: ${isFinite(e.pos) ? e.pos.toFixed(2) : '–'}`));
        c.addEventListener('mouseleave', hideTip);
        if (evs.length <= 8 || big4.includes(e.name)) labs.push({ x: sx(e.xs) + 8, y: sy(e.ys) + 4, name: e.name });
      });
      // nudge labels apart vertically (greedy, top to bottom)
      labs.sort((a, b) => a.y - b.y);
      const placed = [];
      for (const lb of labs) {
        const w = 6.6 * lb.name.length;
        let y = lb.y;
        for (let k = 0; k < 40; k++) {
          const hit = placed.find(q => Math.abs(q.y - y) < 14 && lb.x < q.x + q.w && q.x < lb.x + w);
          if (!hit) break; y = hit.y + 14;
        }
        const anchorEnd = lb.x + w > m.l + pw;
        placed.push({ x: anchorEnd ? lb.x - 16 - w : lb.x, y, w });
        el('text', { x: anchorEnd ? lb.x - 16 : lb.x, y, 'text-anchor': anchorEnd ? 'end' : 'start', class: 'evlab' }, ge, lb.name);
      }
    }

    // slider marker
    const x0 = st.xs, l0 = L.lo(x0), h0 = L.hi(x0);
    const gm = el('g', { class: 'marker' }, svg);
    el('line', { x1: sx(x0), x2: sx(x0), y1: m.t, y2: m.t + ph, class: 'mk' }, gm);
    if (!log || l0 > 0) el('circle', { cx: sx(x0), cy: sy(l0), r: 5, class: 'mk-lo' }, gm);
    el('circle', { cx: sx(x0), cy: sy(h0), r: 5, class: 'mk-hi' }, gm);

    // hover crosshair
    const hov = el('g', { class: 'hover', visibility: 'hidden' }, svg);
    const hl = el('line', { y1: m.t, y2: m.t + ph, class: 'hl' }, hov);
    const hit = el('rect', { x: m.l, y: m.t, width: pw, height: ph, fill: 'transparent' }, svg);
    hit.addEventListener('mousemove', ev => {
      const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
      const x = Math.min(1, Math.max(log ? xmin : 0, inv(px)));
      hl.setAttribute('x1', sx(x)); hl.setAttribute('x2', sx(x)); hov.setAttribute('visibility', 'visible');
      const f = v => abs ? big(v * fy) + ' ' + (d.value_unit || '') : pct(v);
      const md = d.id === 'food' ? `<br>Magnitude M<sub>D</sub> = log₁₀ area = ${Math.log10(x * L.S).toFixed(2)}` : '';
      showTip(ev, `${d.size_label}: ${abs ? big(x * fx) + ' ' + (d.size_unit || '') : pct(x)}${md}<br><span class="c-hi">Most loss: ${f(L.hi(x))}</span><br><span class="c-lo">Least loss: ${f(L.lo(x))}</span>`);
    });
    hit.addEventListener('mouseleave', () => { hov.setAttribute('visibility', 'hidden'); hideTip(); });
    hit.addEventListener('click', ev => {
      const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
      st.xs = Math.min(1, Math.max(log ? xmin : 0, inv(px))); setSlider(); render();
    });
    if (svg.querySelector('.units')) svg.appendChild(svg.querySelector('.units'));
    svg.appendChild(svg.querySelector('.events') || el('g', {}));  // dots above hit area

    // legend
    $('legend').innerHTML = `<span class="sw lo"></span>Lorenz curve (least valuable units hit first) <span class="sw hi"></span>Dual Lorenz curve (most valuable first) <span class="sw lens"></span>Lens: every possible disruption` + (st.showEv && evs.length ? ` <span class="sw ev"></span>${d.events_label || 'Events'}` : '') + `. Click the chart to set the disrupted share.`;

    // side panel
    const S = d.size_label.toLowerCase(), V0 = d.y_axis || d.value_label + ' lost', V = /^[A-Z][a-z]/.test(V0) ? V0[0].toLowerCase() + V0.slice(1) : V0;
    $('xlab').textContent = st.phrase.replace('{x}', 'a share');
    $('xval').textContent = `${pct(x0)} of ${S} (${big(x0 * L.S)} ${d.size_unit || ''})`;
    $('k-lo').textContent = d.lo_label || 'Least loss'; $('k-hi').textContent = d.hi_label || 'Most loss';
    $('t-lo').textContent = pct(l0); $('t-hi').textContent = pct(h0);
    $('t-lo-s').textContent = big(l0 * L.V) + ' ' + (d.value_unit || '');
    $('t-hi-s').textContent = big(h0 * L.V) + ' ' + (d.value_unit || '');
    $('t-g').textContent = L.gini.toFixed(2);
    $('t-n').textContent = `${L.n.toLocaleString('en-US')} ${d.unit_label || 'units'}`;
    const ratio = l0 > 0.001 && h0 / l0 < 1000 ? `, a factor of ${(h0 / l0).toFixed(h0 / l0 < 10 ? 1 : 0)} apart` : '';
    $('sentence').innerHTML = `If ${st.phrase.replace('{x}', pct(x0))}, the share of ${V} is at least <b class="c-lo">${pct(l0)}</b> and at most <b class="c-hi">${pct(h0)}</b>${ratio}. Where in that range depends only on which units are hit.`;

    // events table
    $('evhead').textContent = d.events_label || 'Events';
    $('evnote').textContent = evs.length ? 'Each row is one real event or group. Its share of size fixes where it sits on the x-axis; its share of value shows how far toward the worst case it fell.' : 'No events for this dataset. Add an event column to your CSV to plot some.';
    const tb = $('evtable');
    tb.innerHTML = evs.length ? `<thead><tr><th>Name</th><th>${d.size_label}</th><th>${d.value_label}</th><th>Least possible</th><th>Most possible</th><th>Position in lens</th></tr></thead><tbody>` +
      [...evs].sort((a, b) => b.xs - a.xs).map(e => `<tr><td>${e.name}</td><td>${pct(e.xs)}</td><td>${pct(e.ys)}</td><td>${pct(L.lo(e.xs))}</td><td>${pct(L.hi(e.xs))}</td><td>${posBar(e.pos)}</td></tr>`).join('') + '</tbody>' : '';
  }

  function posBar(p) {
    if (!isFinite(p)) return '–';
    const q = Math.min(1, Math.max(0, p));
    return `<span class="pb"><span style="left:${(100 * q).toFixed(1)}%"></span></span> ${p.toFixed(2)}`;
  }
  function lowestPositive(L) {
    for (let i = 1; i < L.L.y.length; i++) if (L.L.y[i] > 0) return L.L.y[i] / L.V;
    return 1e-4;
  }
  function absLabel(v, log) {
    if (log) { const e = Math.round(Math.log10(v)); return Math.abs(Math.log10(v) - e) < 1e-6 ? pow10(e) : big(v); }
    return big(v);
  }
  function showTip(ev, html) {
    const t = $('tip'), r = $('chart').getBoundingClientRect();
    t.innerHTML = html; t.hidden = false;
    let x = ev.clientX - r.left + 14, y = ev.clientY - r.top + 14;
    if (x + 240 > r.width) x -= 260;
    t.style.left = x + 'px'; t.style.top = y + 'px';
  }
  function hideTip() { $('tip').hidden = true; }

  $('dl').onclick = () => {
    const L = st.lens, rows = ['share_of_size,size,least_value_share,most_value_share,least_value,most_value'];
    for (let i = 0; i <= 200; i++) { const x = i / 200; rows.push([x, x * L.S, L.lo(x), L.hi(x), L.lo(x) * L.V, L.hi(x) * L.V].join(',')); }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([rows.join('\n')], { type: 'text/csv' }));
    a.download = (st.ds.id || 'lens') + '_curves.csv'; a.click();
  };
  window.addEventListener('resize', () => { clearTimeout(window._rz); window._rz = setTimeout(render, 150); });
  loadIndex();
})();
