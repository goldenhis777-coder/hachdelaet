/* Стиль A «Рисовалка»: общие кирпичики (мел/маркер на графитовой доске).
   Подключать после motion.js. Сцена места: styles/a_<name>.html — const WORDS (тайминг слов голоса), SCENE.dur. */
(function () {
  const CK = {};
  CK.CH = '#EFE8DC'; CK.DIM = '#8b867e'; CK.OR = '#FF8A1F'; CK.RED = '#FF4A3D'; CK.GRN = '#5BD68A'; CK.BG = '#131417';
  const { CH, DIM, OR, RED, BG } = CK;
  const items = CK.items = [];
  /** настройки сцены: minWrite — минимальный кегль рукописных подписей, dimWrite — цвет вместо DIM для подписей */
  CK.cfg = { minWrite: 0, dimWrite: null };
  let uid = 0; const nid = p => p + (++uid);

  CK.setup = () => {
    const svg = document.getElementById('svg');
    svg.insertAdjacentHTML('afterbegin', `<defs>
      <filter id="chalk" filterUnits="userSpaceOnUse" x="-20000" y="-20000" width="60000" height="60000">
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="1" seed="4" result="n"/>
        <feDisplacementMap in="SourceGraphic" in2="n" scale="2.2" xChannelSelector="R" yChannelSelector="G"/></filter>
      <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter>
      <filter id="glowS" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8"/></filter>
      <radialGradient id="spot" cx="0.5" cy="0.5" r="0.5">
        <stop offset="0" stop-color="#07080a" stop-opacity="0"/><stop offset=".1" stop-color="#07080a" stop-opacity="0"/>
        <stop offset=".34" stop-color="#07080a" stop-opacity=".72"/><stop offset="1" stop-color="#07080a" stop-opacity=".86"/></radialGradient>
    </defs>`);
    return { world: document.getElementById('world'), hud: document.getElementById('hud') };
  };

  // ---------- время слов ----------
  const norm = s => s.toLowerCase().replace(/́/g, '').replace(/ё/g, 'е').replace(/[.,:;!?«»"—–-]/g, '');
  /** время начала слова (первое вхождение по началу слова; n — номер вхождения) */
  CK.wt = (word, n = 0) => {
    const w = norm(word); let k = 0;
    for (const x of WORDS) if (norm(x.w) === w) { if (k++ === n) return x.t; }   // сначала — точное совпадение
    k = 0;
    for (const x of WORDS) if (norm(x.w).startsWith(w)) { if (k++ === n) return x.t; }
    throw new Error('нет слова в WORDS: ' + word);
  };
  /** конец слова ≈ начало следующего */
  CK.we = (word, n = 0) => { const t = CK.wt(word, n); const i = WORDS.findIndex(x => x.t === t); return i + 1 < WORDS.length ? WORDS[i + 1].t : (window.SCENE && SCENE.dur) || t + .5; };

  // ---------- примитивы с анимацией ----------
  CK.stroke = (parent, gen, { t, dur = .6, color = CH, w = 5, op = 1, ease = 'inOutCubic', dbl = true, seed = 1, filt = true, cap = 'round', fill = 'none' }) => {
    const g = M.el('g', filt ? { filter: 'url(#chalk)' } : {}, parent);
    if (fill !== 'none') { const f = M.el('path', { d: gen(seed), fill, stroke: 'none' }, g); items.push({ k: 'fade', el: f, t: t + dur * .6, dur: .3 }); }
    const a = M.el('path', { d: gen(seed), fill: 'none', stroke: color, 'stroke-width': w, 'stroke-linecap': cap, 'stroke-linejoin': 'round', opacity: op }, g);
    items.push({ k: 'draw', el: a, t, dur, ease });
    if (dbl) {
      const b = M.el('path', { d: gen(seed + 101), fill: 'none', stroke: color, 'stroke-width': w * .45, 'stroke-linecap': 'round', opacity: op * .45 }, g);
      items.push({ k: 'draw', el: b, t: t + dur * .15, dur, ease });
    }
    g.paths = [a]; return g;
  };
  CK.hatch = (parent, x, y, w, h, { t, dur = .8, color = OR, gap = 15, sw = 4, seed = 5, op = .9, rx = 6, clip = null }) => {
    const id = nid('hc');
    const cp = M.el('clipPath', { id }, parent);
    if (clip) M.el('path', { d: clip }, cp); else M.el('rect', { x, y, width: w, height: h, rx }, cp);
    const g = M.el('g', { 'clip-path': `url(#${id})` }, parent);
    const r = M.rng(seed), n = Math.ceil((w + h) / gap);
    for (let i = 0; i < n; i++) {
      const x0 = x + i * gap - h, p = M.el('path', { d: M.rough.line(x0, y + h + 6, x0 + h + 6, y - 6, { seed: seed + i, j: .6 }),
        stroke: color, 'stroke-width': sw, 'stroke-linecap': 'round', fill: 'none', opacity: op * (.75 + r() * .25) }, g);
      items.push({ k: 'draw', el: p, t: t + dur * i / n, dur: .18, ease: 'outCubic' });
    }
    return g;
  };
  /** рукописная подпись (Caveat): проявляется слева направо */
  CK.write = (parent, str, { x, y, size = 64, color = CH, anchor = 'start', t, dur = null, rot = 0, weight = 700 }) => {
    size = Math.max(size, CK.cfg.minWrite || 0);
    if (color === DIM && CK.cfg.dimWrite) color = CK.cfg.dimWrite;
    const g = M.el('g', { transform: `rotate(${rot} ${x} ${y})` }, parent);
    const e = M.txt(g, str, { x, y, fill: color, 'text-anchor': anchor, style: `font-family:Hand;font-weight:${weight};font-size:${size}px` });
    const bb = e.getBBox(), id = nid('w');
    const cp = M.el('clipPath', { id }, g);
    const r = M.el('rect', { x: bb.x - 10, y: bb.y - 20, width: 0, height: bb.height + 40 }, cp);
    e.setAttribute('clip-path', `url(#${id})`);
    dur = dur || Math.max(.35, Math.min(1.1, str.length * .032));
    items.push({ k: 'write', el: r, w: bb.width + 20, t, dur, ease: 'inOutSine' });
    g.bb = bb; g.txt = e; return g;
  };
  /** заголовок капсом (Montserrat 900): буквы поднимаются из-под маски */
  CK.heading = (parent, str, { x, y, size = 112, color = CH, anchor = 'middle', t, stag = .035, weight = 900 }) => {
    const L = M.letters(parent, str, { x, y, size, weight, fill: color, anchor, ls: 2 });
    const id = nid('h');
    const cp = M.el('clipPath', { id }, parent); M.el('rect', { x: L.x0 - 40, y: y - size * 1.05, width: L.width + 80, height: size * 1.32 }, cp);
    L.g.setAttribute('clip-path', `url(#${id})`);
    L.chars.forEach((c, i) => items.push({ k: 'rise', el: c.el, y, t: t + i * stag, dur: .7, d: size * 1.4 }));
    return L;
  };
  /** жизнь элемента: появление и (необязательно) уход */
  CK.life = (el, tIn, tOut = 1e9, dIn = .35, dOut = .4) => items.push({ k: 'life', el, t: tIn, dIn, tOut, dOut });
  /** «поп»: масштаб из точки с перелётом */
  CK.pop = (el, t, cx, cy, dur = .5, from = .2) => items.push({ k: 'pop', el, t, dur, cx, cy, from });
  /** счётчик: текстовый элемент, значения от a до b */
  CK.count = (el, a, b, t, dur, fmt = v => Math.round(v).toLocaleString('ru-RU').replace(/,/g, ' ')) => items.push({ k: 'count', el, a, b, t, dur, fmt });

  CK.render = (t) => {
    for (const it of items) {
      if (it.k === 'draw') M.draw(it.el, M.p(t, it.t, it.dur, it.ease || 'outCubic'));
      else if (it.k === 'fade') M.op(it.el, M.p(t, it.t, it.dur, it.ease || 'outCubic'));
      else if (it.k === 'write') it.el.setAttribute('width', M.f1(it.w * M.p(t, it.t, it.dur, it.ease)));
      else if (it.k === 'rise') { const v = M.p(t, it.t, it.dur, 'outExpo'); it.el.setAttribute('y', M.f1(it.y + it.d * (1 - v))); }
      else if (it.k === 'life') { const o = Math.min(M.p(t, it.t, it.dIn), 1 - M.p(t, it.tOut, it.dOut, 'inOutCubic')); M.op(it.el, o); it.el.style.visibility = o <= 0 ? 'hidden' : 'visible'; }
      else if (it.k === 'pop') { const u = M.p(t, it.t, it.dur, 'outBack'); const s = it.from + (1 - it.from) * u;
        it.el.setAttribute('transform', `translate(${it.cx},${it.cy}) scale(${s.toFixed(4)}) translate(${-it.cx},${-it.cy})`); M.op(it.el, t < it.t ? 0 : 1); }
      else if (it.k === 'count') { const u = M.p(t, it.t, it.dur, 'outCubic'); it.el.textContent = it.fmt(M.lerp(it.a, it.b, u)); }
    }
  };

  // ---------- рисованные значки (всё — мелом, со своим временем) ----------
  const S_ = CK.stroke, R = M.rough;
  CK.arcPts = (cx, cy, r, a0, a1, n, ky = 1) => { const p = []; for (let i = 0; i <= n; i++) { const a = M.lerp(a0, a1, i / n); p.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r * ky]); } return p; };
  /** монета с ₿ */
  CK.coin = (parent, cx, cy, r, { t, color = CH, w = 4.5, seed = 1, dur = .35, fill = BG, sym = '₿' } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('circle', { cx, cy, r: r - 2, fill }, g), t, 1e9, .15);
    S_(g, s => R.ellipse(cx, cy, r, r, { seed: s }), { t, dur, w, color, dbl: false });
    const tx = M.txt(g, sym, { x: cx, y: cy + r * .36, 'text-anchor': 'middle', fill: color, style: `font-family:Mont;font-weight:900;font-size:${r * 1.05}px` });
    CK.life(tx, t + dur * .7); g.txt = tx; return g;
  };
  /** ключ: кольцо + стержень + бородка (вправо); x,y — центр кольца */
  CK.key = (parent, x, y, s, { t, color = CH, w = 5, seed = 3, dur = .7, fill = null } = {}) => {
    const g = M.el('g', {}, parent), r = 34 * s, L = 150 * s;
    if (fill) M.el('circle', { cx: x, cy: y, r, fill, opacity: .9 }, g);
    S_(g, q => R.ellipse(x, y, r, r, { seed: q }), { t, dur: dur * .45, w, color });
    S_(g, q => R.poly([[x + r, y - 7 * s], [x + r + L, y - 7 * s], [x + r + L, y + 7 * s], [x + r + L - 18 * s, y + 7 * s], [x + r + L - 18 * s, y + 30 * s], [x + r + L - 40 * s, y + 30 * s], [x + r + L - 40 * s, y + 7 * s], [x + r + L - 62 * s, y + 7 * s], [x + r + L - 62 * s, y + 22 * s], [x + r + L - 78 * s, y + 22 * s], [x + r + L - 78 * s, y + 7 * s], [x + r, y + 7 * s]], { seed: q, j: .7 }), { t: t + dur * .35, dur: dur * .65, w, color });
    S_(g, q => R.ellipse(x, y, r * .38, r * .38, { seed: q + 5 }), { t: t + dur * .3, dur: .25, w: w * .8, color, dbl: false });
    return g;
  };
  /** конверт-адрес; возвращает {g, flap} — клапан можно открывать (rotate вокруг верхней кромки) */
  CK.envelope = (parent, x, y, w, h, { t, color = CH, sw = 6, seed = 7, dur = .8 } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x, y, width: w, height: h, fill: '#17181b', rx: 6 }, g), t + .15, 1e9, .3);
    S_(g, s => R.rect(x, y, w, h, { seed: s }), { t, dur: dur * .6, w: sw, color });
    S_(g, s => R.poly([[x, y + h], [x + w * .5, y + h * .48], [x + w, y + h]], { seed: s }), { t: t + dur * .5, dur: dur * .35, w: sw * .7, color, dbl: false });
    const flap = M.el('g', {}, g);
    CK.life(M.el('path', { d: `M${x},${y} L${x + w / 2},${y + h * .55} L${x + w},${y} Z`, fill: '#17181b' }, flap), t + .3, 1e9, .3);
    S_(flap, s => R.poly([[x, y], [x + w * .5, y + h * .55], [x + w, y]], { seed: s }), { t: t + dur * .55, dur: dur * .4, w: sw, color, dbl: false });
    return { g, flap, x, y, w, h };
  };
  /** стрелка мелом (можно изогнутую: bend — прогиб в пикселях) */
  CK.arrow = (parent, x1, y1, x2, y2, { t, color = CH, w = 6, bend = 0, dur = .45, head = 26, seed = 9, dash = false } = {}) => {
    const g = M.el('g', {}, parent);
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, L = Math.hypot(x2 - x1, y2 - y1), nx = -(y2 - y1) / L, ny = (x2 - x1) / L;
    const cx = mx + nx * bend, cy = my + ny * bend;
    const p = M.el('path', { d: `M${x1},${y1} Q${M.f1(cx)},${M.f1(cy)} ${x2},${y2}`, fill: 'none', stroke: color, 'stroke-width': w, 'stroke-linecap': 'round', filter: 'url(#chalk)' }, g);
    if (dash) { p.setAttribute('stroke-dasharray', '3 16'); items.push({ k: 'fade', el: p, t, dur }); }
    else items.push({ k: 'draw', el: p, t, dur, ease: 'inOutCubic' });
    const a = Math.atan2(y2 - cy, x2 - cx);
    const hp = M.el('path', { d: `M${M.f1(x2 - head * Math.cos(a - .45))},${M.f1(y2 - head * Math.sin(a - .45))} L${x2},${y2} L${M.f1(x2 - head * Math.cos(a + .45))},${M.f1(y2 - head * Math.sin(a + .45))}`,
      fill: 'none', stroke: color, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
    items.push({ k: 'draw', el: hp, t: t + dur * .9, dur: .15 });
    g.curve = p; return g;
  };
  /** красный крест */
  CK.cross = (parent, cx, cy, r, { t, color = RED, w = 12 } = {}) => {
    const g = M.el('g', {}, parent);
    S_(g, s => R.line(cx - r, cy - r, cx + r, cy + r, { seed: s }), { t, dur: .18, w, color, dbl: false, filt: false });
    S_(g, s => R.line(cx + r, cy - r, cx - r, cy + r, { seed: s + 3 }), { t: t + .16, dur: .18, w, color, dbl: false, filt: false });
    return g;
  };
  /** документ с «строками» */
  CK.doc = (parent, x, y, w, h, { t, color = CH, title = null, lines = 6, seed = 11 } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x: x + 2, y: y + 2, width: w - 4, height: h - 4, fill: '#191b1f' }, g), t + .2, 1e9, .3);
    const f = Math.min(w, h) * .18;
    S_(g, s => R.poly([[x, y], [x + w - f, y], [x + w, y + f], [x + w, y + h], [x, y + h]], { closed: true, seed: s }), { t, dur: .5, w: 6, color });
    S_(g, s => R.poly([[x + w - f, y], [x + w - f, y + f], [x + w, y + f]], { seed: s }), { t: t + .35, dur: .15, w: 4, color, dbl: false });
    const r = M.rng(seed), y0 = title ? y + h * .32 : y + h * .2;
    for (let i = 0; i < lines; i++) {
      const yy = y0 + i * (h * .7 / lines), ww = (w - 60) * (.6 + r() * .4) * (i === lines - 1 ? .55 : 1);
      S_(g, s => R.line(x + 30, yy, x + 30 + ww, yy, { seed: s + i, j: .5 }), { t: t + .3 + i * .05, dur: .2, w: 4.5, color: DIM, dbl: false });
    }
    return g;
  };
  /** здание с колоннами */
  CK.columns = (parent, cx, base, w, h, { t, color = CH, n = 5 } = {}) => {
    const g = M.el('g', {}, parent), x0 = cx - w / 2;
    S_(g, s => R.poly([[x0 - 20, base - h + 70], [cx, base - h], [x0 + w + 20, base - h + 70], [x0 - 20, base - h + 70]], { seed: s }), { t, dur: .45, w: 6, color });
    S_(g, s => R.line(x0 - 10, base - h + 92, x0 + w + 10, base - h + 92, { seed: s }), { t: t + .3, dur: .25, w: 5, color, dbl: false });
    for (let i = 0; i < n; i++) { const xx = x0 + 18 + i * (w - 36) / (n - 1);
      S_(g, s => R.line(xx, base - h + 104, xx, base - 26, { seed: s + i }), { t: t + .4 + i * .05, dur: .25, w: 7, color, dbl: false }); }
    S_(g, s => R.line(x0 - 10, base - 14, x0 + w + 10, base - 14, { seed: s }), { t: t + .7, dur: .2, w: 5, color, dbl: false });
    S_(g, s => R.line(x0 - 26, base, x0 + w + 26, base, { seed: s }), { t: t + .75, dur: .2, w: 6, color, dbl: false });
    return g;
  };
  /** глаз */
  CK.eye = (parent, cx, cy, s, { t, color = CH } = {}) => {
    const g = M.el('g', {}, parent);
    S_(g, q => `M${cx - 40 * s},${cy} Q${cx},${cy - 34 * s} ${cx + 40 * s},${cy} Q${cx},${cy + 34 * s} ${cx - 40 * s},${cy}`, { t, dur: .3, w: 4.5, color, dbl: false });
    const p = M.el('circle', { cx, cy, r: 11 * s, fill: color }, g); CK.life(p, t + .2, 1e9, .15);
    return g;
  };
  /** замочек (значок) */
  CK.lockGlyph = (parent, cx, cy, s, { body = CH, shackle = CH, sw = 2, fill = 'none' } = {}) => {
    const g = M.el('g', { transform: `translate(${cx},${cy}) scale(${s})` }, parent);
    M.el('path', { d: 'M-5,-2 V-7 A5,5 0 0 1 5,-7 V-2', fill: 'none', stroke: shackle, 'stroke-width': sw, 'stroke-linecap': 'round' }, g);
    M.el('rect', { x: -8, y: -2, width: 16, height: 12, rx: 2, fill, stroke: body, 'stroke-width': sw }, g);
    return g;
  };
  /** подчёркивание маркером */
  CK.under = (parent, x1, y1, x2, y2, { t, color = OR, w = 12, dur = .35 } = {}) =>
    S_(parent, s => R.line(x1, y1, x2, y2, { seed: s, j: 1.2 }), { t, dur, color, w, dbl: false, filt: false });

  /** человечек мелом; позу задаёт CK.pose каждый кадр */
  CK.figure = (parent, { color = CH, s = 1, w = 6 } = {}) => {
    const g = M.el('g', { filter: 'url(#chalk)' }, parent), st = { fill: 'none', stroke: color, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' };
    const f = { g, s, head: M.el('circle', { r: 22 * s, ...st }, g), body: M.el('path', st, g), arms: M.el('path', st, g), legs: M.el('path', st, g) };
    return f;
  };
  /** x,y — точка опоры (ступни); ph — фаза шага (рад); amp — размах; lean — наклон корпуса вперёд (рад) */
  CK.pose = (f, x, y, ph = 0, { amp = .5, lean = 0, armUp = 0 } = {}) => {
    const s = f.s, hip = [x, y - 62 * s], sh = [x + Math.sin(lean) * 70 * s, y - 62 * s - Math.cos(lean) * 70 * s];
    const hd = [sh[0] + Math.sin(lean) * 30 * s, sh[1] - Math.cos(lean) * 30 * s];
    const P = (o, a, L) => [o[0] + Math.sin(a) * L, o[1] + Math.cos(a) * L];
    const th = Math.sin(ph) * amp, k1 = P(hip, th, 34 * s), k2 = P(hip, -th, 34 * s);
    const f1 = P(k1, th - Math.max(0, -Math.cos(ph)) * amp * .9, 32 * s), f2 = P(k2, -th - Math.max(0, Math.cos(ph)) * amp * .9, 32 * s);
    const a1 = P(sh, -th * 1.1 + lean - armUp, 30 * s), a2 = P(sh, th * 1.1 + lean - armUp, 30 * s);
    const h1 = P(a1, -th * .6 + lean - .6 - armUp, 28 * s), h2 = P(a2, th * .6 + lean - .6 - armUp, 28 * s);
    const F = q => M.f1(q[0]) + ',' + M.f1(q[1]);
    M.set(f.head, { cx: M.f1(hd[0]), cy: M.f1(hd[1]) });
    f.body.setAttribute('d', `M${F(hip)} L${F(sh)}`);
    f.legs.setAttribute('d', `M${F(f1)} L${F(k1)} L${F(hip)} L${F(k2)} L${F(f2)}`);
    f.arms.setAttribute('d', `M${F(h1)} L${F(a1)} L${F(sh)} L${F(a2)} L${F(h2)}`);
    return { hip, sh, hd };
  };

  CK.WORLD_SHIFT = 0;
  window.CK = CK;
})();
