/* «Рынки» №4 (новые законы с 1 января 2027): общие рисунки стиля A для мест n4_*.
   Подключать после chalk.js и n3.js. В render сцены: CK.render(t); N3.render(t); N4.render(t).
   Статус-плашка — горизонтальная плашка-ярлык (тёмная, тонкий меловой контур, значок слева), НЕ печать: без наклона, без двойной рамки. */
(function () {
  const N4 = {};
  const { CH, DIM, OR, RED, GRN, BG } = CK;
  const R = M.rough, S_ = CK.stroke, GR = N3.GR;
  const fx = N4.fx = [];
  N4.render = t => { for (const f of fx) f(t); };
  let uid = 0; const nid = p => p + '_n4_' + (++uid);

  /** ширина строки (без вывода на экран) */
  N4.measure = (str, size, { family = 'Mont', weight = 900, ls = 2 } = {}) => {
    const svg = document.getElementById('svg');
    const e = M.txt(svg, str, { x: -9999, y: -9999, style: `font-family:${family};font-weight:${weight};font-size:${size}px;letter-spacing:${ls}px` });
    const w = e.getComputedTextLength(); svg.removeChild(e); return w;
  };
  /** заголовок, ужатый по ширине maxW (кегль не больше size и не меньше minSize) */
  N4.fit = (parent, str, { x, y, size = 110, maxW = 1000, minSize = 56, anchor = 'start', color = CH, t, stag = .03, weight = 900 }) => {
    const w = N4.measure(str, size, { weight });
    const s = Math.max(minSize, Math.min(size, Math.floor(size * maxW / Math.max(w, 1))));
    const L = CK.heading(parent, str, { x, y, size: s, anchor, color, t, stag, weight });
    L.size = s; return L;
  };


  /** «1 234 567» — пробелы между разрядами */
  N4.fmt = v => String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
  /** число Montserrat со счётчиком a → b (pre/post — текст до/после) */
  N4.countText = (parent, { x, y, size = 100, color = CH, anchor = 'start', a = 0, b, t, dur = .7, pre = '', post = '', weight = 900 }) => {
    const e = N3.mont(parent, '', { x, y, size, color, anchor, weight });
    CK.count(e, a, b, t, dur, v => pre + N4.fmt(v) + post);
    CK.life(e, t, 1e9, .15);
    return e;
  };
  /** строка из кусков-заголовков, каждый появляется в своё время: pieces [{s, t, color, size}] */
  N4.row = (parent, pieces, { x, y, anchor = 'start', gap = 26, size = 80, weight = 900 }) => {
    const ws = pieces.map(p => N4.measure(p.s, p.size || size, { weight }));
    const total = ws.reduce((a, b) => a + b, 0) + gap * (pieces.length - 1);
    let xx = anchor === 'middle' ? x - total / 2 : anchor === 'end' ? x - total : x;
    const out = pieces.map((p, i) => { const L = CK.heading(parent, p.s, { x: xx, y, size: p.size || size, anchor: 'start', color: p.color || CH, t: p.t, stag: p.stag || .025, weight }); L.x = xx; L.w = ws[i]; xx += ws[i] + gap; return L; });
    out.total = total; return out;
  };

  // ---------- значки ----------
  N4.check = (parent, x, y, s, { t, color = GRN, w = 9, dur = .3 } = {}) =>
    S_(parent, q => R.poly([[x - 22 * s, y], [x - 6 * s, y + 18 * s], [x + 26 * s, y - 22 * s]], { seed: q, j: .5 }), { t, dur, w, color, dbl: false, filt: false });
  N4.box = (parent, x, y, sz, { t, color = CH, w = 5, seed = 3 } = {}) =>
    S_(parent, q => R.rect(x, y, sz, sz, { seed: q + seed }), { t, dur: .3, w, color, dbl: false });
  N4.strike = (parent, x1, y1, x2, y2, { t, color = RED, w = 10, dur = .3 } = {}) =>
    S_(parent, q => R.line(x1, y1, x2, y2, { seed: q, j: 1 }), { t, dur, w, color, dbl: false, filt: false });

  /** иконка статуса в круге r вокруг (cx,cy) */
  N4.icon = (parent, kind, cx, cy, r, t) => {
    const g = M.el('g', {}, parent);
    const col = { law: GRN, gov: GRN, plan: OR, prognoz: OR, rumor: RED, half: OR }[kind] || CH;
    S_(g, q => R.ellipse(cx, cy, r, r, { seed: q + 2 }), { t, dur: .3, w: 4.5, color: col, dbl: false });
    if (kind === 'law' || kind === 'gov') N4.check(g, cx + 1, cy + 2, r / 34, { t: t + .2, color: col, w: 7 });
    else if (kind === 'plan') {
      S_(g, q => R.poly([[cx, cy - r * .6], [cx, cy], [cx + r * .45, cy + r * .2]], { seed: q }), { t: t + .2, dur: .25, w: 6, color: col, dbl: false, filt: false });
    } else if (kind === 'prognoz') {
      S_(g, q => R.poly([[cx - r * .6, cy + r * .35], [cx - r * .15, cy - r * .05], [cx + r * .1, cy + r * .2], [cx + r * .6, cy - r * .4]], { seed: q, j: .4 }), { t: t + .2, dur: .3, w: 6, color: col, dbl: false, filt: false });
      S_(g, q => R.poly([[cx + r * .25, cy - r * .45], [cx + r * .62, cy - r * .42], [cx + r * .6, cy - r * .05]], { seed: q, j: .3 }), { t: t + .45, dur: .15, w: 6, color: col, dbl: false, filt: false });
    } else if (kind === 'rumor') {
      const k = r * .45;
      S_(g, q => R.line(cx - k, cy - k, cx + k, cy + k, { seed: q }), { t: t + .2, dur: .15, w: 7, color: col, dbl: false, filt: false });
      S_(g, q => R.line(cx + k, cy - k, cx - k, cy + k, { seed: q + 3 }), { t: t + .32, dur: .15, w: 7, color: col, dbl: false, filt: false });
    } else if (kind === 'half') {
      const d = `M${cx},${cy - r + 4} A${r - 4},${r - 4} 0 0 1 ${cx},${cy + r - 4} Z`;
      CK.hatch(g, cx, cy - r, r, r * 2, { t: t + .2, dur: .3, color: col, gap: 9, sw: 3.5, clip: d, op: .95 });
      S_(g, q => R.line(cx, cy - r + 2, cx, cy + r - 2, { seed: q }), { t: t + .2, dur: .15, w: 4, color: col, dbl: false });
    }
    return g;
  };

  /** статус-плашка. segs — строка (перенос строки — «\n») или [[текст, цвет], …] в одну строку. x,y — левый верх (anchor 'end' — правый верх). */
  N4.plate = (parent, kind, segs, { x, y, t, size = 56, anchor = 'start', dOut = null, maxW = 1e9 } = {}) => {
    let lines = typeof segs === 'string' ? segs.split('\n').map(l => [[l, CH]]) : [segs];
    const strs = lines.map(l => l.map(s => s[0]).join(''));
    const meas = sz => Math.max(...strs.map(s => N4.measure(s, sz, { weight: 800, ls: 2 })));
    const ext = sz => sz * (lines.length > 1 ? 2.2 : 1.75) * 1.0 + sz * .9;
    let tw = meas(size);
    while (size > 40 && ext(size) + tw > maxW) { size -= 2; tw = meas(size); }
    const lh = size * 1.22, h = Math.round(lines.length > 1 ? lh * lines.length + size * .75 : size * 1.75), ic = Math.min(h, size * 1.75) * .5;
    const iw = Math.min(h, size * 2.2) * 1.08, w = Math.round(iw + tw + size * .8);
    const x0 = anchor === 'end' ? x - w : anchor === 'middle' ? x - w / 2 : x;
    const g = M.el('g', {}, parent), inner = M.el('g', {}, g);
    M.el('rect', { x: x0, y, width: w, height: h, rx: Math.min(h, 100) * .22, fill: '#1c1d21', opacity: .96 }, inner);
    S_(inner, q => R.rect(x0, y, w, h, { seed: q + 7, j: .6 }), { t: t + .05, dur: .45, w: 3.5, color: '#6f6a63', dbl: false });
    N4.icon(inner, kind, x0 + iw * .5, y + h / 2, ic * .66, t + .1);
    const tx0 = x0 + iw * .98, ty0 = y + h / 2 - (lines.length - 1) * lh / 2 + size * .36;
    const id = nid('pl'), cp = M.el('clipPath', { id }, inner);
    const r = M.el('rect', { x: tx0 - 6, y: y - 10, width: 0, height: h + 20 }, cp);
    lines.forEach((l, k) => {
      const tx = M.el('text', { x: tx0, y: ty0 + k * lh, style: `font-family:Mont;font-weight:800;font-size:${size}px;letter-spacing:2px`, 'clip-path': `url(#${id})` }, inner);
      l.forEach(([s, c]) => { const sp = M.el('tspan', { fill: c }, tx); sp.textContent = s; });
    });
    CK.items.push({ k: 'write', el: r, w: tw + 30, t: t + .2, dur: Math.min(.7, .2 + Math.max(...strs.map(s => s.length)) * .025), ease: 'outCubic' });
    CK.pop(inner, t, x0 + w / 2, y + h / 2, .45, .82);
    if (dOut !== null) CK.life(g, -9, dOut, .01, .35);
    g.w = w; g.h = h; g.x0 = x0; return g;
  };

  /** счётчик пункта «n/10»: рукописно, n — оранжевым; под ним 10 клеток, n-я заливается */
  N4.counter = (parent, n, total, { x, y, t, size = 300, label = 'пункт', cells = true }) => {
    const g = M.el('g', {}, parent);
    const sN = String(n), sT = '/' + total;
    const wN = N4.measure(sN, size, { family: 'Hand', weight: 700, ls: 0 }), wT = N4.measure(sT, size * .5, { family: 'Hand', weight: 700, ls: 0 });
    const x0 = x - (wN + wT + 10) / 2;
    if (label) CK.write(g, label, { x: x0 + 8, y: y - size * .78, size: 68, color: GR, t: t - .15, dur: .35 });
    CK.write(g, sN, { x: x0, y, size, color: OR, t, dur: .35 });
    CK.write(g, sT, { x: x0 + wN + 10, y, size: size * .5, color: CH, t: t + .2, dur: .3 });
    if (cells) {
      const cs = 30, gap = 12, cw = total * cs + (total - 1) * gap, cx0 = x - cw / 2, cy = y + 70;
      for (let i = 0; i < total; i++) {
        const xx = cx0 + i * (cs + gap), done = i < n - 1, cur = i === n - 1;
        const tt = t - .5 + i * .03;
        if (done) { M.el('rect', { x: xx + 3, y: cy + 3, width: cs - 6, height: cs - 6, fill: '#55524d' }, g); }
        S_(g, q => R.rect(xx, cy, cs, cs, { seed: q + i }), { t: tt, dur: .2, w: 3.5, color: cur ? OR : done ? GR : '#5c5853', dbl: false });
        if (cur) {
          const f = M.el('rect', { x: xx + 2, y: cy + 2, width: cs - 4, height: cs - 4, fill: OR }, g);
          CK.pop(f, t + .35, xx + cs / 2, cy + cs / 2, .4, .1);
        }
      }
    }
    return g;
  };

  /** карточка пункта (на весь экран): слева счётчик, справа тема, дата, статус-плашка, сноска */
  N4.pointCard = (o) => {
    const { world } = CK.setup();
    CK.cfg.minWrite = 56; CK.cfg.dimWrite = GR;
    N4.counter(world, o.n, 10, { x: 420, y: 600, t: -.3 });
    S_(world, q => R.line(745, 250, 750, 830, { seed: q, j: .6 }), { t: -.7, dur: .5, w: 4, color: DIM, dbl: false });
    const X0 = 830;
    const tl = N4.fit(world, o.title, { x: X0, y: o.title2 ? 400 : 455, size: 118, maxW: 880, t: o.tTitle, stag: .028 });
    if (o.title2) N4.fit(world, o.title2, { x: X0, y: 400 + tl.size * 1.05, size: tl.size, maxW: 880, t: o.tTitle + .15, stag: .028 });
    const yS = o.title2 ? 400 + tl.size * 1.05 + 95 : 555;
    if (o.sub) CK.write(world, o.sub, { x: X0 + 4, y: yS, size: 66, color: GR, t: o.tSub, dur: .5 });
    if (o.strike) N4.strike(world, X0, yS - 22, X0 + N4.measure(o.sub, 66, { family: 'Hand', weight: 700, ls: 0 }) + 10, yS - 26, { t: o.strike.t, w: 8 });
    if (o.sub2) CK.write(world, o.sub2.s, { x: X0 + 4, y: yS + 82, size: 66, color: OR, t: o.sub2.t, dur: .5 });
    const yP = (o.sub2 ? yS + 130 : yS + 50);
    const pl = N4.plate(world, o.kind, o.status, { x: X0, y: yP, t: o.tPlate, size: o.plateSize || 56, maxW: 880 });
    if (o.note) CK.write(world, o.note, { x: X0 + 6, y: yP + pl.h + 80, size: 58, color: GR, t: o.tNote, dur: .6 });
    return world;
  };
  N4.pointCam = (world, t, dur) => {
    const c = M.cam([{ t: 0, x: 965, y: 545, s: 1.0 }, { t: dur, x: 990, y: 540, s: 1.045, d: dur, e: 'inOutSine' }], t, { drift: 3, driftS: .002 });
    world.setAttribute('transform', c.tf);
  };

  // ---------- рисунки ----------
  /** домик; cx — центр, base — низ, s — масштаб (ширина ≈ 360·s) */
  N4.house = (parent, cx, base, s, { t, color = CH, w = 6, dur = .9, sign = null } = {}) => {
    const g = M.el('g', {}, parent), W2 = 170 * s, Hh = 230 * s, roof = 150 * s;
    CK.life(M.el('path', { d: `M${cx - W2},${base} L${cx - W2},${base - Hh} L${cx},${base - Hh - roof} L${cx + W2},${base - Hh} L${cx + W2},${base} Z`, fill: '#18191c' }, g), t + .2, 1e9, .3);
    S_(g, q => R.poly([[cx - W2, base - Hh], [cx - W2, base], [cx + W2, base], [cx + W2, base - Hh]], { seed: q }), { t, dur: dur * .4, w, color });
    S_(g, q => R.poly([[cx - W2 - 30 * s, base - Hh + 8 * s], [cx, base - Hh - roof], [cx + W2 + 30 * s, base - Hh + 8 * s]], { seed: q + 3 }), { t: t + dur * .3, dur: dur * .35, w, color });
    S_(g, q => R.rect(cx - 45 * s, base - 120 * s, 90 * s, 120 * s, { seed: q + 5 }), { t: t + dur * .6, dur: dur * .25, w: w * .8, color, dbl: false });
    if (!sign) {
      S_(g, q => R.rect(cx + 70 * s, base - 185 * s, 70 * s, 64 * s, { seed: q + 6 }), { t: t + dur * .7, dur: dur * .2, w: w * .7, color, dbl: false });
      S_(g, q => R.rect(cx - 140 * s, base - 185 * s, 70 * s, 64 * s, { seed: q + 7 }), { t: t + dur * .75, dur: dur * .2, w: w * .7, color, dbl: false });
    } else {   // табличка на фасаде над дверью
      const sw = 300 * s, sh = 78 * s, sx = cx - sw / 2, sy = base - 222 * s;
      CK.life(M.el('rect', { x: sx, y: sy, width: sw, height: sh, fill: '#2a1c10' }, g), t + dur * .7, 1e9, .2);
      S_(g, q => R.rect(sx, sy, sw, sh, { seed: q + 9 }), { t: t + dur * .7, dur: .25, w: w * .9, color: OR, dbl: false });
      const fs = Math.min(52 * s, sw * .86 / (6 * .78));
      const tx = N3.mont(g, sign, { x: cx, y: sy + sh / 2 + fs * .36, size: fs, anchor: 'middle', color: OR, weight: 900 });
      CK.life(tx, t + dur * .8, 1e9, .25);
    }
    return g;
  };
  /** банк: здание с колоннами + подпись */
  N4.bank = (parent, cx, base, w, h, { t, color = CH, label = 'БАНК', n = 4 } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x: cx - w / 2 - 10, y: base - h + 70, width: w + 20, height: h - 70, fill: '#16171a' }, g), t, 1e9, .3);
    CK.columns(g, cx, base, w, h, { t, color, n });
    if (label) { const tx = N3.mont(g, label, { x: cx, y: base - h + 58, size: 30, anchor: 'middle', color, weight: 800, ls: 3 }); CK.life(tx, t + .5, 1e9, .2); }
    return g;
  };
  /** квитанция: лист с зубчатым низом */
  N4.receipt = (parent, x, y, w, h, { t, color = CH, w0 = 6 } = {}) => {
    const g = M.el('g', {}, parent), z = 14, n = Math.round(w / 44);
    const pts = [[x, y], [x + w, y], [x + w, y + h]];
    for (let i = 1; i <= n; i++) pts.push([x + w - i * w / n + w / n / 2, y + h - z], [x + w - i * w / n, y + h]);
    CK.life(M.el('path', { d: 'M' + pts.map(p => p.map(M.f1).join(',')).join(' L') + ` L${x},${y} Z`, fill: '#18191c' }, g), t + .2, 1e9, .3);
    S_(g, q => R.poly([...pts, [x, y]], { seed: q, j: .5 }), { t, dur: .7, w: w0, color });
    return g;
  };
  /** телефон (вертикальный) */
  N4.phone = (parent, x, y, w, h, { t, color = CH, sw = 6 } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x, y, width: w, height: h, rx: 34, fill: '#151619' }, g), t + .15, 1e9, .3);
    S_(g, q => `M${x + 34},${y} L${x + w - 34},${y} Q${x + w},${y} ${x + w},${y + 34} L${x + w},${y + h - 34} Q${x + w},${y + h} ${x + w - 34},${y + h} L${x + 34},${y + h} Q${x},${y + h} ${x},${y + h - 34} L${x},${y + 34} Q${x},${y} ${x + 34},${y} Z`, { t, dur: .6, w: sw, color });
    S_(g, q => R.line(x + w / 2 - 40, y + 30, x + w / 2 + 40, y + 30, { seed: q }), { t: t + .5, dur: .15, w: sw * .8, color, dbl: false });
    return g;
  };
  /** ноутбук; x,y — левый верх экрана */
  N4.laptop = (parent, x, y, w, h, { t, color = CH, sw = 6 } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x, y, width: w, height: h, fill: '#151619', rx: 10 }, g), t + .15, 1e9, .3);
    S_(g, q => R.rect(x, y, w, h, { seed: q }), { t, dur: .45, w: sw, color });
    S_(g, q => R.poly([[x - 40, y + h + 34], [x, y + h], [x + w, y + h], [x + w + 40, y + h + 34], [x - 40, y + h + 34]], { seed: q + 2 }), { t: t + .35, dur: .35, w: sw, color, dbl: false });
    return g;
  };
  /** облачко-сообщение; хвостик слева снизу (tail = 'l') или справа ('r') */
  N4.bubble = (parent, x, y, w, h, { t, color = CH, tail = 'l', fill = '#1a1b1f', sw = 5 } = {}) => {
    const g = M.el('g', {}, parent), r = 28;
    const tl = tail === 'l' ? `L${x + 60},${y + h} L${x + 10},${y + h + 40} L${x + 30},${y + h}` : `L${x + w - 30},${y + h} L${x + w - 10},${y + h + 40} L${x + w - 60},${y + h}`;
    const d = tail === 'l'
      ? `M${x + r},${y} L${x + w - r},${y} Q${x + w},${y} ${x + w},${y + r} L${x + w},${y + h - r} Q${x + w},${y + h} ${x + w - r},${y + h} L${x + 60},${y + h} L${x + 10},${y + h + 40} L${x + 30},${y + h} L${x + r},${y + h} Q${x},${y + h} ${x},${y + h - r} L${x},${y + r} Q${x},${y} ${x + r},${y} Z`
      : `M${x + r},${y} L${x + w - r},${y} Q${x + w},${y} ${x + w},${y + r} L${x + w},${y + h - r} Q${x + w},${y + h} ${x + w - r},${y + h} L${x + w - 30},${y + h} L${x + w - 10},${y + h + 40} L${x + w - 60},${y + h} L${x + r},${y + h} Q${x},${y + h} ${x},${y + h - r} L${x},${y + r} Q${x},${y} ${x + r},${y} Z`;
    CK.life(M.el('path', { d, fill }, g), t + .1, 1e9, .25);
    S_(g, () => d, { t, dur: .5, w: sw, color, dbl: false });
    return g;
  };
  /** кроссовок, вид сбоку (носок вправо); x — пятка, base — подошва, s — масштаб (длина ≈ 520·s) */
  N4.sneaker = (parent, x, base, s, { t, color = CH, w = 6, dur = 1.0 } = {}) => {
    const g = M.el('g', {}, parent), P = pts => pts.map(([a, b]) => [x + a * s, base + b * s]);
    const upper = [[0, -40], [6, -150], [40, -190], [120, -196], [150, -150], [230, -120], [330, -100], [430, -80], [500, -55], [520, -30]];
    const sole = [[520, -30], [522, 0], [0, 0], [0, -40]];
    const body = M.smooth(P(upper)) + ' L' + P(sole).map(p => p.map(M.f1).join(',')).join(' L') + ' Z';
    CK.life(M.el('path', { d: body, fill: '#18191c' }, g), t + .2, 1e9, .3);
    S_(g, () => M.smooth(P(upper)), { t, dur: dur * .5, w, color });
    S_(g, q => R.poly(P([[520, -30], [522, 0], [0, 0], [0, -40]]), { seed: q }), { t: t + dur * .4, dur: dur * .3, w, color, dbl: false });
    S_(g, q => R.line(...P([[8, -32], [516, -30]]).flat(), { seed: q }), { t: t + dur * .55, dur: .2, w: w * .7, color, dbl: false });
    [0, 1, 2, 3].forEach(i => S_(g, q => R.line(...P([[150 + i * 34, -150 + i * 8], [190 + i * 34, -118 + i * 8]]).flat(), { seed: q + i }), { t: t + dur * .7 + i * .05, dur: .1, w: w * .7, color, dbl: false }));
    S_(g, q => M.smooth(P([[250, -112], [300, -60], [380, -48]])), { t: t + dur * .8, dur: .2, w: w * .7, color: OR, dbl: false });
    return g;
  };
  /** ценник со шнурком; x,y — левый верх, w,h */
  N4.tag = (parent, x, y, w, h, { t, color = OR, fill = '#2a1c10' } = {}) => {
    const g = M.el('g', {}, parent);
    const pts = [[x, y + h / 2], [x + 46, y], [x + w, y], [x + w, y + h], [x + 46, y + h]];
    CK.life(M.el('path', { d: 'M' + pts.map(p => p.join(',')).join(' L') + ' Z', fill }, g), t + .1, 1e9, .2);
    S_(g, q => R.poly(pts, { seed: q, closed: true }), { t, dur: .4, w: 6, color, dbl: false, filt: false });
    S_(g, q => R.ellipse(x + 44, y + h / 2, 11, 11, { seed: q }), { t: t + .3, dur: .15, w: 5, color, dbl: false });
    return g;
  };
  /** подарок; cx — центр, base — низ */
  N4.gift = (parent, cx, base, s, { t, color = CH, w = 6 } = {}) => {
    const g = M.el('g', {}, parent), W2 = 150 * s, H = 210 * s;
    CK.life(M.el('rect', { x: cx - W2, y: base - H, width: W2 * 2, height: H, fill: '#18191c' }, g), t + .2, 1e9, .3);
    S_(g, q => R.rect(cx - W2, base - H, W2 * 2, H, { seed: q }), { t, dur: .45, w, color });
    S_(g, q => R.rect(cx - W2 - 18 * s, base - H - 60 * s, W2 * 2 + 36 * s, 60 * s, { seed: q + 2 }), { t: t + .3, dur: .35, w, color, dbl: false });
    S_(g, q => R.line(cx, base - H - 60 * s, cx, base, { seed: q }), { t: t + .55, dur: .25, w: w * 1.4, color: OR, dbl: false, filt: false });
    S_(g, q => `M${cx},${base - H - 60 * s} C${cx - 90 * s},${base - H - 170 * s} ${cx - 150 * s},${base - H - 60 * s} ${cx},${base - H - 60 * s} C${cx + 150 * s},${base - H - 60 * s} ${cx + 90 * s},${base - H - 170 * s} ${cx},${base - H - 60 * s}`, { t: t + .7, dur: .4, w: w * 1.1, color: OR, dbl: false, filt: false });
    return g;
  };

  /** плашка «Не является инвестиционной рекомендацией» внизу (в hud, вне камеры) */
  N4.disclaimer = (hud, t = -.2) => {
    const P = M.el('g', {}, hud);
    M.el('rect', { x: 960 - 640, y: 920, width: 1280, height: 82, rx: 41, fill: 'rgba(10,11,13,.88)', stroke: 'rgba(239,232,220,.25)', 'stroke-width': 2 }, P);
    M.txt(P, 'Не является инвестиционной рекомендацией', { x: 960, y: 978, 'text-anchor': 'middle', fill: '#cfc8bd', style: 'font-family:Mont;font-weight:600;font-size:48px' });
    CK.life(P, t, 1e9, .3);
    return P;
  };

  // ---------- карта (схема без границ: точки городов по широте/долготе + сетка) ----------
  const MP = N4.MAP = { lon0: 37.5, lat0: 51.5, cx: 760, cy: 510, kx: 40, ky: 41 };
  N4.proj = (lon, lat) => [MP.cx + (lon - MP.lon0) * MP.kx, MP.cy - (lat - MP.lat0) * MP.ky];
  /** схема (не в масштабе): взаимное расположение городов сохранено — СПб северо-западнее Москвы, Иваново северо-восточнее, Владикавказ далеко на юге */
  N4.CITYXY = { spb: [430, 200], msk: [640, 430], iva: [900, 330], vlk: [860, 850] };
  /** сетка мелом: горизонтали и вертикали пунктиром (без подписей) */
  N4.graticule = (parent, { t }) => {
    const g = M.el('g', {}, parent);
    [250, 450, 650, 850].forEach((y, i) => N3.dash(g, 240, y, 1520, { t: t + i * .05, dur: .5, w: 2.5, color: '#4a4741', seg: 10, gap: 16 }));
    [400, 650, 900, 1150, 1400].forEach((x, i) => {
      const p = M.el('g', {}, g), n = 40, y1 = 120, y2 = 960;
      for (let k = 0; k < n; k++) { const a = M.lerp(y1, y2, k / n), b = M.lerp(y1, y2, (k + .4) / n);
        const pp = M.el('path', { d: `M${x},${M.f1(a)} L${x},${M.f1(b)}`, stroke: '#4a4741', 'stroke-width': 2.5, 'stroke-linecap': 'round' }, p);
        CK.items.push({ k: 'draw', el: pp, t: t + i * .05 + k * .01, dur: .05, ease: 'lin' }); }
    });
    return g;
  };
  /** точка города: кольцо + (по t2) оранжевая заливка и свечение */
  N4.city = (parent, key, { t, t2 = 1e9, color = CH, r = 13 }) => {
    const [x, y] = N4.CITYXY[key], g = M.el('g', {}, parent);
    const glow = M.el('circle', { cx: x, cy: y, r: 46, fill: OR, opacity: 0, filter: 'url(#glow)' }, g);
    const dot = M.el('circle', { cx: x, cy: y, r, fill: color }, g); CK.pop(dot, t, x, y, .4, .1);
    const ring = M.el('circle', { cx: x, cy: y, r: r + 10, fill: 'none', stroke: OR, 'stroke-width': 4, opacity: 0 }, g);
    fx.push(tt => {
      const u = M.p(tt, t2, .5);
      dot.setAttribute('fill', u > .5 ? OR : color);
      M.op(glow, u * (.55 + .15 * Math.sin(tt * 4)));
      const k = ((tt - t2) % 1.6) / 1.6;
      if (tt >= t2) { ring.setAttribute('r', M.f1(r + 8 + k * 46)); M.op(ring, (1 - k) * .8); } else M.op(ring, 0);
    });
    g.x = x; g.y = y; return g;
  };

  // ---------- доска «до 31 декабря» (места b70–b73: одна доска, камера едет вниз) ----------
  const LB = N4.LB = { X: 300, Y0: 290, DY: 400 };
  N4.listRows = [
    { a: 'ДЕНЬГИ ЗА РАБОТУ НА КАРТУ', b: 'САМОЗАНЯТОСТЬ' },
    { a: 'ПРОДАЖА КВАРТИРЫ', b: 'ДАТА ДЕНЕГ' },
    { a: 'ВЫЧЕТ ЗА 2023', b: 'ДО 31.12' },
    { a: 'ВКЛАДЫ', b: 'НЕ СНИМАТЬ' },
  ];
  /** строка списка i: номер+клетка (tBox), левая часть (tA), стрелка и правая часть (tB), галочка (tChk) */
  N4.listRow = (parent, i, { tBox, tA, tB, tChk, dim = false }) => {
    const y = LB.Y0 + i * LB.DY, row = N4.listRows[i], g = M.el('g', {}, parent);
    N4.box(g, LB.X - 120, y - 60, 66, { t: tBox, color: dim ? '#6b675f' : CH, seed: i * 5 });
    if (tChk < 1e8) S_(g, q => R.poly([[LB.X - 110, y - 30], [LB.X - 86, y - 2], [LB.X - 36, y - 76]], { seed: q + i }), { t: tChk, dur: .3, w: 12, color: OR, dbl: false, filt: false });
    if (tA < 1e8) {
      let sz = 64; const wa = z => N4.measure(row.a, z) + 150 + N4.measure(row.b, z);
      while (sz > 54 && LB.X + wa(sz) > 1760) sz -= 2;
      const a = CK.heading(g, row.a, { x: LB.X, y, size: sz, anchor: 'start', t: tA, stag: .018, weight: 900 });
      const ax = LB.X + a.width + 30;
      CK.arrow(g, ax, y - 22, ax + 90, y - 22, { t: tB - .25, color: OR, w: 7, head: 22, dur: .3 });
      g.wrap = LB.X + wa(sz) > 1760;
      if (g.wrap) CK.heading(g, row.b, { x: LB.X, y: y + 80, size: sz, anchor: 'start', color: OR, t: tB, stag: .018 });
      else CK.heading(g, row.b, { x: ax + 120, y, size: sz, anchor: 'start', color: OR, t: tB, stag: .018 });
    }
    return g;
  };

  /** подробности строк: k — строка под заголовком, w/dt — слово голоса (только для активной строки), x — сдвиг */
  N4.listNotesDef = [
    [{ k: 1, s: 'оформляется в приложении', w: 'делается', dt: -.2 }, { k: 2, s: 'с января такие операции на виду', w: 'С', dt: 0, c: 'OR', x: 110, eye: true }],
    [{ k: 0, s: 'посчитайте разницу', w: 'посчитайте', dt: -.1 }, { k: 1, s: 'год — по дате, когда пришли деньги', w: 'год', dt: -.1, c: 'CH' },
     { k: 2, s: 'разница ощутимая и деньги успеете до 31.12 — не тянуть', w: 'Если', dt: -.1, dur: 2.4, under: ['разница ощутимая и деньги успеете ', 'смысл'] },
     { k: 3, s: 'но гнать сделку только ради налога — не стоит', w: 'гнать', dt: -.2, c: 'OR', dur: 1.8 }],
    [{ k: 0, s: 'лечение', w: 'лечение', dt: -.1 }, { k: 0, s: '· учёба', w: 'учёбу', dt: -.1, x: 210 }, { k: 0, s: '· спорт', w: 'спорт', dt: -.1, x: 400 },
     { k: 1, s: 'вернуть налог — только до конца этого года', w: 'вернуть', dt: -.1, c: 'CH', dur: 1.6 }, { k: 2, s: 'потом — сгорает', w: 'Потом', dt: -.1, c: 'RED' }],
    [{ k: 0, s: 'посчитайте: проценты за год больше', w: 'Посчитайте', dt: -.1, c: 'CH', dur: 1.6, mont: ['160 000 ₽?', 'ста'] },
     { k: 1, s: 'если нет — для вас ничего не поменялось', w: 'Если', dt: -.1, c: 'CH', dur: 1.6 }],
  ];
  N4.listNotes = (parent, i, live) => {
    const C = { OR, CH, RED, GR };
    N4.listNotesDef[i].forEach(n => {
      const t = live ? CK.wt(n.w) + n.dt : -9, x = LB.X + 4 + (n.x || 0), y = LB.Y0 + i * LB.DY + 95 + n.k * 70, col = C[n.c || 'GR'];
      if (n.eye) CK.eye(parent, x - 70, y - 20, 1.1, { t: t - .1 });
      CK.write(parent, n.s, { x, y, size: 60, color: col, t, dur: live ? (n.dur || Math.min(1.4, .3 + n.s.length * .025)) : .01 });
      if (n.under) {
        const fm = { family: 'Hand', weight: 700, ls: 0 }, a = N4.measure(n.under[0], 60, fm), b = N4.measure(n.s, 60, fm);
        CK.under(parent, x + a, y + 14, x + b, y + 11, { t: live ? CK.wt(n.under[1]) - .1 : -9, w: 8, dur: .5 });
      }
      if (n.mont) {
        const w = N4.measure(n.s, 60, { family: 'Hand', weight: 700, ls: 0 });
        CK.heading(parent, n.mont[0], { x: x + w + 26, y: y + 4, size: 62, anchor: 'start', color: OR, t: live ? CK.wt(n.mont[1]) - .1 : -9, stag: .03 });
      }
    });
  };
  /** вся доска: заголовок; строки < active — готовы (с подробностями), active — по tm, следующая — пустая клетка.
      Строка active-2 и заголовок (при active = 1) гаснут в начале места — камера уходит вниз, обрезанных строк у края нет. */
  N4.listBoard = (world, active, tm) => {
    const fadeOut = g => CK.life(g, -9, .3, .01, .6);
    if (active <= 1) {
      const hg = M.el('g', {}, world);
      CK.heading(hg, 'ДО 31 ДЕКАБРЯ', { x: LB.X - 120, y: 150, size: 84, anchor: 'start', color: OR, t: active === 0 ? -.4 : -9, stag: .03 });
      CK.write(hg, 'четыре вещи', { x: LB.X - 120 + N4.measure('ДО 31 ДЕКАБРЯ', 84) + 40, y: 145, size: 64, color: GR, t: active === 0 ? .1 : -9, dur: .5 });
      if (active === 1) fadeOut(hg);
    }
    for (let i = Math.max(0, active - 2); i < 4; i++) {
      const g = M.el('g', {}, world);
      if (i < active) { N4.listRow(g, i, { tBox: -9, tA: -9, tB: -9, tChk: -9 }); N4.listNotes(g, i, false); if (i === active - 2) fadeOut(g); }
      else if (i === active) { N4.listRow(g, i, tm); N4.listNotes(g, i, true); }
      else if (i === active + 1 && active <= 1) N4.listRow(g, i, { tBox: active === 0 ? -.4 : 1.4, tA: 1e9, tB: 1e9, tChk: 1e9, dim: true });
    }
  };
  /** камера доски: центр по y для места active (строки active-1 и active целиком в кадре) */
  N4.listCamY = [480, 650, 980, 1310];

  window.N4 = N4;
})();
