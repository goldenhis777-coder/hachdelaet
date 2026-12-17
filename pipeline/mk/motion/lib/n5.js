/* «Рынки» №5 («После Нового года будет поздно — 5 вещей до 31.12»): общие рисунки стиля A для мест n5_*.
   Подключать после chalk.js, n3.js, n4.js. В render сцены: CK.render(t); N3.render(t); N4.render(t); N5.render(t).
   Правила (паспорт, уроки приёмки №4): первый кадр не пустой; ₽ — только Montserrat; подписи ≥ 52 px; штампов нет;
   то, что уходит из кадра при отъезде камеры, гаснет заранее (обрезанных заголовков у края нет). */
(function () {
  const N5 = {};
  const { CH, DIM, OR, RED, GRN, BG } = CK;
  const R = M.rough, S_ = CK.stroke, GR = N3.GR;
  const fx = N5.fx = [];
  N5.render = t => { for (const f of fx) f(t); };
  let uid = 0; const nid = p => p + '_n5_' + (++uid);
  const FILL = '#17181b';

  /** гасит группу g к моменту t (чтобы не обрезалась краем при отъезде камеры) */
  N5.out = (g, t, d = .45) => CK.life(g, -9, t, .01, d);
  /** группа, которая появляется (fade) в tIn и (необязательно) гаснет в tOut */
  N5.grp = (parent, tIn = -9, tOut = 1e9, dIn = .3, dOut = .45) => { const g = M.el('g', {}, parent); CK.life(g, tIn, tOut, dIn, dOut); return g; };
  /** цена Montserrat (₽ — только им) */
  N5.money = (parent, str, o) => CK.heading(parent, str, { stag: .03, ...o });

  // ---------- карточка пункта «N/5» (вставка в начало реплики или на всю реплику ведущего) ----------
  /** o: n, title, title2, sub, sub2 {s,t}, kind, status, tTitle (≤ −0,9 → заголовок уже нарисован в первом кадре), tSub, tPlate, note, tNote.
      Возвращает {world, X0, yEnd} — yEnd: низ правой колонки (для дописывания своих строк). */
  N5.pointCard = (o) => {
    const { world, hud } = CK.setup();
    CK.cfg.minWrite = 56; CK.cfg.dimWrite = GR;
    N4.counter(world, o.n, 5, { x: 420, y: 600, t: o.tCounter ?? -1.0 });
    S_(world, q => R.line(745, 250, 750, 830, { seed: q, j: .6 }), { t: -1.6, dur: .5, w: 4, color: DIM, dbl: false });
    const X0 = 830;
    const tT = o.tTitle ?? -1.1;
    const y1 = o.title2 ? 390 : 445;
    const tl = N4.fit(world, o.title, { x: X0, y: y1, size: 118, maxW: 900, t: tT, stag: .028 });
    if (o.title2) N4.fit(world, o.title2, { x: X0, y: y1 + tl.size * 1.05, size: tl.size, maxW: 900, t: tT + .12, stag: .028, color: o.title2Color || CH });
    let y = o.title2 ? y1 + tl.size * 1.05 + 92 : 540;
    if (o.sub) { CK.write(world, o.sub, { x: X0 + 4, y, size: 64, color: GR, t: o.tSub, dur: .6 }); y += 80; }
    if (o.sub2) { CK.write(world, o.sub2.s, { x: X0 + 4, y, size: 64, color: OR, t: o.sub2.t, dur: .6 }); y += 80; }
    const yP = y - 30;
    let yEnd = yP;
    if (o.status) {
      const pl = N4.plate(world, o.kind, o.status, { x: X0, y: yP, t: o.tPlate, size: o.plateSize || 54, maxW: 900 });
      yEnd = yP + pl.h;
      if (o.note) { CK.write(world, o.note, { x: X0 + 6, y: yEnd + 75, size: 58, color: GR, t: o.tNote, dur: .6 }); yEnd += 90; }
    }
    return { world, hud, X0, yEnd };
  };
  N5.pointCam = (world, t, dur, k = 1.045) => {
    const c = M.cam([{ t: 0, x: 960, y: 545, s: 1.0 }, { t: dur, x: 990, y: 540, s: k, d: dur, e: 'inOutSine' }], t, { drift: 3, driftS: .002 });
    world.setAttribute('transform', c.tf);
    return c;
  };

  // ---------- листок календаря ----------
  /** листок: тёмный лист, «кольца» сверху, месяц (Montserrat ≥ 52) и крупное число/слово. Возвращает группу */
  N5.sheet = (parent, x, y, w, h, { t, top = 'ДЕКАБРЬ', big = '31', color = CH, bigColor = null, topColor = null, bigSize = null, fill = FILL, dur = .5, seed = 3 } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x, y, width: w, height: h, rx: 14, fill }, g), t + .1, 1e9, .25);
    S_(g, q => R.rect(x, y, w, h, { seed: q + seed, j: .6 }), { t, dur, w: 6, color, dbl: false });
    const bh = Math.min(96, h * .26);
    S_(g, q => R.line(x + 6, y + bh, x + w - 6, y + bh + 1, { seed: q + seed }), { t: t + dur * .6, dur: .25, w: 4, color, dbl: false });
    [.28, .72].forEach((k, i) => {
      const cx = x + w * k;
      S_(g, q => R.line(cx, y - 22, cx, y + 18, { seed: q + i }), { t: t + dur * .4, dur: .15, w: 9, color: GR, dbl: false, filt: false });
    });
    const ts = Math.min(58, Math.max(52, w * .16));
    const tt = N3.mont(g, top, { x: x + w / 2, y: y + bh / 2 + ts * .36, size: Math.max(52, Math.min(ts, (w - 30) / (top.length * .78))), anchor: 'middle', color: topColor || color, weight: 800, ls: 2 });
    CK.life(tt, t + dur * .6, 1e9, .2);
    const bs = bigSize || Math.min(h * .5, (w - 40) / Math.max(1, big.length * .66));
    const bt = N3.mont(g, big, { x: x + w / 2, y: y + bh + (h - bh) / 2 + bs * .36, size: bs, anchor: 'middle', color: bigColor || color, weight: 900, ls: 1 });
    CK.life(bt, t + dur * .7, 1e9, .25);
    g.box = { x, y, w, h };
    return g;
  };
  /** отрывной календарь: верхний листок (front) отрывается в tTear и улетает вниз с поворотом, под ним — back */
  N5.tearCal = (parent, x, y, w, h, { t, tTear, front, back }) => {
    const g = M.el('g', {}, parent);
    const b = N5.sheet(g, x, y, w, h, { t: t, ...back });
    const f = N5.sheet(g, x, y, w, h, { t: t, ...front, seed: 9 });
    fx.push(tt => {
      const u = M.p(tt, tTear, .75, 'inCubic');
      const lift = M.p(tt, tTear - .12, .18, 'outCubic');
      f.setAttribute('transform', `translate(${M.f1(u * 90)},${M.f1(-lift * 14 + u * 520)}) rotate(${M.f1(-lift * 4 + u * 38)} ${x + w * .2} ${y})`);
      M.op(f, 1 - M.p(tt, tTear + .35, .4));
      f.style.visibility = tt > tTear + .8 ? 'hidden' : 'visible';
    });
    return g;
  };
  /** перекидной календарь: front переворачивается вверх (scaleY → 0) в tFlip, затем открывается back */
  N5.flipCal = (parent, x, y, w, h, { t, tFlip, front, back }) => {
    const g = M.el('g', {}, parent);
    const b = N5.sheet(g, x, y, w, h, { t: t, ...back });
    const f = N5.sheet(g, x, y, w, h, { t: t, ...front, seed: 9 });
    fx.push(tt => {
      const u1 = M.p(tt, tFlip, .22, 'inCubic'), u2 = M.p(tt, tFlip + .22, .3, 'outBack');
      const sf = 1 - u1, sb = tt < tFlip + .22 ? 0 : u2;
      f.setAttribute('transform', `translate(0,${y}) scale(1,${Math.max(.001, sf).toFixed(3)}) translate(0,${-y})`);
      f.style.visibility = sf <= .002 ? 'hidden' : 'visible';
      if (tt >= tFlip) { b.setAttribute('transform', `translate(0,${y}) scale(1,${Math.max(.001, sb).toFixed(3)}) translate(0,${-y})`); b.style.visibility = sb <= .002 ? 'hidden' : 'visible'; }
      else { b.removeAttribute('transform'); b.style.visibility = 'hidden'; }
    });
    return g;
  };

  // ---------- корзина в телефоне (места b04, b25, b27 — одна и та же) ----------
  N5.CART = { x: 260, y: 110, w: 660, h: 860, rows: ['кроссовки', 'наушники', 'куртка на весну'] };
  /** o: t (телефон), tRows[3], tChk (галочки, 1e9 — нет), tTotal, total ('50 000 ₽'), live — анимировать */
  N5.cart = (parent, o) => {
    const C = N5.CART, g = M.el('g', {}, parent), { x, y, w, h } = C;
    N4.phone(g, x, y, w, h, { t: o.t, sw: 7 });
    CK.heading(g, 'КОРЗИНА', { x: x + 60, y: y + 150, size: 64, anchor: 'start', t: o.tHead ?? o.t + .2, stag: .025 });
    S_(g, q => R.line(x + 50, y + 190, x + w - 50, y + 192, { seed: q }), { t: (o.tHead ?? o.t) + .3, dur: .35, w: 4, color: DIM, dbl: false });
    const icons = [N5.sneakerIco, N5.phonesIco, N5.jacketIco];
    C.rows.forEach((s, i) => {
      const ry = y + 290 + i * 135, tr = o.tRows[i];
      icons[i](g, x + 105, ry - 18, { t: tr - .15 });
      CK.write(g, s, { x: x + 185, y: ry, size: 58, color: CH, t: tr, dur: Math.min(.7, .25 + s.length * .03) });
      if (o.tChk < 1e8) N4.check(g, x + w - 75, ry - 20, .95, { t: o.tChk + i * .12, color: OR, w: 8 });
      if (i < 2) S_(g, q => R.line(x + 60, ry + 52, x + w - 60, ry + 53, { seed: q + i, j: .4 }), { t: tr + .2, dur: .3, w: 2.5, color: '#4d4a45', dbl: false });
    });
    const ty = y + h - 130;
    S_(g, q => R.line(x + 50, ty - 75, x + w - 50, ty - 74, { seed: q + 7 }), { t: o.tTotal - .3, dur: .3, w: 4, color: DIM, dbl: false });
    CK.heading(g, 'ИТОГО', { x: x + 55, y: ty, size: 52, anchor: 'start', t: o.tTotal - .15, stag: .02, color: GR, weight: 800 });
    g.total = CK.heading(g, o.total || '50 000 ₽', { x: x + w - 50, y: ty, size: 60, anchor: 'end', t: o.tTotal, stag: .03 });
    g.ty = ty;
    return g;
  };

  // ---------- значки мелом ----------
  N5.sneakerIco = (parent, cx, cy, { t, color = CH }) => N4.sneaker(parent, cx - 52, cy + 26, .2, { t, color, w: 4.5, dur: .5 });
  N5.phonesIco = (parent, cx, cy, { t, color = CH }) => {
    const g = M.el('g', {}, parent);
    S_(g, q => `M${cx - 38},${cy + 14} C${cx - 40},${cy - 46} ${cx + 40},${cy - 46} ${cx + 38},${cy + 14}`, { t, dur: .3, w: 5, color, dbl: false });
    S_(g, q => R.rect(cx - 48, cy + 6, 20, 36, { seed: q }), { t: t + .2, dur: .2, w: 5, color, dbl: false });
    S_(g, q => R.rect(cx + 28, cy + 6, 20, 36, { seed: q + 3 }), { t: t + .25, dur: .2, w: 5, color, dbl: false });
    return g;
  };
  N5.jacketIco = (parent, cx, cy, { t, color = CH }) => {
    const g = M.el('g', {}, parent);
    S_(g, q => R.poly([[cx - 16, cy - 34], [cx - 44, cy - 24], [cx - 58, cy + 30], [cx - 42, cy + 34], [cx - 34, cy + 4], [cx - 34, cy + 44], [cx + 34, cy + 44], [cx + 34, cy + 4], [cx + 42, cy + 34], [cx + 58, cy + 30], [cx + 44, cy - 24], [cx + 16, cy - 34], [cx, cy - 22], [cx - 16, cy - 34]], { seed: q, j: .4 }), { t, dur: .45, w: 4.5, color, dbl: false });
    S_(g, q => R.line(cx, cy - 22, cx, cy + 44, { seed: q }), { t: t + .35, dur: .15, w: 3.5, color: OR, dbl: false });
    return g;
  };
  /** ступенчатый «Тройка»-билет (карта) */
  N5.card = (parent, x, y, w, h, { t, label = 'ТРОЙКА', color = CH } = {}) => {
    const g = M.el('g', {}, parent), r = 26;
    const d = `M${x + r},${y} L${x + w - r},${y} Q${x + w},${y} ${x + w},${y + r} L${x + w},${y + h - r} Q${x + w},${y + h} ${x + w - r},${y + h} L${x + r},${y + h} Q${x},${y + h} ${x},${y + h - r} L${x},${y + r} Q${x},${y} ${x + r},${y} Z`;
    CK.life(M.el('path', { d, fill: '#1b1c20' }, g), t + .1, 1e9, .3);
    S_(g, () => d, { t, dur: .55, w: 6, color, dbl: false });
    S_(g, () => `M${x + 24},${y + h * .72} C${x + w * .3},${y + h * .55} ${x + w * .6},${y + h * .9} ${x + w - 24},${y + h * .66}`, { t: t + .4, dur: .4, w: 5, color: OR, dbl: false });
    const lt = N3.mont(g, label, { x: x + 34, y: y + h * .4, size: Math.min(60, w * .16), color, weight: 900, ls: 3 }); CK.life(lt, t + .3, 1e9, .25);
    return g;
  };
  /** копилка; cx,cy — центр тела, s — масштаб (ширина ≈ 420·s) */
  N5.piggy = (parent, cx, cy, s, { t, color = CH, w = 6 } = {}) => {
    const g = M.el('g', {}, parent), rx = 190 * s, ry = 135 * s;
    const body = R.ellipse(cx, cy, rx, ry, { seed: 4, j: 1.5, n: 34 });
    CK.life(M.el('ellipse', { cx, cy, rx: rx - 3, ry: ry - 3, fill: FILL }, g), t + .2, 1e9, .3);
    [[-120, 1], [-50, 1], [60, 1], [125, 1]].forEach(([dx], i) => {
      const lx = cx + dx * s, ly = cy + ry * .82;
      S_(g, q => R.rect(lx - 22 * s, ly, 44 * s, 52 * s, { seed: q + i }), { t: t + .35 + i * .05, dur: .2, w: w * .9, color, dbl: false });
      CK.life(M.el('rect', { x: lx - 20 * s, y: ly - 6, width: 40 * s, height: 56 * s, fill: FILL }, g), t + .3, 1e9, .2);
    });
    S_(g, () => body, { t, dur: .6, w, color });
    CK.life(M.el('ellipse', { cx: cx + rx * .98, cy: cy + 8 * s, rx: 34 * s, ry: 42 * s, fill: FILL }, g), t + .4, 1e9, .2);
    S_(g, q => R.ellipse(cx + rx * .98, cy + 8 * s, 34 * s, 42 * s, { seed: q }), { t: t + .45, dur: .25, w, color, dbl: false });
    [-10, 12].forEach((dy, i) => M.el('circle', { cx: cx + rx * .98 + 6 * s, cy: cy + 8 * s + dy * s, r: 6 * s, fill: color }, g));
    S_(g, q => R.poly([[cx + 70 * s, cy - ry * .82], [cx + 110 * s, cy - ry * 1.28], [cx + 140 * s, cy - ry * .7]], { seed: q }), { t: t + .5, dur: .25, w, color, dbl: false });
    M.el('circle', { cx: cx + 120 * s, cy: cy - 40 * s, r: 9 * s, fill: color }, g);
    S_(g, q => `M${cx - rx},${cy - 10 * s} C${cx - rx - 50 * s},${cy - 40 * s} ${cx - rx - 40 * s},${cy + 30 * s} ${cx - rx - 70 * s},${cy}`, { t: t + .55, dur: .2, w: w * .8, color, dbl: false });
    // прорезь
    S_(g, q => R.line(cx - 60 * s, cy - ry * .93, cx + 30 * s, cy - ry * .96, { seed: q }), { t: t + .6, dur: .2, w: w * 1.4, color: OR, dbl: false, filt: false });
    g.slotXY = [cx - 15 * s, cy - ry * .95];
    return g;
  };
  /** машина (кроссовер), вид сбоку; cx — центр, base — низ колёс; ширина ≈ 620·s */
  N5.auto = (parent, cx, base, s, { t, color = CH, w = 6, dur = 1.0 } = {}) => {
    const g = M.el('g', {}, parent), P = pts => pts.map(([a, b]) => [cx + a * s, base + b * s]);
    const body = [[-300, -60], [-305, -120], [-280, -150], [-170, -170], [-110, -250], [80, -255], [170, -175], [280, -160], [308, -120], [305, -60]];
    const d = M.smooth(P(body)) + ` L${M.f1(cx + 305 * s)},${M.f1(base - 60 * s)} Z`;
    CK.life(M.el('path', { d, fill: FILL }, g), t + .2, 1e9, .3);
    S_(g, () => M.smooth(P(body)), { t, dur: dur * .5, w, color });
    // низ кузова между колёсами
    S_(g, q => R.poly(P([[-305, -60], [-250, -60]]), { seed: q }), { t: t + dur * .45, dur: .1, w, color, dbl: false });
    S_(g, q => R.poly(P([[-110, -60], [125, -60]]), { seed: q + 1 }), { t: t + dur * .5, dur: .15, w, color, dbl: false });
    S_(g, q => R.poly(P([[265, -60], [305, -60]]), { seed: q + 2 }), { t: t + dur * .55, dur: .1, w, color, dbl: false });
    // окна
    S_(g, q => R.poly(P([[-150, -170], [-100, -235], [-10, -238], [-10, -170]]), { seed: q, closed: true, j: .5 }), { t: t + dur * .45, dur: .25, w: w * .75, color, dbl: false });
    S_(g, q => R.poly(P([[10, -170], [10, -238], [75, -236], [140, -172]]), { seed: q + 4, closed: true, j: .5 }), { t: t + dur * .5, dur: .25, w: w * .75, color, dbl: false });
    S_(g, q => R.line(...P([[200, -140], [250, -138]]).flat(), { seed: q }), { t: t + dur * .6, dur: .1, w: w * .8, color: OR, dbl: false });
    [[-180, -55], [195, -55]].forEach(([wx, wy], i) => {
      const [X, Y] = [cx + wx * s, base + wy * s];
      CK.life(M.el('circle', { cx: X, cy: Y, r: 62 * s, fill: BG }, g), t + dur * .5, 1e9, .1);
      S_(g, q => R.ellipse(X, Y, 60 * s, 60 * s, { seed: q + i }), { t: t + dur * (.55 + i * .08), dur: dur * .25, w, color });
      S_(g, q => R.ellipse(X, Y, 22 * s, 22 * s, { seed: q + i + 4 }), { t: t + dur * (.7 + i * .08), dur: .15, w: w * .6, color, dbl: false });
    });
    return g;
  };
  /** кошелёк; x,y — левый верх */
  N5.wallet = (parent, x, y, w, h, { t, color = CH } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x, y, width: w, height: h, rx: 22, fill: FILL }, g), t + .15, 1e9, .3);
    S_(g, q => R.rect(x, y, w, h, { seed: q, j: .6 }), { t, dur: .5, w: 6, color });
    S_(g, q => R.poly([[x + w, y + h * .32], [x + w * .66, y + h * .32], [x + w * .66, y + h * .68], [x + w, y + h * .68]], { seed: q + 2 }), { t: t + .35, dur: .3, w: 5, color, dbl: false });
    M.el('circle', { cx: x + w * .76, cy: y + h * .5, r: 9, fill: OR }, g);
    return g;
  };
  /** зуб */
  N5.tooth = (parent, cx, cy, s, { t, color = CH } = {}) => {
    const g = M.el('g', {}, parent);
    const pts = [[-90, -60], [-60, -100], [-20, -90], [0, -75], [20, -90], [60, -100], [90, -60], [85, 10], [65, 60], [50, 130], [25, 140], [10, 70], [-10, 70], [-25, 140], [-50, 130], [-65, 60], [-85, 10]];
    const d = M.smooth(pts.map(([a, b]) => [cx + a * s, cy + b * s]), true);
    CK.life(M.el('path', { d, fill: FILL }, g), t + .2, 1e9, .3);
    S_(g, () => d, { t, dur: .7, w: 6, color });
    S_(g, () => `M${cx - 50 * s},${cy - 50 * s} Q${cx - 60 * s},${cy - 20 * s} ${cx - 45 * s},${cy + 5 * s}`, { t: t + .6, dur: .2, w: 4, color: GR, dbl: false });
    return g;
  };
  /** ёлка; cx — центр, base — низ */
  N5.tree = (parent, cx, base, s, { t, color = CH } = {}) => {
    const g = M.el('g', {}, parent);
    [[0, 150, 260], [1, 120, 190], [2, 90, 125]].forEach(([i, hw, top]) => {
      const yb = base - 40 * s - i * 80 * s;
      S_(g, q => R.poly([[cx - hw * s, yb], [cx, yb - top * s * .62], [cx + hw * s, yb], [cx - hw * s, yb]], { seed: q + i }), { t: t + i * .15, dur: .35, w: 5.5, color: GRN, dbl: false });
    });
    S_(g, q => R.rect(cx - 18 * s, base - 40 * s, 36 * s, 40 * s, { seed: q }), { t: t + .4, dur: .2, w: 5, color, dbl: false });
    const st = M.el('path', { d: N5.starD(cx, base - 40 * s - 160 * s - 70 * s, 26 * s), fill: OR }, g);
    CK.pop(st, t + .6, cx, base - 270 * s, .4, .1);
    return g;
  };
  N5.starD = (cx, cy, r) => { let d = ''; for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * .45 : r; d += (i ? 'L' : 'M') + M.f1(cx + Math.cos(a) * rr) + ',' + M.f1(cy + Math.sin(a) * rr); } return d + 'Z'; };
  /** пламя (мерцает); cx — центр, base — низ */
  N5.flame = (parent, cx, base, s, { t } = {}) => {
    const g = M.el('g', {}, parent), inner = M.el('g', {}, g);
    M.el('path', { d: `M${cx},${base} C${cx - 60 * s},${base} ${cx - 70 * s},${base - 70 * s} ${cx - 30 * s},${base - 120 * s} C${cx - 20 * s},${base - 80 * s} ${cx},${base - 90 * s} ${cx + 5 * s},${base - 160 * s} C${cx + 50 * s},${base - 110 * s} ${cx + 70 * s},${base - 60 * s} ${cx + 50 * s},${base - 20 * s} C${cx + 40 * s},${base} ${cx + 20 * s},${base} ${cx},${base} Z`, fill: RED, opacity: .9 }, inner);
    M.el('path', { d: `M${cx},${base - 6 * s} C${cx - 30 * s},${base - 8 * s} ${cx - 30 * s},${base - 50 * s} ${cx - 8 * s},${base - 75 * s} C${cx},${base - 50 * s} ${cx + 10 * s},${base - 60 * s} ${cx + 12 * s},${base - 90 * s} C${cx + 35 * s},${base - 55 * s} ${cx + 34 * s},${base - 20 * s} ${cx},${base - 6 * s} Z`, fill: OR }, inner);
    CK.pop(g, t, cx, base, .4, .1);
    fx.push(tt => { const k = 1 + Math.sin(tt * 13) * .05 + Math.sin(tt * 7.3) * .04; inner.setAttribute('transform', `translate(${cx},${base}) scale(${(2 - k).toFixed(3)},${k.toFixed(3)}) translate(${-cx},${-base})`); });
    return g;
  };
  /** часы-циферблат (стрелки на 12) */
  N5.clock = (parent, cx, cy, r, { t, color = CH, hand = OR } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('circle', { cx, cy, r: r - 3, fill: FILL }, g), t + .1, 1e9, .25);
    S_(g, q => R.ellipse(cx, cy, r, r, { seed: q }), { t, dur: .4, w: 6, color });
    for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6, r1 = r * (i % 3 ? .86 : .78);
      S_(g, q => R.line(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1, cx + Math.cos(a) * r * .94, cy + Math.sin(a) * r * .94, { seed: q + i, j: .2 }), { t: t + .3 + i * .02, dur: .08, w: 4, color, dbl: false, filt: false }); }
    const h1 = M.el('g', {}, g), h2 = M.el('g', {}, g);
    S_(h1, q => R.line(cx, cy, cx, cy - r * .55, { seed: q }), { t: t + .5, dur: .15, w: 9, color: hand, dbl: false, filt: false });
    S_(h2, q => R.line(cx, cy, cx, cy - r * .8, { seed: q + 2 }), { t: t + .55, dur: .15, w: 6, color: hand, dbl: false, filt: false });
    CK.life(M.el('circle', { cx, cy, r: 9, fill: hand }, g), t + .5, 1e9, .15);
    g.h1 = h1; g.h2 = h2; return g;
  };
  /** человечек с идлом: возвращает объект f (CK.figure) + положение; позу ставить в render через CK.pose */
  N5.fig = (parent, { color = CH, s = .8, w = 6 } = {}) => CK.figure(parent, { color, s, w });

  window.N5 = N5;
})();
