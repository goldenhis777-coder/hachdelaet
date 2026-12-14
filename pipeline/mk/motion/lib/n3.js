/* «Рынки» №3 (дефолт 1998 / сейчас): общие рисунки стиля A для мест n3_*.
   Подключать после chalk.js. N3.fx — свои покадровые эффекты (функции от t); в render сцены звать N3.render(t) после CK.render(t). */
(function () {
  const N3 = {};
  const { CH, DIM, OR, BG } = CK;
  const R = M.rough, S_ = CK.stroke;
  const GR = N3.GR = '#cfc8bd';
  const fx = N3.fx = [];
  N3.render = t => { for (const f of fx) f(t); for (const f of fx) f(t); };   // дважды: эффекты зависят друг от друга, кадр — чистая функция t
  let uid = 0; const nid = p => p + '_n3_' + (++uid);

  /** время слова или запасное (для сцен с вариантами текста) */
  N3.wt = (word, fb, n = 0) => { try { return CK.wt(word, n); } catch (e) { return fb; } };

  /** текст Montserrat (без анимации — жизнью управляет CK.life) */
  N3.mont = (parent, str, { x, y, size = 60, color = CH, anchor = 'start', weight = 900, ls = 1 }) =>
    M.txt(parent, str, { x, y, fill: color, 'text-anchor': anchor, style: `font-family:Mont;font-weight:${weight};font-size:${size}px;letter-spacing:${ls}px` });

  /** надпись Montserrat, проявляется слева направо (как CK.write, но печатными) */
  N3.type = (parent, str, { x, y, size = 60, color = CH, anchor = 'start', weight = 900, t, dur = null, ls = 1 }) => {
    const g = M.el('g', {}, parent);
    const e = N3.mont(g, str, { x, y, size, color, anchor, weight, ls });
    const bb = e.getBBox(), id = nid('ty');
    const cp = M.el('clipPath', { id }, g);
    const r = M.el('rect', { x: bb.x - 8, y: bb.y - 20, width: 0, height: bb.height + 40 }, cp);
    e.setAttribute('clip-path', `url(#${id})`);
    dur = dur || Math.max(.3, Math.min(.9, str.length * .03));
    CK.items.push({ k: 'write', el: r, w: bb.width + 16, t, dur, ease: 'inOutSine' });
    g.bb = bb; g.txt = e; return g;
  };

  /** горизонтальная пунктирная линия мелом (рисуется слева направо) */
  N3.dash = (parent, x1, y, x2, { t, dur = .5, color = GR, w = 4, seg = 22, gap = 14, y2 = null } = {}) => {
    const g = M.el('g', {}, parent), n = Math.floor((x2 - x1) / (seg + gap)), yy = y2 === null ? y : y2;
    for (let i = 0; i <= n; i++) {
      const a = x1 + i * (seg + gap), b = Math.min(x2, a + seg), ya = M.lerp(y, yy, (a - x1) / (x2 - x1)), yb = M.lerp(y, yy, (b - x1) / (x2 - x1));
      const p = M.el('path', { d: `M${M.f1(a)},${M.f1(ya)} L${M.f1(b)},${M.f1(yb)}`, stroke: color, 'stroke-width': w, 'stroke-linecap': 'round', fill: 'none' }, g);
      CK.items.push({ k: 'draw', el: p, t: t + dur * i / (n + 1), dur: .08, ease: 'lin' });
    }
    return g;
  };

  // ---------- тряпка: стирает группу target слева направо ----------
  N3.erase = (parent, target, x0, x1, yTop, yBot, t0, dur = .9) => {
    const id = nid('er');
    const cp = M.el('clipPath', { id }, parent);
    const r = M.el('rect', { x: x0 - 200, y: yTop - 300, width: x1 - x0 + 600, height: yBot - yTop + 600 }, cp);
    target.setAttribute('clip-path', `url(#${id})`);
    const haze = M.el('rect', { x: x0, y: yTop, width: 0, height: yBot - yTop, fill: GR, opacity: 0, rx: 30, filter: 'url(#glowS)' }, parent);
    const rag = M.el('g', {}, parent);
    M.el('path', { d: 'M-70,-48 Q-20,-62 62,-50 Q78,-5 66,46 Q10,60 -66,50 Q-80,0 -70,-48 Z', fill: '#3b3934', stroke: GR, 'stroke-width': 4, filter: 'url(#chalk)' }, rag);
    for (let i = 0; i < 3; i++) M.el('path', { d: `M${-50 + i * 30},-40 Q${-40 + i * 30},0 ${-52 + i * 30},40`, fill: 'none', stroke: GR, 'stroke-width': 3, opacity: .5 }, rag);
    fx.push(t => {
      const u = M.p(t, t0, dur, 'inOutSine');
      const x = M.lerp(x0 - 90, x1 + 90, u), cy = (yTop + yBot) / 2;
      const y = cy + Math.sin(u * Math.PI * 7) * (yBot - yTop) * .38;
      r.setAttribute('x', M.f1(t < t0 ? x0 - 200 : x));
      rag.setAttribute('transform', `translate(${M.f1(x)},${M.f1(y)}) rotate(${M.f1(Math.sin(u * 23) * 10)})`);
      const vis = t >= t0 - .25 && t <= t0 + dur + .35;
      M.op(rag, vis ? Math.min(M.p(t, t0 - .25, .25), 1 - M.p(t, t0 + dur, .35)) : 0);
      rag.style.visibility = vis ? 'visible' : 'hidden';
      haze.setAttribute('width', M.f1(Math.max(0, Math.min(x, x1) - x0)));
      M.op(haze, 0);
    });
    return rag;
  };

  // ---------- «Запорожец» (ЗАЗ-965, «горбатый»), вид сбоку; ширина ≈ 530·s ----------
  N3.car = (parent, cx, cy, s, { t, dur = 1.1, color = CH, w = 6, seed = 21 } = {}) => {
    const g = M.el('g', {}, parent);
    const P = pts => pts.map(([x, y]) => [cx + x * s, cy + y * s]);
    const body = [[-255, 30], [-268, -10], [-252, -48], [-195, -74], [-150, -146], [-70, -176], [30, -172], [110, -130], [160, -78], [236, -62], [266, -22], [262, 30], [0, 34]];
    CK.life(M.el('path', { d: M.smooth(P(body), true), fill: '#17181b' }, g), t + .2, 1e9, .3);
    S_(g, () => M.smooth(P(body), true), { t, dur: dur * .55, w, color, seed });
    const win = [[-142, -102], [-118, -138], [-62, -160], [20, -156], [92, -118], [108, -96]];
    S_(g, q => R.poly(P(win), { seed: q, closed: true, j: .6 }), { t: t + dur * .45, dur: dur * .3, w: w * .75, color, dbl: false });
    S_(g, q => R.line(...P([[-30, -160], [-34, -96]]).flat(), { seed: q }), { t: t + dur * .6, dur: .15, w: w * .7, color, dbl: false });
    S_(g, q => R.line(...P([[-34, -92], [-40, 18]]).flat(), { seed: q }), { t: t + dur * .62, dur: .15, w: w * .6, color, dbl: false });
    S_(g, q => R.line(...P([[-10, -60], [20, -60]]).flat(), { seed: q }), { t: t + dur * .66, dur: .1, w: w * .6, color, dbl: false });
    S_(g, q => R.ellipse(cx + 236 * s, cy - 30 * s, 13 * s, 13 * s, { seed: q }), { t: t + dur * .7, dur: .15, w: w * .6, color, dbl: false });
    S_(g, q => R.line(...P([[-275, 14], [-240, 14]]).flat(), { seed: q }), { t: t + dur * .7, dur: .1, w: w * .8, color, dbl: false });
    S_(g, q => R.line(...P([[248, 14], [280, 14]]).flat(), { seed: q }), { t: t + dur * .7, dur: .1, w: w * .8, color, dbl: false });
    [[-160, 34], [165, 34]].forEach(([wx, wy], i) => {
      const [X, Y] = [cx + wx * s, cy + wy * s];
      CK.life(M.el('circle', { cx: X, cy: Y, r: 52 * s, fill: BG }, g), t + dur * .5, 1e9, .1);
      S_(g, q => R.ellipse(X, Y, 50 * s, 50 * s, { seed: q + i }), { t: t + dur * (.5 + i * .1), dur: dur * .3, w, color });
      S_(g, q => R.ellipse(X, Y, 18 * s, 18 * s, { seed: q + i + 4 }), { t: t + dur * (.65 + i * .1), dur: .15, w: w * .6, color, dbl: false });
    });
    return g;
  };

  // ---------- клубень картошки ----------
  N3.potato = (parent, cx, cy, rx, ry, { t, dur = .55, color = CH, w = 6, seed = 3, rot = 0 } = {}) => {
    const g = M.el('g', { transform: `rotate(${rot} ${cx} ${cy})` }, parent);
    const d = R.ellipse(cx, cy, rx, ry, { seed, j: 4.5, n: 34 });
    CK.life(M.el('path', { d, fill: '#1d1d1f' }, g), t + dur * .5, 1e9, .3);
    CK.hatch(g, cx - rx, cy - ry, rx * 2, ry * 2, { t: t + dur * .6, dur: .4, color: GR, gap: 20, sw: 3, op: .28, clip: d, seed });
    S_(g, () => d, { t, dur, w, color, seed });
    const r = M.rng(seed + 9);
    for (let i = 0; i < 4; i++) {
      const ex = cx + (r() - .5) * rx * 1.1, ey = cy + (r() - .5) * ry * 1.0;
      const a = r() * Math.PI, ca = Math.cos(a) * 8, sa = Math.sin(a) * 8;
      S_(g, q => `M${M.f1(ex - ca)},${M.f1(ey - sa)} L${M.f1(ex + ca)},${M.f1(ey + sa)}`, { t: t + dur + i * .06, dur: .12, w: w * .55, color, dbl: false });
    }
    return g;
  };

  // ---------- плотина из кирпичей ----------
  /** cx — центр, base — низ; ряды кирпичей сужаются кверху. Возвращает {g, bricks[{g,x,y,w,h,row}], top, faceL(y), faceR(y)} */
  N3.dam = (parent, cx, base, { t, s = 1, rows = 6, color = CH, w = 5, dur = 1.2, seed = 31 } = {}) => {
    const g = M.el('g', {}, parent), bricks = [];
    const bh = 56 * s, W0 = 470 * s, dW = 46 * s;
    for (let i = 0; i < rows; i++) {
      const rw = W0 - i * dW, y = base - (i + 1) * bh, n = i % 2 ? 3 : 4, bw = rw / n;
      for (let j = 0; j < n; j++) {
        const x = cx - rw / 2 + j * bw, bg = M.el('g', {}, g);
        CK.life(M.el('rect', { x: x + 2, y: y + 2, width: bw - 4, height: bh - 4, fill: '#1a1b1e' }, bg), t + (i * n + j) * dur / (rows * 3.5), 1e9, .2);
        S_(bg, q => R.rect(x + 3, y + 3, bw - 6, bh - 6, { seed: q + i * 7 + j }), { t: t + (i * n + j) * dur / (rows * 3.5), dur: .22, w, color, dbl: false });
        bricks.push({ g: bg, x, y, w: bw, h: bh, row: i, col: j });
      }
    }
    const top = base - rows * bh;
    const faceL = y => cx - (W0 - ((base - y) / bh) * dW) / 2, faceR = y => cx + (W0 - ((base - y) / bh) * dW) / 2;
    return { g, bricks, top, base, cx, faceL, faceR, W0 };
  };
  /** вода слева от плотины: штриховка + волны; уровень level можно менять через obj.set(level) */
  N3.water = (parent, x0, dam, level, { t, seed = 41, op = .42 } = {}) => {
    const g = M.el('g', {}, parent), id = nid('wt');
    const cp = M.el('clipPath', { id }, parent);
    const poly = M.el('path', {}, cp);
    const set = lv => poly.setAttribute('d', `M${x0},${M.f1(lv)} L${M.f1(dam.faceL(lv) + 4)},${M.f1(lv)} L${M.f1(dam.faceL(dam.base) + 4)},${dam.base} L${x0},${dam.base} Z`);
    set(level);
    const hg = M.el('g', { 'clip-path': `url(#${id})` }, g);
    CK.hatch(hg, x0, dam.top - 200, dam.cx - x0, dam.base - dam.top + 200, { t, dur: .6, color: GR, gap: 18, sw: 3, op, rx: 0, seed });
    const wave = M.el('path', { fill: 'none', stroke: GR, 'stroke-width': 5, 'stroke-linecap': 'round', filter: 'url(#chalk)' }, g);
    let lv = level;
    fx.push(tt => {
      const xe = dam.faceL(lv), pts = [];
      for (let x = x0; x <= xe; x += 18) pts.push([x, lv + Math.sin(x * .03 + tt * 3) * 6]);
      pts.push([xe, lv]);
      wave.setAttribute('d', M.smooth(pts));
      M.op(wave, M.p(tt, t, .4));
    });
    return { g, set: v => { lv = v; set(v); } };
  };

  // ---------- поплавок на волнах ----------
  N3.waves = (parent, x0, x1, y, { t, amp = 10, k = .028, sp = 2.2, n = 2, gap = 34, color = GR } = {}) => {
    const ps = [];
    for (let i = 0; i < n; i++) ps.push(M.el('path', { fill: 'none', stroke: color, 'stroke-width': 5 - i, 'stroke-linecap': 'round', filter: 'url(#chalk)', opacity: 1 - i * .35 }, parent));
    const o = { amp, y };
    fx.push(tt => {
      const v = M.p(tt, t, .5);
      ps.forEach((p, i) => {
        const pts = [], xe = M.lerp(x0, x1, M.p(tt, t + i * .1, .6, 'inOutCubic'));
        for (let x = x0; x <= xe + .1; x += 16) pts.push([x, o.y + i * gap + Math.sin(x * k + tt * sp + i) * o.amp * (1 - i * .3)]);
        if (pts.length < 2) pts.push([x0 + 1, o.y]);
        p.setAttribute('d', M.smooth(pts)); p.style.visibility = v > 0 ? 'visible' : 'hidden';
      });
    });
    o.at = (x, tt) => o.y + Math.sin(x * k + tt * sp) * o.amp;
    return o;
  };
  N3.bobber = (parent, s = 1, { t } = {}) => {
    const g = M.el('g', {}, parent), inner = M.el('g', {}, g);
    M.el('path', { d: `M${-34 * s},0 A${34 * s},${34 * s} 0 0 1 ${34 * s},0 Z`, fill: OR }, inner);
    M.el('path', { d: `M${-34 * s},0 A${34 * s},${34 * s} 0 0 0 ${34 * s},0 Z`, fill: '#1a1b1e' }, inner);
    M.el('circle', { r: 34 * s, fill: 'none', stroke: CH, 'stroke-width': 5, filter: 'url(#chalk)' }, inner);
    M.el('path', { d: `M0,${-34 * s} L0,${-78 * s}`, stroke: CH, 'stroke-width': 6, 'stroke-linecap': 'round', filter: 'url(#chalk)' }, inner);
    CK.pop(inner, t, 0, 0, .5, .2);
    return g;
  };

  // ---------- таблица «1998 | 2026» (места b48, b50, b51 — одна и та же) ----------
  const TB = N3.TB = { X0: 120, XA: 690, XB: 1245, X1: 1800, HY: 175, HL: 218, R1: 375, R2: 520, R3: 820, R4: 1000 };
  N3.tableHead = (parent, { t }) => {
    const g = M.el('g', {}, parent);
    CK.heading(g, '1998', { x: (TB.XA + TB.XB) / 2, y: TB.HY, size: 88, t, stag: .03 });
    CK.heading(g, '2026', { x: (TB.XB + TB.X1) / 2, y: TB.HY, size: 88, color: OR, t: t + .12, stag: .03 });
    S_(g, q => R.line(TB.X0, TB.HL, TB.X1, TB.HL + 2, { seed: q, j: .6 }), { t: t + .1, dur: .5, w: 6 });
    return g;
  };
  /** вертикальные разделители до низа yb (растут вниз) */
  N3.tableCols = (parent, yb, { t }) => {
    const g = M.el('g', {}, parent);
    [TB.XA, TB.XB].forEach((x, i) => S_(g, q => R.line(x, 95, x + 1, yb, { seed: q + i, j: .5 }), { t: t + i * .08, dur: .5, w: 4, color: DIM, dbl: false }));
    return g;
  };
  N3.rowLine = (parent, y, { t }) => S_(parent, q => R.line(TB.X0, y, TB.X1, y + 1, { seed: q + y, j: .5 }), { t, dur: .45, w: 3, color: DIM, dbl: false });
  /** подпись строки (1–2 строки) */
  N3.rowLabel = (parent, lines, yTop, yBot, { t }) => {
    const g = M.el('g', {}, parent), lh = 60, y0 = (yTop + yBot) / 2 - (lines.length - 1) * lh / 2 + 20;
    lines.forEach((s, i) => CK.heading(g, s, { x: TB.X0 + 10, y: y0 + i * lh, size: 54, anchor: 'start', t: t + i * .1, stag: .02, weight: 800 }));
    return g;
  };
  /** значение в ячейке + штрихованная полоса (доля frac от ширины ячейки) */
  N3.cell = (parent, col, str, yTop, yBot, { t, color = CH, frac = null, size = 60, tb = null }) => {
    const g = M.el('g', {}, parent), xa = col ? TB.XB : TB.XA, xb = col ? TB.X1 : TB.XB, x = xa + 36;
    const hasBar = frac !== null, yv = hasBar ? yTop + (yBot - yTop) * .5 : (yTop + yBot) / 2 + 22;
    CK.heading(g, str, { x, y: yv, size, anchor: 'start', t, stag: .025, color });
    if (hasBar) {
      const bw = Math.max(26, (xb - xa - 72) * frac), by = yv + 26, bh = 24;
      const tt = tb === null ? t + .35 : tb;
      const bg = M.el('g', {}, g), id = nid('bar');
      const cp = M.el('clipPath', { id }, g); const r = M.el('rect', { x: x - 10, y: by - 10, width: 0, height: bh + 20 }, cp);
      bg.setAttribute('clip-path', `url(#${id})`);
      M.el('rect', { x, y: by, width: bw, height: bh, fill: '#1b1c20' }, bg);
      CK.hatch(bg, x, by, bw, bh, { t: -9, dur: .01, color, gap: 12, sw: 3, rx: 0, op: .6 });
      CK.stroke(bg, q => M.rough.rect(x, by, bw, bh, { seed: q + bw }), { t: -9, dur: .01, w: 4, color, dbl: false });
      CK.items.push({ k: 'write', el: r, w: bw + 20, t: tt, dur: .7, ease: 'outCubic' });
    }
    return g;
  };

  /** строки 1–2 (место b48): внешний госдолг и резервы; tm — времена появления */
  N3.rows12 = (parent, tm) => {
    const g = M.el('g', {}, parent);
    N3.rowLabel(g, ['ВНЕШНИЙ', 'ГОСДОЛГ'], TB.HL, TB.R1, { t: tm.l1 });
    N3.cell(g, 0, '> 150 млрд $', TB.HL, TB.R1, { t: tm.a1, frac: 1 });
    N3.cell(g, 1, '≈ 55 млрд $', TB.HL, TB.R1, { t: tm.b1, frac: 55 / 150, color: OR });
    N3.rowLine(g, TB.R1, { t: tm.l2 - .2 });
    N3.rowLabel(g, ['РЕЗЕРВЫ', 'ЦБ'], TB.R1, TB.R2, { t: tm.l2 });
    N3.cell(g, 0, '12,5 млрд $', TB.R1, TB.R2, { t: tm.a2, frac: 12.5 / 687 });
    N3.cell(g, 1, '≈ 687 млрд $', TB.R1, TB.R2, { t: tm.b2, frac: 1, color: OR });
    return g;
  };

  /** строка «КУРС»: 1998 — плотина (рвётся), 2026 — поплавок на волнах. tm — времена событий */
  N3.kursRow = (parent, tm) => {
    const g = M.el('g', {}, parent), y0 = TB.R2, y1 = TB.R3;
    N3.rowLabel(g, ['КУРС'], y0, y1, { t: tm.label });
    // 1998: коридор + плотина
    const c1 = (TB.XA + TB.XB) / 2;
    CK.heading(g, 'КОРИДОР', { x: TB.XA + 36, y: y0 + 72, size: 56, anchor: 'start', t: tm.kor, stag: .025 });
    const icp = nid('ic'), icpE = M.el('clipPath', { id: icp }, g);
    M.el('rect', { x: TB.XA + 6, y: y0 + 4, width: TB.XB - TB.XA - 12, height: y1 - y0 + 60 }, icpE);
    const ill = M.el('g', { 'clip-path': `url(#${icp})` }, g);
    const dam = N3.dam(ill, c1 + 100, y1 - 22, { t: tm.dam, s: .62, rows: 5, w: 4.5, dur: .7 });
    const wat = N3.water(ill, TB.XA + 30, dam, dam.top + 30, { t: tm.dam + .3, op: .4 });
    // давление растёт: уровень к верху плотины
    const flood = M.el('g', {}, ill), fid = nid('fl');
    const fcp = M.el('clipPath', { id: fid }, ill); const frect = M.el('rect', { x: dam.cx - 40, y: dam.top - 10, width: 0, height: dam.base - dam.top + 12 }, fcp);
    flood.setAttribute('clip-path', `url(#${fid})`);
    CK.hatch(flood, dam.cx - 40, dam.base - 70, TB.XB - dam.cx + 30, 70, { t: -9, dur: .01, color: GR, gap: 18, sw: 3, op: .4, rx: 0 });
    const arrows = [0, 1].map(i => { const a = M.el('g', {}, ill); CK.arrow(a, TB.XA + 50, dam.top + 70 + i * 50, dam.faceL(dam.top + 70 + i * 50) - 14, dam.top + 70 + i * 50, { t: tm.press + i * .12, color: OR, w: 6, head: 18, dur: .35 }); return a; });
    fx.push(t => {
      const u = M.p(t, tm.press, 1.0, 'inOutCubic');
      wat.set(M.lerp(dam.top + 30, dam.top + 4, u));
      const b = M.p(t, tm.burst, .55, 'outCubic');
      dam.bricks.forEach((k, i) => {
        if (k.row < 1) return;
        const r = M.rng(i + 7), dx = (60 + r() * 150) * b, dy = (-60 + r() * 60) * b + 150 * b * b * (k.row / 5), rot = (r() - .5) * 140 * b;
        k.g.setAttribute('transform', `translate(${M.f1(dx)},${M.f1(dy)}) rotate(${M.f1(rot)} ${M.f1(k.x + k.w / 2)} ${M.f1(k.y + k.h / 2)})`);
        M.op(k.g, 1 - .75 * M.p(t, tm.burst + .25, .5));
      });
      wat.set(b > 0 ? M.lerp(dam.top + 4, dam.base - 60, b) : M.lerp(dam.top + 30, dam.top + 4, u));
      frect.setAttribute('width', M.f1((TB.XB - dam.cx) * M.p(t, tm.burst, .5, 'outCubic')));
      arrows.forEach(a => M.op(a, 1 - M.p(t, tm.burst, .25)));
      M.op(ill, 1 - .45 * M.p(t, tm.burst + .8, .8));
    });
    // 2026: плавает
    CK.heading(g, 'ПЛАВАЕТ', { x: TB.XB + 36, y: y0 + 72, size: 56, anchor: 'start', color: OR, t: tm.pl, stag: .025 });
    CK.write(g, 'с 10.11.2014', { x: TB.XB + 36, y: y0 + 148, size: 72, color: GR, t: tm.date, dur: .6 });
    const wv = N3.waves(g, TB.XB + 30, TB.X1 - 30, y1 - 70, { t: tm.float, amp: 12, n: 2, gap: 30 });
    const bob = N3.bobber(g, 1, { t: tm.float + .3 });
    const bx = (TB.XB + TB.X1) / 2 + 120;
    fx.push(t => {
      const dip = M.p(t, tm.fall, .5, 'inOutCubic') * (1 - M.p(t, tm.fall + 1.2, .8, 'inOutCubic'));
      wv.amp = M.lerp(12, 8, M.p(t, tm.calm || 1e9, 1.5));
      const y = wv.at(bx, t) - 4 + dip * 26;
      bob.setAttribute('transform', `translate(${bx},${M.f1(y)}) rotate(${M.f1(Math.cos(bx * .028 + t * 2.2) * 9)})`);
    });
    if (tm.fall < 1e8) {
      const da = M.el('g', {}, g);
      CK.arrow(da, bx + 90, y0 + 150, bx + 90, y1 - 120, { t: tm.fall, color: OR, w: 6, head: 18, dur: .35 });
      CK.life(da, tm.fall, tm.fall + 2.2, .2, .5);
    }
    return g;
  };

  // ---------- купюра ----------
  N3.bill = (parent, x, y, w, h, str, { t, color = CH, size = null, seed = 51, dur = .6, numColor = null } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x: x + 2, y: y + 2, width: w - 4, height: h - 4, fill: '#1a1b1e', rx: 8 }, g), t + .15, 1e9, .3);
    S_(g, q => R.rect(x, y, w, h, { seed: q }), { t, dur: dur * .6, w: 6, color, seed });
    S_(g, q => R.rect(x + 18, y + 18, w - 36, h - 36, { seed: q + 3 }), { t: t + dur * .3, dur: dur * .5, w: 3, color: DIM, dbl: false });
    S_(g, q => R.ellipse(x + h * .36, y + h / 2, h * .17, h * .17, { seed: q + 5 }), { t: t + dur * .45, dur: .25, w: 3.5, color: DIM, dbl: false });
    const tx = N3.mont(g, str, { x: x + h * .7 + (w - h * .7 - 18) / 2, y: y + h / 2 + (size || h * .3) * .36, size: size || h * .3, color: numColor || color, anchor: 'middle' });
    CK.life(tx, t + dur * .5, 1e9, .3);
    g.txt = tx; return g;
  };

  // ---------- копилка-свинка (вправо), cx,cy — центр туловища; rx ≈ 150·s ----------
  N3.pig = (parent, cx, cy, s, { t, color = CH, w = 6, seed = 61, dur = .9 } = {}) => {
    const g = M.el('g', {}, parent), rx = 150 * s, ry = 112 * s;
    const body = R.ellipse(cx, cy, rx, ry, { seed, j: 1.2 });
    CK.life(M.el('path', { d: body, fill: '#18191c' }, g), t + .2, 1e9, .3);
    S_(g, () => body, { t, dur: dur * .5, w, color, seed });
    S_(g, q => R.ellipse(cx + rx * .98, cy - 4 * s, 26 * s, 34 * s, { seed: q }), { t: t + dur * .4, dur: .2, w, color, dbl: false });
    [[-6, -10], [6, -10]].forEach(([dx], i) => S_(g, q => R.ellipse(cx + rx * .98 + dx * s, cy - 4 * s, 4 * s, 7 * s, { seed: q + i }), { t: t + dur * .5, dur: .1, w: w * .6, color, dbl: false }));
    S_(g, q => R.poly([[cx + rx * .45, cy - ry * .78], [cx + rx * .62, cy - ry * 1.22], [cx + rx * .74, cy - ry * .66]], { seed: q }), { t: t + dur * .45, dur: .2, w, color, dbl: false });
    S_(g, q => R.ellipse(cx + rx * .62, cy - ry * .3, 7 * s, 7 * s, { seed: q }), { t: t + dur * .55, dur: .1, w: w * .8, color, dbl: false });
    [-.55, -.2, .25, .55].forEach((k, i) => S_(g, q => R.line(cx + rx * k, cy + ry * .86, cx + rx * k, cy + ry * 1.18, { seed: q + i }), { t: t + dur * .6 + i * .04, dur: .12, w: w * 1.3, color, dbl: false }));
    S_(g, q => `M${M.f1(cx - rx)},${M.f1(cy - 10 * s)} q${M.f1(-30 * s)},${M.f1(-10 * s)} ${M.f1(-24 * s)},${M.f1(-34 * s)} q${M.f1(16 * s)},${M.f1(-6 * s)} ${M.f1(8 * s)},${M.f1(12 * s)}`, { t: t + dur * .7, dur: .2, w: w * .8, color, dbl: false });
    S_(g, q => R.line(cx - 40 * s, cy - ry * .97, cx + 30 * s, cy - ry * .97, { seed: q }), { t: t + dur * .75, dur: .15, w: w * 1.2, color: OR, dbl: false, filt: false });
    return { g, cx, cy, rx, ry, body };
  };

  window.N3 = N3;
})();
