// «Рынки» №7+: 3D-иконки (Fluent 3D, MIT; своя монета ₽) в тёмном стиле «Рисовалки». Правила паспорта 18.12:
// сетка и одно выравнивание, ровные отступы, не больше 2–3 подписей на экран, финальный кадр по центру.
(function () {
  const N7 = window.N7 = {};
  const { CH, OR, RED, GRN } = CK;
  const ICO = '../../../../assets/icons3d/fluent/';
  const fx = N7.fx = [];
  N7.render = t => { for (const f of fx) f(t); };
  N7.all = t => { N6.all(t); N7.render(t); };

  // иконка: всплывает (масштаб от 0.3, лёгкий перелёт) и чуть «дышит»
  N7.icon = (parent, name, cx, cy, size, { t, dur = .45, float = true, out = 1e9, shadow = true } = {}) => {
    const o = M.el('g', {}, parent), g = M.el('g', {}, o);
    if (shadow) M.el('ellipse', { cx, cy: cy + size * .52, rx: size * .36, ry: size * .07, fill: '#000', opacity: .35 }, g);
    const im = M.el('image', { href: ICO + name + '.png', x: cx - size / 2, y: cy - size / 2, width: size, height: size }, g);
    fx.push(tt => {
      const u = M.p(tt, t, dur, 'outBack'), v = M.p(tt, out, .3, 'inCubic');
      const s = Math.max(.001, (.3 + .7 * u) * (1 - .3 * v)), fl = float ? Math.sin((tt - t) * 1.6) * size * .018 * M.p(tt, t + dur, .4) : 0;
      g.setAttribute('transform', `translate(${M.f1(cx)},${M.f1(cy + fl)}) scale(${s.toFixed(3)}) translate(${M.f1(-cx)},${M.f1(-cy)})`);
      M.op(o, M.p(tt, t, .15) * (1 - v));
    });
    return o;
  };
  // подпись под иконкой — Montserrat, по центру
  N7.label = (parent, str, x, y, { t, size = 54, color = CH, anchor = 'middle', out = 1e9 } = {}) => {
    const g = M.el('g', {}, parent);
    N3.mont(g, str, { x, y, size, color, anchor, weight: 900, ls: 2 });
    CK.life(g, t, out, .3, .3); CK.pop(g, t, x, y - size * .35, .35, .7);
    return g;
  };
  // стрелка мелом между иконками
  N7.arrow = (parent, x1, y, x2, { t, color = CH, w = 7, bend = 0 } = {}) => CK.arrow(parent, x1, y, x2, y, { t, color, w, bend, dur: .45, head: 26 });
  // галочка / крестик поверх иконки (Fluent)
  N7.mark = (parent, ok, cx, cy, size, { t } = {}) => N7.icon(parent, ok ? 'check_mark_button' : 'cross_mark', cx, cy, size, { t, dur: .35, float: false, shadow: false });
  // объект летит по дуге от (x0,y0) к (x1,y1) — для монеты в казну
  N7.fly = (el, x0, y0, x1, y1, { t, dur = .9, h = 160 } = {}) => fx.push(tt => {
    const u = M.p(tt, t, dur, 'inOutCubic');
    const x = M.lerp(x0, x1, u), y = M.lerp(y0, y1, u) - Math.sin(Math.PI * u) * h;
    el.setAttribute('transform', `translate(${M.f1(x - x0)},${M.f1(y - y0)})`);
  });
  // плоская карточка-ситуация одной ширины, подсветка оранжевым
  N7.card = (parent, x, y, w, h, str, { t, hiT = 1e9, size = 52 } = {}) => {
    const g = M.el('g', {}, parent);
    const box = M.el('rect', { x, y, width: w, height: h, rx: 26, fill: '#1b1c20', stroke: CH, 'stroke-width': 5 }, g);
    const lines = str.split('\n');
    lines.forEach((s, k) => N3.mont(g, s, { x: x + w / 2, y: y + h / 2 + size * .36 + (k - (lines.length - 1) / 2) * size * 1.15, size, color: CH, anchor: 'middle', weight: 900, ls: 2 }));
    CK.life(g, t, 1e9, .35); CK.pop(g, t, x + w / 2, y + h / 2, .45, .8);
    fx.push(tt => { const u = M.p(tt, hiT, .35); box.setAttribute('stroke', u > .5 ? OR : CH); box.setAttribute('fill', u > .5 ? '#2a1d10' : '#1b1c20');
      box.setAttribute('stroke-width', (5 + 4 * u).toFixed(1)); });
    return g;
  };
  // камера: лёгкий наезд, к концу — центр кадра (финальный кадр по центру)
  N7.cam = (world, t, dur, s0 = 1.0, s1 = 1.05, dx = 0, dy = 0) => {
    const c = M.cam([{ t: 0, x: 960, y: 540, s: s0 }, { t: dur, x: 960, y: 540, s: s1, d: dur, e: 'inOutSine' }], t, { drift: 3, driftS: .003 });
    world.setAttribute('transform', `translate(${M.f1(dx)},${M.f1(dy)}) ` + c.tf);   // dx/dy — доезд к центру в финале (layout_check)
  };
})();
