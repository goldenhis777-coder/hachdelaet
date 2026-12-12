/* Мини-движок моушн-графики с управляемым временем.
   Сцена (styles/*.html) задаёт window.SCENE = { init(B), render(t, B), keys?(B) }.
   B — массив стартов битов в секундах [b1..b6] + B.end (конец места). render(t) обязан быть
   чистой функцией времени: никакого requestAnimationFrame / CSS-анимаций — кадр t всегда одинаковый. */
(function () {
  const M = {};
  const NS = 'http://www.w3.org/2000/svg';
  M.NS = NS;
  M.clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  M.lerp = (a, b, u) => a + (b - a) * u;
  M.inv = (a, b, x) => M.clamp((x - a) / (b - a));

  // ---------- easing ----------
  const E = M.E = {
    lin: u => u,
    inCubic: u => u * u * u,
    outCubic: u => 1 - Math.pow(1 - u, 3),
    outQuart: u => 1 - Math.pow(1 - u, 4),
    outQuint: u => 1 - Math.pow(1 - u, 5),
    inOutCubic: u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2,
    inOutQuint: u => u < .5 ? 16 * Math.pow(u, 5) : 1 - Math.pow(-2 * u + 2, 5) / 2,
    outExpo: u => u >= 1 ? 1 : 1 - Math.pow(2, -10 * u),
    inExpo: u => u <= 0 ? 0 : Math.pow(2, 10 * u - 10),
    inOutExpo: u => u <= 0 ? 0 : u >= 1 ? 1 : u < .5 ? Math.pow(2, 20 * u - 10) / 2 : (2 - Math.pow(2, -20 * u + 10)) / 2,
    inOutSine: u => -(Math.cos(Math.PI * u) - 1) / 2,
    outBack: u => { const s = 1.9; return 1 + (s + 1) * Math.pow(u - 1, 3) + s * Math.pow(u - 1, 2); },
    outBackSoft: u => { const s = 1.2; return 1 + (s + 1) * Math.pow(u - 1, 3) + s * Math.pow(u - 1, 2); },
    outElastic: u => u <= 0 ? 0 : u >= 1 ? 1 : Math.pow(2, -10 * u) * Math.sin((u * 10 - .75) * (2 * Math.PI) / 3) + 1,
  };
  /** прогресс 0..1 участка [start, start+dur] с easing */
  M.p = (t, start, dur, ease = 'outCubic') => {
    const u = M.clamp((t - start) / Math.max(dur, 1e-6));
    return (typeof ease === 'function' ? ease : E[ease])(u);
  };
  /** появление и уход: 0 → 1 (in) … 1 → 0 (out) */
  M.inout = (t, a, din, b, dout, ei = 'outCubic', eo = 'inOutCubic') =>
    Math.min(M.p(t, a, din, ei), 1 - M.p(t, b, dout, eo));

  // ---------- детерминированный шум ----------
  M.rng = seed => { let a = (seed * 2654435761) >>> 0 || 1; return () => {
    a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
  const hash = (i, s) => { const r = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return r - Math.floor(r); };
  /** гладкий 1D-шум -1..1 (микродвижение, дрейф камеры) */
  M.noise = (x, seed = 0) => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
    return (M.lerp(hash(i, seed), hash(i + 1, seed), u)) * 2 - 1; };

  // ---------- SVG ----------
  M.el = (tag, attrs = {}, parent = null) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  M.set = (e, attrs) => { for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
  M.txt = (parent, str, attrs) => { const e = M.el('text', attrs, parent); e.textContent = str; return e; };
  /** «рисование» линии: u = 0 … 1 (stroke-dashoffset) */
  M.draw = (e, u) => {
    if (!e._len) { e._len = e.getTotalLength() + 2; e.style.strokeDasharray = e._len + ' ' + e._len; }
    e.style.strokeDashoffset = e._len * (1 - M.clamp(u));
    e.style.visibility = u <= 0 ? 'hidden' : 'visible';
  };
  M.op = (e, o) => { e.style.opacity = M.clamp(o); return e; };
  M.tf = (e, s) => { e.setAttribute('transform', s); return e; };
  const f1 = v => (Math.round(v * 10) / 10);
  M.f1 = f1;

  /** Catmull-Rom → кубические Безье, сглаженная кривая через точки */
  M.smooth = (pts, closed = false) => {
    if (pts.length < 2) return '';
    const P = closed ? [pts[pts.length - 1], ...pts, pts[0], pts[1]] : [pts[0], ...pts, pts[pts.length - 1]];
    let d = `M${f1(P[1][0])},${f1(P[1][1])}`;
    for (let i = 1; i < P.length - 2; i++) {
      const [p0, p1, p2, p3] = [P[i - 1], P[i], P[i + 1], P[i + 2]];
      const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
      const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
      d += `C${f1(c1[0])},${f1(c1[1])} ${f1(c2[0])},${f1(c2[1])} ${f1(p2[0])},${f1(p2[1])}`;
    }
    return d;
  };

  // ---------- «рисованные» фигуры (непрерывный путь — чтобы dashoffset рисовал их одним штрихом) ----------
  M.rough = {
    /** ломаная/многоугольник от руки: каждая сторона слегка выгнута, концы чуть «перелетают» */
    poly(pts, { closed = false, seed = 1, j = 1, bow = 1 } = {}) {
      const r = M.rng(seed), out = [];
      const P = closed ? [...pts, pts[0]] : pts;
      for (let i = 0; i < P.length; i++) {
        const [x, y] = P[i];
        out.push([x + (r() - .5) * 3 * j, y + (r() - .5) * 3 * j]);
        if (i < P.length - 1) { // промежуточная точка с прогибом
          const [x2, y2] = P[i + 1], L = Math.hypot(x2 - x, y2 - y), nx = -(y2 - y) / (L || 1), ny = (x2 - x) / (L || 1);
          const b = (r() - .5) * Math.min(L * .025, 7) * bow;
          out.push([(x + x2) / 2 + nx * b, (y + y2) / 2 + ny * b]);
        }
      }
      if (closed) { const a = out[0], b = out[1]; out.push([a[0] + (b[0] - a[0]) * .18 + (r() - .5) * 3, a[1] + (b[1] - a[1]) * .18 + (r() - .5) * 3]); }
      return polyD(out);
    },
    line(x1, y1, x2, y2, o = {}) { return M.rough.poly([[x1, y1], [x2, y2]], o); },
    rect(x, y, w, h, o = {}) { return M.rough.poly([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], { ...o, closed: true }); },
    /** эллипс/дуга от руки: a0..a1 в радианах, с лёгким нахлёстом */
    ellipse(cx, cy, rx, ry, { seed = 1, j = 1, a0 = -Math.PI / 2 - .3, a1 = null, n = 28 } = {}) {
      if (a1 === null) a1 = a0 + Math.PI * 2 + .45;
      const pts = [];
      for (let i = 0; i <= n; i++) {
        const a = M.lerp(a0, a1, i / n), w = 1 + M.noise(i * .45, seed) * .025 * j;
        pts.push([cx + Math.cos(a) * rx * w, cy + Math.sin(a) * ry * w]);
      }
      return M.smooth(pts);
    },
  };
  function polyD(pts) { // через квадратичные сегменты: угол остаётся острым на вершинах, но сторона — живая
    let d = `M${f1(pts[0][0])},${f1(pts[0][1])}`;
    for (let i = 1; i + 1 < pts.length; i += 2) d += `Q${f1(pts[i][0])},${f1(pts[i][1])} ${f1(pts[i + 1][0])},${f1(pts[i + 1][1])}`;
    if ((pts.length - 1) % 2) d += `L${f1(pts[pts.length - 1][0])},${f1(pts[pts.length - 1][1])}`;
    return d;
  }

  /** камера по ключам [{t, x, y, s, r?}] — между ключами inOutCubic (или ease ключа), на месте — дрейф */
  M.cam = (keys, t, { drift = 6, driftS = .006, seed = 3 } = {}) => {
    let k = keys[0], x = k.x, y = k.y, s = k.s, r = k.r || 0;
    for (let i = 1; i < keys.length; i++) {
      const a = keys[i - 1], b = keys[i], d = b.d || 1;
      if (t >= b.t) { x = b.x; y = b.y; s = b.s; r = b.r || 0; continue; }
      if (t > b.t - d) {
        const u = E[b.e || 'inOutCubic'](M.clamp((t - (b.t - d)) / d));
        // масштаб — в логарифме, чтобы зум шёл равномерно
        x = M.lerp(a.x, b.x, u); y = M.lerp(a.y, b.y, u); s = Math.exp(M.lerp(Math.log(a.s), Math.log(b.s), u));
        r = M.lerp(a.r || 0, b.r || 0, u);
      }
      break;
    }
    x += M.noise(t * .35, seed) * drift; y += M.noise(t * .3, seed + 7) * drift * .7;
    s *= 1 + M.noise(t * .25, seed + 13) * driftS;
    return { x, y, s, r, tf: `translate(960,540) rotate(${f1(r * 100) / 100}) scale(${s.toFixed(5)}) translate(${f1(-x)},${f1(-y)})` };
  };
  /** мировые → экранные координаты для камеры c */
  M.toScreen = (c, x, y) => [960 + (x - c.x) * c.s, 540 + (y - c.y) * c.s];

  /** Время внутри бита: события ставятся в «номинальных» секундах бита (как в черновом тайминге голоса),
      и растягиваются/сжимаются под реальную длину бита. T(i, s) → абсолютное время. */
  M.beatClock = (B, NOM) => (i, s) => {
    const len = (i + 1 < B.length ? B[i + 1] : B.end) - B[i];
    return B[i] + s * Math.min(1.25, len / NOM[i]);
  };

  /** Текст по буквам: каждая буква — свой <text> (для stagger). Возвращает {g, chars:[{el,x,w}], width} */
  M.letters = (parent, str, { x = 0, y = 0, size = 100, family = 'Mont', weight = 900, fill = '#fff', anchor = 'start', ls = 0, extra = {} } = {}) => {
    const g = M.el('g', {}, parent);
    const style = `font-family:${family};font-weight:${weight};font-size:${size}px;letter-spacing:${ls}px`;
    const meas = M.el('text', { x: 0, y: 0, style }, g); meas.textContent = str;
    const total = meas.getComputedTextLength();
    const xs = []; for (let i = 0; i < str.length; i++) xs.push(meas.getStartPositionOfChar(i).x);
    g.removeChild(meas);
    const x0 = anchor === 'middle' ? x - total / 2 : anchor === 'end' ? x - total : x;
    const chars = [];
    for (let i = 0; i < str.length; i++) {
      if (str[i] === ' ') continue;
      const w = (i + 1 < str.length ? xs[i + 1] : total) - xs[i];
      const e = M.el('text', { x: f1(x0 + xs[i]), y, style, fill, ...extra }, g); e.textContent = str[i];
      chars.push({ el: e, x: x0 + xs[i], w, i });
    }
    return { g, chars, width: total, x0 };
  };

  // ---------- загрузка и кадр ----------
  M.boot = async (cfg) => {
    const B = cfg.beats.slice(); B.end = cfg.end;
    M.B = B;
    const fams = ['900 100px Mont', '800 100px Mont', '700 100px Mont', '600 100px Mont', '500 100px Mont',
      '400 50px Inter', '500 50px Inter', '600 50px Inter', '700 50px Inter', '700 50px Hand', '500 50px Hand', '600 50px Osw', '400 50px Osw'];
    await Promise.all(fams.map(f => document.fonts.load(f, 'АБВабв123')));
    await document.fonts.ready;
    await SCENE.init(B);
    const keys = SCENE.keys ? SCENE.keys(B) : {
      k1: B[0] + .75 * (B[1] - B[0]), k2: B[1] + .7 * (B[2] - B[1]), k3: B[2] + .7 * (B[3] - B[2]),
      k4: B[3] + .7 * (B[4] - B[3]), k5: B[4] + .65 * (B[5] - B[4]), k6: B[5] + .6 * (B.end - B[5]) };
    return keys;
  };
  M.frame = (t) => {
    const g = document.getElementById('grain');
    if (g) { const r = M.rng(Math.floor(t * 30) + 11); g.style.transform = `translate(${Math.floor(r() * 64) - 32}px,${Math.floor(r() * 64) - 32}px)`; }
    SCENE.render(t, M.B);
    return true;
  };
  window.M = M;
})();
