/* «Рынки» №6 («1 января 2027 ваши переводы ПРОВЕРЯТ!»): общие рисунки стиля A для мест n6_*.
   Подключать после chalk.js, n3.js, n4.js, n5.js. В render сцены: CK.render(t); N3.render(t); N4.render(t); N5.render(t); N6.render(t).
   Сквозные образы: бухгалтер (налоговая, очки + папка) и охранник (банк, фуражка у турникета), карта банка, пазл, двери.
   Правила (паспорт, уроки приёмки №4–№5): первый кадр не пустой; ₽ — только Montserrat; подписи ≥ 52 px; штампов и наклонных рамок нет;
   при отъезде камеры уходящее гаснет (N5.out), а не режется краем; надписи не налезают на линии. */
(function () {
  const N6 = {};
  const { CH, DIM, OR, RED, GRN, BG } = CK;
  const R = M.rough, S_ = CK.stroke, GR = N3.GR;
  const fx = N6.fx = [];
  N6.render = t => { for (const f of fx) f(t); };
  const FILL = '#17181b';
  N6.FILL = FILL;

  /** стандартная заготовка сцены: мир, hud, кегль подписей ≥ 56 */
  N6.setup = () => { const r = CK.setup(); CK.cfg.minWrite = 56; CK.cfg.dimWrite = GR; return r; };
  /** все render-ы библиотек */
  N6.all = t => { CK.render(t); N3.render(t); N4.render(t); N5.render(t); N6.render(t); };

  /** группа, которая «дышит» (лёгкое покачивание вокруг точки опоры) — человечки не стоят статично */
  N6.breathe = (g, cx, base, { amp = 1.2, sp = 1.6, ph = 0 } = {}) => fx.push(t => {
    const a = Math.sin(t * sp + ph) * amp, k = 1 + Math.sin(t * sp * 2 + ph) * .006;
    g.setAttribute('transform', `translate(${cx},${base}) rotate(${a.toFixed(3)}) scale(1,${k.toFixed(4)}) translate(${-cx},${-base})`);
  });

  // ---------- человечки ----------
  /** человечек мелом; kind: 'acc' — бухгалтер (очки, папка), 'guard' — охранник (фуражка), 'plain'.
      cx — центр, base — ступни; высота ≈ 310·s. Возвращает внешнюю группу g: g.inner (дышит), g.head [x,y], g.hand [x,y] (правая рука), g.top (верх головы) */
  N6.person = (parent, cx, base, s, { t, kind = 'plain', color = CH, w = 7, dur = .9, breathe = true, folder = true } = {}) => {
    const g = M.el('g', {}, parent), inner = M.el('g', {}, g);
    const hy = base - 272 * s, hr = 38 * s, neck = base - 232 * s, hip = base - 112 * s;
    CK.life(M.el('circle', { cx, cy: hy, r: hr - 2, fill: FILL }, inner), t + .1, 1e9, .2);
    S_(inner, q => R.ellipse(cx, hy, hr, hr, { seed: q + 3 }), { t, dur: dur * .3, w, color, dbl: false });
    S_(inner, q => R.line(cx, neck, cx + 2, hip, { seed: q }), { t: t + dur * .25, dur: dur * .2, w, color, dbl: false });
    S_(inner, q => R.poly([[cx - 42 * s, base], [cx, hip], [cx + 42 * s, base]], { seed: q + 1 }), { t: t + dur * .4, dur: dur * .25, w, color, dbl: false });
    const hand = kind === 'acc' && folder ? [cx + 70 * s, base - 165 * s] : [cx + 62 * s, base - 128 * s];
    S_(inner, q => R.poly([[cx - 62 * s, base - 128 * s], [cx, base - 210 * s], hand], { seed: q + 2 }), { t: t + dur * .55, dur: dur * .25, w, color, dbl: false });
    if (kind === 'acc') {   // очки
      [-1, 1].forEach((sd, i) => S_(inner, q => R.ellipse(cx + sd * 16 * s + 6 * s, hy - 2 * s, 12 * s, 11 * s, { seed: q + 9 + i }), { t: t + dur * .7, dur: .2, w: w * .6, color: OR, dbl: false, filt: false }));
      S_(inner, q => R.line(cx - 3 * s, hy - 4 * s, cx + 13 * s, hy - 4 * s, { seed: q }), { t: t + dur * .8, dur: .1, w: w * .5, color: OR, dbl: false, filt: false });
      if (folder) {   // толстая папка в руке
        const fx0 = cx + 42 * s, fy0 = base - 225 * s, fw = 92 * s, fh = 120 * s;
        CK.life(M.el('rect', { x: fx0, y: fy0, width: fw, height: fh, rx: 6, fill: '#2a1c10' }, inner), t + dur * .75, 1e9, .2);
        S_(inner, q => R.rect(fx0, fy0, fw, fh, { seed: q + 5 }), { t: t + dur * .7, dur: .3, w: w * .8, color: OR, dbl: false });
        for (let i = 0; i < 3; i++) S_(inner, q => R.line(fx0 + 4 * s, fy0 + fh + 4 * s + i * 7 * s, fx0 + fw - 4 * s, fy0 + fh + 4 * s + i * 7 * s, { seed: q + i, j: .4 }), { t: t + dur * .85 + i * .04, dur: .12, w: w * .45, color: GR, dbl: false, filt: false });
        g.folder = [fx0, fy0, fw, fh];
      }
    }
    if (kind === 'guard') {  // фуражка: тулья + козырёк + кокарда
      S_(inner, q => `M${cx - 44 * s},${hy - 18 * s} Q${cx - 40 * s},${hy - 58 * s} ${cx + 6 * s},${hy - 60 * s} Q${cx + 50 * s},${hy - 58 * s} ${cx + 46 * s},${hy - 20 * s} Z`, { t: t + dur * .7, dur: .3, w: w * .85, color, dbl: false, fill: FILL });
      S_(inner, q => R.line(cx - 40 * s, hy - 18 * s, cx + 74 * s, hy - 12 * s, { seed: q }), { t: t + dur * .85, dur: .15, w: w * 1.1, color, dbl: false, filt: false });
      const kk = M.el('circle', { cx: cx + 4 * s, cy: hy - 38 * s, r: 7 * s, fill: OR }, inner); CK.life(kk, t + dur * .9, 1e9, .15);
    }
    if (breathe) N6.breathe(inner, cx, base, { ph: cx * .01 });
    g.inner = inner; g.head = [cx, hy]; g.hand = hand; g.top = kind === 'guard' ? hy - 62 * s : hy - hr; g.cx = cx; g.base = base;
    return g;
  };

  // ---------- турникет и шлагбаум ----------
  /** шлагбаум: столб (px, base), стрела длиной len от (px, py) — поворот задаёт set(угол°, 0 — горизонтально вправо, −90 — вверх) */
  N6.barrier = (parent, px, py, base, len, { t, color = CH, a0 = -80 } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x: px - 26, y: py - 20, width: 52, height: base - py + 20, fill: FILL }, g), t + .1, 1e9, .2);
    S_(g, q => R.rect(px - 26, py - 20, 52, base - py + 20, { seed: q + 4 }), { t, dur: .45, w: 6, color, dbl: false });
    S_(g, q => R.line(px - 70, base, px + 70, base, { seed: q }), { t: t + .2, dur: .2, w: 6, color, dbl: false });
    const arm = M.el('g', {}, g);
    const bw = 30, n = Math.max(3, Math.round(len / 70));
    CK.life(M.el('rect', { x: px, y: py - bw / 2, width: len, height: bw, rx: 8, fill: FILL }, arm), t + .3, 1e9, .2);
    for (let i = 0; i < n; i++) if (i % 2 === 0) { const r = M.el('rect', { x: px + 14 + i * (len - 14) / n, y: py - bw / 2 + 3, width: (len - 14) / n - 6, height: bw - 6, fill: OR, opacity: .95 }, arm); CK.life(r, t + .45 + i * .03, 1e9, .15); }
    S_(arm, q => R.rect(px, py - bw / 2, len, bw, { seed: q + 2, j: .5 }), { t: t + .3, dur: .35, w: 5, color, dbl: false });
    M.el('circle', { cx: px, cy: py, r: 14, fill: CH }, g);
    let ang = a0;
    const set = a => { ang = a; arm.setAttribute('transform', `rotate(${a.toFixed(2)} ${px} ${py})`); };
    set(a0);
    g.set = set; g.arm = arm; return g;
  };
  /** турникет: тумба + три лопасти (вращаются, если spin) */
  N6.turnstile = (parent, x, base, { t, color = CH, s = 1 } = {}) => {
    const g = M.el('g', {}, parent), w = 90 * s, h = 210 * s;
    CK.life(M.el('rect', { x, y: base - h, width: w, height: h, rx: 10, fill: FILL }, g), t + .1, 1e9, .2);
    S_(g, q => R.rect(x, base - h, w, h, { seed: q + 6 }), { t, dur: .4, w: 6, color, dbl: false });
    S_(g, q => R.line(x + 14 * s, base - h + 40 * s, x + w - 14 * s, base - h + 40 * s, { seed: q }), { t: t + .3, dur: .15, w: 4, color: GR, dbl: false });
    const lamp = M.el('circle', { cx: x + w / 2, cy: base - h + 20 * s, r: 9 * s, fill: GRN }, g); CK.life(lamp, t + .4, 1e9, .15);
    const hub = [x + w, base - h * .62], rot = M.el('g', {}, g);
    [0, 120, 240].forEach((a, i) => {
      const pth = M.el('path', { d: `M${hub[0]},${hub[1]} L${hub[0] + 120 * s},${hub[1]}`, stroke: color, 'stroke-width': 9 * s, 'stroke-linecap': 'round', fill: 'none', transform: `rotate(${a} ${hub[0]} ${hub[1]})`, filter: 'url(#chalk)' }, rot);
      CK.life(pth, t + .45 + i * .06, 1e9, .2);
    });
    M.el('circle', { cx: hub[0], cy: hub[1], r: 12 * s, fill: CH }, g);
    g.rot = rot; g.hub = hub; g.lamp = lamp;
    g.spin = a => rot.setAttribute('transform', `rotate(${a.toFixed(2)} ${hub[0]} ${hub[1]}) `);
    return g;
  };

  // ---------- банк, карты, деньги ----------
  /** банковская карта: скруглённый прямоугольник, чип, полоса; label — Montserrat (≥ 52) */
  N6.card = (parent, x, y, w, h, { t, label = null, sub = null, color = CH, labelColor = null, dur = .55, fill = '#1b1c20' } = {}) => {
    const g = M.el('g', {}, parent), r = Math.min(26, h * .12);
    const d = `M${x + r},${y} L${x + w - r},${y} Q${x + w},${y} ${x + w},${y + r} L${x + w},${y + h - r} Q${x + w},${y + h} ${x + w - r},${y + h} L${x + r},${y + h} Q${x},${y + h} ${x},${y + h - r} L${x},${y + r} Q${x},${y} ${x + r},${y} Z`;
    CK.life(M.el('path', { d, fill }, g), t + .1, 1e9, .3);
    S_(g, () => d, { t, dur, w: 6, color, dbl: false });
    const cw = w * .12, ch = h * .18;
    CK.life(M.el('rect', { x: x + w * .07, y: y + h * .2, width: cw, height: ch, rx: 6, fill: '#3a2a14' }, g), t + dur * .7, 1e9, .2);
    S_(g, q => R.rect(x + w * .07, y + h * .2, cw, ch, { seed: q + 3 }), { t: t + dur * .6, dur: .2, w: 4, color: OR, dbl: false, filt: false });
    S_(g, q => R.line(x + w * .09, y + h * .78, x + w * .55, y + h * .78, { seed: q, j: .4 }), { t: t + dur * .8, dur: .25, w: 5, color: GR, dbl: false });
    if (label) {
      const fs = Math.max(52, Math.min(h * .26, (w * .66) / Math.max(1, label.length * .86)));
      const lt = N3.mont(g, label, { x: x + w * .93, y: y + h * .6, size: fs, color: labelColor || color, weight: 900, anchor: 'end', ls: 2 });
      CK.life(lt, t + dur * .6, 1e9, .25);
    }
    g.box = { x, y, w, h }; return g;
  };
  /** маленький банк без названия (значок) */
  N6.bankIco = (parent, cx, base, s, { t, color = CH } = {}) => {
    const g = M.el('g', {}, parent), w = 200 * s, h = 190 * s, x0 = cx - w / 2;
    CK.life(M.el('rect', { x: x0 - 6, y: base - h + 60 * s, width: w + 12, height: h - 60 * s, fill: FILL }, g), t, 1e9, .25);
    S_(g, q => R.poly([[x0 - 16 * s, base - h + 58 * s], [cx, base - h], [x0 + w + 16 * s, base - h + 58 * s], [x0 - 16 * s, base - h + 58 * s]], { seed: q }), { t, dur: .3, w: 5, color, dbl: false });
    for (let i = 0; i < 4; i++) { const xx = x0 + 22 * s + i * (w - 44 * s) / 3;
      S_(g, q => R.line(xx, base - h + 78 * s, xx, base - 16 * s, { seed: q + i }), { t: t + .2 + i * .04, dur: .18, w: 6, color, dbl: false }); }
    S_(g, q => R.line(x0 - 20 * s, base, x0 + w + 20 * s, base, { seed: q }), { t: t + .4, dur: .15, w: 5, color, dbl: false });
    return g;
  };
  /** монетка с ₽ (Montserrat) */
  N6.coin = (parent, cx, cy, r, { t, color = OR } = {}) => CK.coin(parent, cx, cy, r, { t, color, sym: '₽', w: 5, fill: '#21180f' });

  /** поток монеток ₽ от x0 к x1 на высоте y между t0 и t1 (появляются и гаснут у концов) */
  N6.coinFlow = (parent, x0, x1, y, { t0, t1 = 1e9, n = 4, r = 30, sp = 230, color = OR } = {}) => {
    const g = M.el('g', {}, parent), L = Math.abs(x1 - x0), dir = Math.sign(x1 - x0), cs = [];
    for (let i = 0; i < n; i++) {
      const c = M.el('g', {}, g);
      M.el('circle', { cx: 0, cy: 0, r, fill: '#21180f', stroke: color, 'stroke-width': 5 }, c);
      M.txt(c, '₽', { x: 0, y: r * .36, 'text-anchor': 'middle', fill: color, style: `font-family:Mont;font-weight:900;font-size:${r * 1.05}px` });
      cs.push(c);
    }
    fx.push(tt => cs.forEach((c, i) => {
      const run = tt - t0 - i * L / sp / n;
      if (run < 0 || tt > t1 + .5) { c.style.visibility = 'hidden'; return; }
      const d = (run * sp) % L, x = x0 + dir * d, k = d / L;
      const o = Math.min(M.clamp(k / .12), M.clamp((1 - k) / .12)) * (1 - M.p(tt, t1, .5));
      c.style.visibility = o > 0 ? 'visible' : 'hidden'; M.op(c, o);
      c.setAttribute('transform', `translate(${M.f1(x)},${M.f1(y + Math.sin(run * 9) * 4)}) rotate(${M.f1(Math.sin(run * 5) * 10)})`);
    }));
    return g;
  };

  // ---------- пазл ----------
  /** путь кусочка пазла: стороны L/Rt — 'out' (выступ), 'in' (выемка) или null (ровная) */
  N6.piecePath = (x, y, w, h, L, Rt) => {
    const ym = y + h / 2, k = h * .13, f = M.f1;
    let d = `M${f(x)},${f(y)} L${f(x + w)},${f(y)}`;
    if (Rt) { const sx = Rt === 'out' ? 1 : -1;
      d += ` L${f(x + w)},${f(ym - k)} C${f(x + w + sx * k * 2.3)},${f(ym - k * 2.4)} ${f(x + w + sx * k * 2.3)},${f(ym + k * 2.4)} ${f(x + w)},${f(ym + k)}`; }
    d += ` L${f(x + w)},${f(y + h)} L${f(x)},${f(y + h)}`;
    if (L) { const sx = L === 'out' ? -1 : 1;
      d += ` L${f(x)},${f(ym + k)} C${f(x + sx * k * 2.3)},${f(ym + k * 2.4)} ${f(x + sx * k * 2.3)},${f(ym - k * 2.4)} ${f(x)},${f(ym - k)}`; }
    return d + ' Z';
  };
  /** кусочек пазла, въезжает из (dx,dy) к месту в tIn; внутри — заголовок date (оранжевый) и строки lines (Montserrat ≥ 52) */
  N6.piece = (parent, x, y, w, h, { t, L = null, Rt = null, dx = 0, dy = -260, date = '', lines = [], size = 54, color = CH, accent = OR, fill = '#1c1d21' } = {}) => {
    const g = M.el('g', {}, parent), inner = M.el('g', {}, g);
    const d = N6.piecePath(x, y, w, h, L, Rt);
    M.el('path', { d, fill }, inner);
    M.el('path', { d, fill: 'none', stroke: color, 'stroke-width': 6, 'stroke-linejoin': 'round', filter: 'url(#chalk)' }, inner);
    if (date) N3.mont(inner, date, { x: x + 46, y: y + 92, size: Math.max(52, size + 6), color: accent, weight: 900, ls: 2 });
    lines.forEach((s, i) => N3.mont(inner, s, { x: x + 46, y: y + 92 + (date ? 84 : 0) + i * size * 1.22, size, color, weight: 800, ls: 1 }));
    fx.push(tt => {
      const u = M.p(tt, t, .7, 'outBackSoft');
      inner.setAttribute('transform', `translate(${M.f1(dx * (1 - u))},${M.f1(dy * (1 - u))}) rotate(${M.f1((1 - u) * 6)} ${x + w / 2} ${y + h / 2})`);
      M.op(inner, M.p(tt, t, .25)); inner.style.visibility = tt < t ? 'hidden' : 'visible';
    });
    g.inner = inner; return g;
  };

  /** горизонтальная полоса-кусочек пазла: выступ/выемка сверху (T) и снизу (B) на kx·w от левого края */
  N6.stripPath = (x, y, w, h, T, B, kx = .94) => {
    const xm = x + w * kx, k = h * .13, f = M.f1;
    let d = `M${f(x)},${f(y)}`;
    if (T) { const sy = T === 'out' ? -1 : 1;
      d += ` L${f(xm - k)},${f(y)} C${f(xm - k * 2.4)},${f(y + sy * k * 2.3)} ${f(xm + k * 2.4)},${f(y + sy * k * 2.3)} ${f(xm + k)},${f(y)}`; }
    d += ` L${f(x + w)},${f(y)} L${f(x + w)},${f(y + h)}`;
    if (B) { const sy = B === 'out' ? 1 : -1;
      d += ` L${f(xm + k)},${f(y + h)} C${f(xm + k * 2.4)},${f(y + h + sy * k * 2.3)} ${f(xm - k * 2.4)},${f(y + h + sy * k * 2.3)} ${f(xm - k)},${f(y + h)}`; }
    return d + ` L${f(x)},${f(y + h)} Z`;
  };
  /** полоса-кусочек: въезжает в t из (dx,dy); содержимое добавлять в g.inner (оно едет вместе) */
  N6.strip = (parent, x, y, w, h, { t, T = null, B = null, dx = 0, dy = 300, color = CH, fill = '#1c1d21', rot = 4 } = {}) => {
    const g = M.el('g', {}, parent), inner = M.el('g', {}, g);
    const d = N6.stripPath(x, y, w, h, T, B);
    M.el('path', { d, fill }, inner);
    M.el('path', { d, fill: 'none', stroke: color, 'stroke-width': 6, 'stroke-linejoin': 'round', filter: 'url(#chalk)' }, inner);
    fx.push(tt => {
      const u = M.p(tt, t, .75, 'outBackSoft');
      inner.setAttribute('transform', `translate(${M.f1(dx * (1 - u))},${M.f1(dy * (1 - u))}) rotate(${M.f1((1 - u) * rot)} ${x + w / 2} ${y + h / 2})`);
      M.op(inner, M.p(tt, t, .25)); inner.style.visibility = tt < t ? 'hidden' : 'visible';
    });
    g.inner = inner; g.d = d; return g;
  };
  /** пустое место под кусочек (пунктир) */
  N6.slot = (parent, x, y, w, h, { t, T = null, B = null } = {}) => {
    const p = M.el('path', { d: N6.stripPath(x, y, w, h, T, B), fill: 'none', stroke: '#5c5853', 'stroke-width': 4, 'stroke-dasharray': '14 14', 'stroke-linecap': 'round' }, parent);
    CK.life(p, t, 1e9, .4); return p;
  };
  /** стандартный пазл «трёх изменений» (№6, главы 1): полосы 1400×220 */
  N6.PZ = { x: 260, w: 1400, h: 220, ys: [225, 445, 665], TB: [[null, 'out'], ['in', 'out'], ['in', null]],
    date: ['01.07.2026', '01.09.2026', '01.01.2027'], head: ['· ИНН', '· РОСФИНМОНИТОРИНГ', '· НАЛОГОВАЯ'],
    line: ['В КАЖДОМ ПЕРЕВОДЕ ПО СБП', '«МИР», СБП, QR — НАПРЯМУЮ', 'ДАННЫЕ ОТ ЦЕНТРОБАНКА'] };
  /** кусок i пазла: въезжает в t; tDate/tLine — когда пишутся строки (по умолчанию сразу) */
  N6.pz = (parent, i, { t, tLine = null, dx = 0, dy = 300 } = {}) => {
    const P = N6.PZ, y = P.ys[i];
    const s = N6.strip(parent, P.x, y, P.w, P.h, { t, T: P.TB[i][0], B: P.TB[i][1], dx, dy });
    N4.row(s.inner, [{ s: P.date[i], t: t + .2, color: OR }, { s: P.head[i], t: t + .35, color: CH }], { x: P.x + 46, y: y + 92, size: 58, gap: 22 });
    CK.heading(s.inner, P.line[i], { x: P.x + 46, y: y + 172, size: 56, anchor: 'start', t: tLine ?? t + .45, stag: .018, color: GR, weight: 800 });
    return s;
  };

  // ---------- предметы ----------
  /** дверь: коробка + полотно (полотно открывается: g.open(u), u 0..1 — scaleX вокруг петли) */
  N6.door = (parent, x, y, w, h, { t, color = CH, dur = .7 } = {}) => {
    const g = M.el('g', {}, parent);
    CK.life(M.el('rect', { x, y, width: w, height: h, fill: '#0c0d0f' }, g), t + .1, 1e9, .3);
    g.light = M.el('rect', { x: x + 4, y: y + 4, width: w - 8, height: h - 8, fill: OR, opacity: 0 }, g);
    S_(g, q => R.poly([[x - 14, y + h], [x - 14, y - 14], [x + w + 14, y - 14], [x + w + 14, y + h]], { seed: q + 2 }), { t, dur: dur * .6, w: 6, color, dbl: false });
    const leaf = M.el('g', {}, g);
    CK.life(M.el('rect', { x, y, width: w, height: h, fill: '#1c1d21' }, leaf), t + .2, 1e9, .3);
    S_(leaf, q => R.rect(x + 2, y + 2, w - 4, h - 4, { seed: q + 5 }), { t: t + dur * .4, dur: dur * .5, w: 5, color, dbl: false });
    S_(leaf, q => R.rect(x + w * .16, y + h * .1, w * .68, h * .34, { seed: q + 7 }), { t: t + dur * .7, dur: .25, w: 3.5, color: DIM, dbl: false });
    S_(leaf, q => R.rect(x + w * .16, y + h * .52, w * .68, h * .36, { seed: q + 8 }), { t: t + dur * .75, dur: .25, w: 3.5, color: DIM, dbl: false });
    const kn = M.el('circle', { cx: x + w * .86, cy: y + h * .5, r: 10, fill: OR }, leaf); CK.life(kn, t + dur * .8, 1e9, .15);
    S_(g, q => R.line(x - 40, y + h, x + w + 40, y + h, { seed: q }), { t: t + dur * .3, dur: .25, w: 6, color, dbl: false });
    g.leaf = leaf;
    g.open = u => { const k = 1 - .62 * u; M.op(g.light, .45 * M.clamp(u * 3)); leaf.setAttribute('transform', `translate(${x},0) scale(${k.toFixed(4)},1) translate(${-x},0)`); };
    g.box = { x, y, w, h }; return g;
  };
  /** навесной замок: g.shackle — дужка (поднимается и поворачивается при открытии: g.open(u)) */
  N6.lock = (parent, cx, cy, s, { t, color = CH, body = OR } = {}) => {
    const g = M.el('g', {}, parent), bw = 170 * s, bh = 140 * s;
    const sh = M.el('g', {}, g);
    S_(sh, q => `M${cx - 50 * s},${cy} L${cx - 50 * s},${cy - 70 * s} C${cx - 50 * s},${cy - 140 * s} ${cx + 50 * s},${cy - 140 * s} ${cx + 50 * s},${cy - 70 * s} L${cx + 50 * s},${cy}`, { t, dur: .4, w: 14 * s, color, dbl: false });
    CK.life(M.el('rect', { x: cx - bw / 2, y: cy, width: bw, height: bh, rx: 16 * s, fill: '#2a1c10' }, g), t + .2, 1e9, .25);
    S_(g, q => R.rect(cx - bw / 2, cy, bw, bh, { seed: q + 3 }), { t: t + .25, dur: .4, w: 7, color: body, dbl: false });
    const kh = M.el('path', { d: `M${cx},${cy + 50 * s} m-12,0 a12,12 0 1,1 24,0 l-6,40 h-12 z`, fill: body }, g); CK.life(kh, t + .55, 1e9, .2);
    g.open = u => sh.setAttribute('transform', `translate(0,${M.f1(-38 * s * Math.min(1, u * 1.6))}) rotate(${M.f1(-28 * M.clamp(u * 1.6 - .6))} ${cx - 50 * s} ${cy - 38 * s})`);
    return g;
  };
  /** папка: задник + лицевая створка (g.flap — открывается: g.open(u)) */
  N6.folder = (parent, x, y, w, h, { t, color = CH, label = null, labelSize = 64, accent = OR } = {}) => {
    const g = M.el('g', {}, parent);
    const back = `M${x},${y + 40} L${x},${y} L${x + w * .34},${y} L${x + w * .4},${y + 40} L${x + w},${y + 40} L${x + w},${y + h} L${x},${y + h} Z`;
    CK.life(M.el('path', { d: back, fill: '#1a1b1e' }, g), t + .1, 1e9, .3);
    S_(g, () => back, { t, dur: .55, w: 6, color, dbl: false });
    g.papers = M.el('g', {}, g);
    const flap = M.el('g', {}, g);
    CK.life(M.el('rect', { x, y: y + 70, width: w, height: h - 70, fill: '#2a1c10' }, flap), t + .3, 1e9, .3);
    S_(flap, q => R.rect(x, y + 70, w, h - 70, { seed: q + 4 }), { t: t + .35, dur: .45, w: 6, color: accent, dbl: false });
    if (label) { const lt = N3.mont(flap, label, { x: x + w / 2, y: y + 70 + (h - 70) / 2 + labelSize * .36, size: labelSize, anchor: 'middle', color: CH, weight: 900, ls: 2 }); CK.life(lt, t + .6, 1e9, .25); }
    g.flap = flap;
    g.open = u => { flap.setAttribute('transform', `translate(0,${y + h}) scale(1,${(1 - .55 * Math.min(1, u)).toFixed(4)}) translate(0,${-(y + h)})`); M.op(flap, 1 - M.clamp(u * 1.15)); flap.style.visibility = u >= .99 ? 'hidden' : 'visible'; };
    return g;
  };
  /** песочные часы; песок пересыпается между t0 и t1 */
  N6.hourglass = (parent, cx, cy, s, { t, t0, t1, color = CH } = {}) => {
    const g = M.el('g', {}, parent), W2 = 90 * s, H2 = 130 * s;
    S_(g, q => R.line(cx - W2 - 20 * s, cy - H2, cx + W2 + 20 * s, cy - H2, { seed: q }), { t, dur: .2, w: 8, color, dbl: false });
    S_(g, q => R.line(cx - W2 - 20 * s, cy + H2, cx + W2 + 20 * s, cy + H2, { seed: q + 1 }), { t: t + .1, dur: .2, w: 8, color, dbl: false });
    const glass = `M${cx - W2},${cy - H2} C${cx - W2},${cy - 30 * s} ${cx - 12 * s},${cy - 20 * s} ${cx - 10 * s},${cy} C${cx - 12 * s},${cy + 20 * s} ${cx - W2},${cy + 30 * s} ${cx - W2},${cy + H2} L${cx + W2},${cy + H2} C${cx + W2},${cy + 30 * s} ${cx + 12 * s},${cy + 20 * s} ${cx + 10 * s},${cy} C${cx + 12 * s},${cy - 20 * s} ${cx + W2},${cy - 30 * s} ${cx + W2},${cy - H2} Z`;
    const top = M.el('path', { fill: OR, opacity: .9 }, g), bot = M.el('path', { fill: OR, opacity: .9 }, g), stream = M.el('rect', { x: cx - 3 * s, y: cy, width: 6 * s, height: H2 - 8 * s, fill: OR }, g);
    S_(g, () => glass, { t: t + .15, dur: .5, w: 6, color, dbl: false });
    fx.push(tt => {
      const u = M.p(tt, t0, t1 - t0, 'lin'), on = tt > t + .4;
      const ht = (H2 - 18 * s) * (1 - u), hb = (H2 - 18 * s) * u;
      top.setAttribute('d', `M${cx - W2 * .55 * (ht / H2 + .25)},${cy - ht - 6 * s} L${cx + W2 * .55 * (ht / H2 + .25)},${cy - ht - 6 * s} L${cx},${cy - 4 * s} Z`);
      bot.setAttribute('d', `M${cx - W2 * .9},${cy + H2 - 4 * s} L${cx + W2 * .9},${cy + H2 - 4 * s} L${cx},${cy + H2 - 4 * s - hb * 1.1} Z`);
      M.op(top, on ? .9 : 0); M.op(bot, on && u > .01 ? .9 : 0); M.op(stream, on && u > 0 && u < 1 ? .9 : 0);
    });
    return g;
  };
  /** выписка: лист с заголовком «ВЫПИСКА» (Montserrat) и строками-линиями */
  N6.statement = (parent, x, y, w, h, { t, title = 'ВЫПИСКА', rows = 6, color = CH } = {}) => {
    const g = CK.doc(parent, x, y, w, h, { t, color, lines: 0 });
    CK.heading(g, title, { x: x + 40, y: y + 80, size: 56, anchor: 'start', t: t + .3, stag: .02, color: GR, weight: 800 });
    S_(g, q => R.line(x + 30, y + 110, x + w - 40, y + 111, { seed: q }), { t: t + .4, dur: .25, w: 4, color: DIM, dbl: false });
    return g;
  };

  // ---------- карточка пункта «N/6» ----------
  /** как N5.pointCard, но из шести пунктов. o: n, title, title2, sub, tSub, sub2 {s,t}, kind, status, tPlate, note, tNote */
  N6.pointCard = (o) => {
    const { world, hud } = N6.setup();
    N4.counter(world, o.n, 6, { x: 420, y: 600, t: o.tCounter ?? -1.0 });
    S_(world, q => R.line(745, 250, 750, 830, { seed: q, j: .6 }), { t: -1.6, dur: .5, w: 4, color: DIM, dbl: false });
    const X0 = 830, tT = o.tTitle ?? -1.1, y1 = o.title2 ? 390 : 445;
    const tl = N4.fit(world, o.title, { x: X0, y: y1, size: 118, maxW: 900, t: tT, stag: .028 });
    if (o.title2) N4.fit(world, o.title2, { x: X0, y: y1 + tl.size * 1.05, size: tl.size, maxW: 900, t: tT + .12, stag: .028, color: o.title2Color || CH });
    let y = o.title2 ? y1 + tl.size * 1.05 + 92 : 540;
    if (o.sub) { CK.write(world, o.sub, { x: X0 + 4, y, size: 64, color: GR, t: o.tSub, dur: .6 }); y += 84; }
    if (o.sub2) { CK.write(world, o.sub2.s, { x: X0 + 4, y, size: 64, color: OR, t: o.sub2.t, dur: .6 }); y += 84; }
    let yEnd = y - 30;
    if (o.status) {
      const pl = N4.plate(world, o.kind, o.status, { x: X0, y: y - 30, t: o.tPlate, size: o.plateSize || 54, maxW: 900 });
      yEnd = y - 30 + pl.h;
      if (o.note) { CK.write(world, o.note, { x: X0 + 6, y: yEnd + 75, size: 58, color: GR, t: o.tNote, dur: .6 }); yEnd += 90; }
    }
    return { world, hud, X0, yEnd };
  };

  /** плашка внизу экрана (в hud, вне камеры) */
  N6.bottomNote = (hud, str, t = -.2, w = 1560) => {
    const P = M.el('g', {}, hud);
    M.el('rect', { x: 960 - w / 2, y: 878, width: w, height: 92, rx: 46, fill: 'rgba(10,11,13,.9)', stroke: 'rgba(239,232,220,.28)', 'stroke-width': 2 }, P);
    M.txt(P, str, { x: 960, y: 942, 'text-anchor': 'middle', fill: '#d8d1c6', style: 'font-family:Mont;font-weight:600;font-size:52px' });
    CK.life(P, t, 1e9, .3);
    return P;
  };

  window.N6 = N6;
})();
