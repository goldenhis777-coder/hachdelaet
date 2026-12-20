// «Рынки» №8: столбики, планки и зачёркивания поверх N7 (3D-иконки Fluent). Камера статична (владелец 19.12: без зума).
(function () {
  const N8 = window.N8 = {};
  const { CH, OR } = CK;
  // столбик растёт от базы вверх
  N8.bar = (parent, x, yb, w, h, { t, dur = .7, color = OR, op = 1 } = {}) => {
    const r = M.el('rect', { x, y: yb, width: w, height: 0, rx: 14, fill: color, opacity: op }, parent);
    N7.fx.push(tt => { const u = M.p(tt, t, dur, 'outCubic'); r.setAttribute('y', (yb - h * u).toFixed(1)); r.setAttribute('height', (h * u).toFixed(1)); });
    return r;
  };
  // ровная линия (планка, зачёркивание) — рисуется слева направо
  N8.line = (parent, x1, y1, x2, y2, { t, dur = .35, color = OR, w = 10, dash = null } = {}) => {
    const l = M.el('line', { x1, y1, x2: x1, y2: y1, stroke: color, 'stroke-width': w, 'stroke-linecap': 'round' }, parent);
    if (dash) l.setAttribute('stroke-dasharray', dash);
    N7.fx.push(tt => { const u = M.p(tt, t, dur, 'outCubic'); l.setAttribute('x2', M.lerp(x1, x2, u).toFixed(1)); l.setAttribute('y2', M.lerp(y1, y2, u).toFixed(1)); M.op(l, tt >= t ? 1 : 0); });
    return l;
  };
  // крест поверх области
  N8.cross = (parent, cx, cy, r, { t, color = OR, w = 14 } = {}) => {
    N8.line(parent, cx - r, cy - r * .6, cx + r, cy + r * .6, { t, color, w });
    N8.line(parent, cx - r, cy + r * .6, cx + r, cy - r * .6, { t: t + .15, color, w });
  };
  // скрыть группу после момента out (плавно)
  N8.hide = (g, out, d = .3) => N7.fx.push(tt => M.op(g, 1 - M.p(tt, out, d)));
})();
