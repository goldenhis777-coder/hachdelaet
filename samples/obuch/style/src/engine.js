/* Мини-движок стоп-кадров с управляемым временем (30 к/с).
   URL: V.html?s=<id сцены>&f=<кадр>. Кадр f — чистая функция: никаких таймеров/CSS-анимаций.
   Элемент анимируется атрибутом data-a="пресет старт длит easing [доп]; пресет …" (старт/длит — в кадрах). */
(function () {
  const Q = new URLSearchParams(location.search);
  const S = Q.get('s') || 'cifry';
  let F = parseFloat(Q.get('f') || '999');
  const OPK = new Set(['fade', 'out', 'pop', 'up', 'down', 'left', 'right', 'blurin', 'blurout', 'outdown', 'outup']);
  const BLK = new Set(['pop', 'up', 'left', 'right', 'blurin', 'blurout']);
  const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const E = {
    lin: u => u,
    inCubic: u => u * u * u,
    inQuad: u => u * u,
    outCubic: u => 1 - Math.pow(1 - u, 3),
    outQuart: u => 1 - Math.pow(1 - u, 4),
    outQuint: u => 1 - Math.pow(1 - u, 5),
    outExpo: u => u >= 1 ? 1 : 1 - Math.pow(2, -10 * u),
    inOutCubic: u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2,
    inOutQuint: u => u < .5 ? 16 * Math.pow(u, 5) : 1 - Math.pow(-2 * u + 2, 5) / 2,
    inOutSine: u => -(Math.cos(Math.PI * u) - 1) / 2,
    outBack: u => { const s = 1.4; return 1 + (s + 1) * Math.pow(u - 1, 3) + s * Math.pow(u - 1, 2); },
  };
  const P = (st, du, ea) => (E[ea] || E.outCubic)(cl((F - st) / Math.max(du, 1e-6)));
  const fmt = (v, dec, pre, suf) => {
    const s = v.toFixed(dec).split('.');
    s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
    return pre + s.join(',') + suf;
  };

  function apply(el) {
    if (el.dataset.f0 === undefined) el.dataset.f0 = el.style.filter || '';
    const specs = el.dataset.a.split(';').map(s => s.trim()).filter(Boolean).map(s => {
      const [k, st, du, ea, ...rest] = s.split(/\s+/);
      return { k, st: +st, du: +du, ea, rest };
    });
    let op = 1, tx = 0, ty = 0, sc = 1, scx = 1, scy = 1, blur = 0, rot = 0, clip = null, hasT = false;
    const byK = {};
    specs.forEach(sp => { (byK[sp.k] = byK[sp.k] || []).push(sp); });
    for (const k of Object.keys(byK).sort((a, b) => (a === 'unwipe') - (b === 'unwipe'))) {
      const list = byK[k];
      let sp = list[0];
      for (const x of list) if (F >= x.st) sp = x;
      const e = P(sp.st, sp.du, sp.ea), r = sp.rest.map(Number);
      const amt = isNaN(r[0]) ? null : r[0];
      switch (k) {
        case 'fade': op *= e; break;
        case 'out': op *= 1 - e * (1 - (amt ?? 0)); break;
        case 'pop': op *= cl(e * 1.6); sc *= (amt ?? .92) + (1 - (amt ?? .92)) * e; blur += 10 * (1 - e); hasT = true; break;
        case 'zoom': sc *= (amt ?? 1) + ((r[1] ?? 1.1) - (amt ?? 1)) * e; hasT = true; break;
        case 'up': op *= cl(e * 1.5); ty += (amt ?? 40) * (1 - e); blur += 6 * (1 - e); hasT = true; break;
        case 'down': op *= cl(e * 1.5); ty -= (amt ?? 40) * (1 - e); hasT = true; break;
        case 'left': op *= cl(e * 1.5); tx -= (amt ?? 60) * (1 - e); blur += 4 * (1 - e); hasT = true; break;
        case 'right': op *= cl(e * 1.5); tx += (amt ?? 60) * (1 - e); blur += 4 * (1 - e); hasT = true; break;
        case 'rot': rot += (amt ?? -4) * (1 - e); hasT = true; break;
        case 'blurin': op *= cl(e * 2); blur += (amt ?? 16) * (1 - e); break;
        // выходы и камера (видео-пробы): blurout — размытие+прозрачность, outdown/outup — уход вниз/вверх, unwipe — стирание справа налево
        case 'blurout': op *= 1 - e; blur += (amt ?? 12) * e; break;
        case 'outdown': op *= 1 - e; ty += (amt ?? 12) * e; hasT = true; break;
        case 'outup': op *= 1 - e; ty -= (amt ?? 12) * e; hasT = true; break;
        case 'drift': tx += (amt ?? 0) * e; ty += (r[1] ?? 0) * e; hasT = true; break;
        case 'unwipe': if (F >= sp.st) clip = `inset(-20% ${e * 112 - 8}% -20% -4%)`; break;
        case 'growx': scx *= e; hasT = true; break;
        case 'growy': scy *= e; hasT = true; break;
        case 'wipe': clip = `inset(-20% ${(1 - e) * 108 - 8}% -20% -4%)`; break;
        case 'wipeup': clip = `inset(${(1 - e) * 100}% -5% -5% -5%)`; break;
        case 'wipel': clip = `inset(-20% -2% -20% ${(1 - e) * 100}%)`; break;
        case 'draw': { // draw st du ease [from to]
          const from = r[0] ?? 0, to = r[1] ?? 1;
          const len = el.getTotalLength ? el.getTotalLength() + 2 : 1000;
          el.style.strokeDasharray = `${len} ${len}`;
          const u = F < list[0].st ? from : from + (to - from) * e;
          el.style.strokeDashoffset = len * (1 - u);
          if (el.dataset.dot) { // точка-«кончик» линии
            const dot = document.getElementById(el.dataset.dot);
            const pt = el.getPointAtLength(Math.max(0, Math.min(len - 2, (len - 2) * u)));
            dot.setAttribute('transform', `translate(${pt.x},${pt.y})`);
            dot.style.opacity = u > 0.002 && u < .999 ? 1 : (u >= .999 ? (el.dataset.keepdot ? 1 : 0) : 0);
          }
          break; }
        case 'count': { // count st du ease from to dec
          const v = r[0] + (r[1] - r[0]) * e;
          el.textContent = fmt(v, r[2] || 0, el.dataset.pre || '', el.dataset.suf || '');
          break; }
        case 'type': { const full = el.dataset.full || (el.dataset.full = el.textContent);
          const n = Math.round(full.length * cl((F - sp.st) / sp.du));
          el.innerHTML = full.slice(0, n) + (n < full.length && n > 0 ? '<span class="caret"></span>' : ''); break; }
        case 'mark': el.style.backgroundSize = `${e * 100}% 100%`; break;
        case 'ring': { const len = +el.dataset.len; const v = (amt ?? 1) * e; el.style.strokeDasharray = `${len}`; el.style.strokeDashoffset = len * (1 - v); break; }
        case 'svgfade': el.setAttribute('opacity', e); break;
      }
    }
    if (op !== 1 || specs.some(sp => OPK.has(sp.k))) el.style.opacity = op;
    const base = el.dataset.t || '';
    if (hasT) el.style.transform = `${base} translate(${tx}px,${ty}px) scale(${sc * scx},${sc * scy}) rotate(${rot}deg)`;
    const f0 = el.dataset.f0;
    if (blur > 0.05) el.style.filter = `blur(${blur.toFixed(2)}px) ${f0}`;
    else if (hasT || specs.some(sp => BLK.has(sp.k))) el.style.filter = f0;
    if (clip) { el.style.clipPath = clip; el.style.webkitClipPath = clip; }
  }

  const G = window.G = {
    F, S, E, P, cl, fmt,
    /** Ряд цены учебного примера: x 0..1, цена. Вход 100, стоп 95, цель 110. Детерминированный «шум». */
    series() {
      const K = [[0, 103.6], [.05, 104.3], [.10, 102.5], [.15, 103.3], [.21, 101.2], [.27, 99.0], [.31, 99.8], [.37, 97.6],
                 [.42, 98.5], [.47, 100.0], [.52, 101.7], [.575, 98.6], [.63, 102.6], [.68, 101.8], [.75, 105.9], [.80, 104.9],
                 [.87, 108.4], [.90, 107.7], [.94, 110.0]];
      const out = [];
      for (let i = 0; i < K.length - 1; i++) {
        const [x0, y0] = K[i], [x1, y1] = K[i + 1];
        const n = 5;
        for (let j = 0; j < n; j++) {
          const u = j / n, uu = u * u * (3 - 2 * u);
          const jit = (j === 0) ? 0 : Math.sin((i * 7 + j) * 2.31) * .2 + Math.sin((i * 3 + j) * 5.7) * .1;
          out.push([x0 + (x1 - x0) * u, y0 + (y1 - y0) * uu + jit]);
        }
      }
      out.push(K[K.length - 1]);
      return { pts: out, entryX: .47, endX: .94 };
    },
    /** путь по точкам (Catmull-Rom → Безье). X(x), Y(p) — функции масштаба. */
    pathD(pts, X, Y) {
      const p = pts.map(([x, y]) => [X(x), Y(y)]);
      let d = `M${p[0][0].toFixed(1)},${p[0][1].toFixed(1)}`;
      for (let i = 0; i < p.length - 1; i++) {
        const p0 = p[i - 1] || p[i], p1 = p[i], p2 = p[i + 1], p3 = p[i + 2] || p2, t = .18;
        d += ` C${(p1[0] + (p2[0] - p0[0]) * t).toFixed(1)},${(p1[1] + (p2[1] - p0[1]) * t).toFixed(1)} ${(p2[0] - (p3[0] - p1[0]) * t).toFixed(1)},${(p2[1] - (p3[1] - p1[1]) * t).toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)}`;
      }
      return d;
    },
    /** доля длины пути до точки x (для паузы прорисовки на входе) */
    fracAt(pathEl, xTarget) {
      const L = pathEl.getTotalLength(); let lo = 0, hi = L;
      for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (pathEl.getPointAtLength(m).x < xTarget) lo = m; else hi = m; }
      return lo / L;
    },
    /** заглушка ведущего; tint — цвет «ключевого» света студии */
    host(el, tint = '#ffb978', cool = '#7aa6ff') {
      const SIL = 'M960,240 C1046,240 1104,306 1104,404 C1104,478 1080,540 1042,580 C1036,600 1036,622 1044,642 C1078,672 1140,694 1236,716 C1380,748 1474,806 1524,884 C1560,944 1578,1012 1586,1080 L334,1080 C342,1012 360,944 396,884 C446,806 540,748 684,716 C780,694 842,672 876,642 C884,622 884,600 878,580 C840,540 816,478 816,404 C816,306 874,240 960,240 Z';
      el.classList.add('host');
      el.innerHTML = `
        <div class="soft" style="left:-180px;top:-160px;width:900px;height:700px;background:${tint};opacity:.20"></div>
        <div class="soft" style="right:-220px;top:80px;width:800px;height:800px;background:${cool};opacity:.13"></div>
        <div class="bokeh" style="left:180px;top:170px;width:120px;height:120px;background:${tint};opacity:.35"></div>
        <div class="bokeh" style="left:330px;top:360px;width:70px;height:70px;background:${tint};opacity:.30"></div>
        <div class="bokeh" style="left:1490px;top:150px;width:150px;height:150px;background:${cool};opacity:.28"></div>
        <div class="bokeh" style="left:1660px;top:420px;width:90px;height:90px;background:${cool};opacity:.22"></div>
        <div class="bokeh" style="left:1360px;top:300px;width:60px;height:60px;background:#fff;opacity:.10"></div>
        <div class="bokeh" style="left:250px;top:610px;width:180px;height:180px;background:${tint};opacity:.10"></div>
        <svg class="sil rim" viewBox="0 0 1920 1080" style="filter:blur(26px);opacity:.30"><path d="${SIL}" fill="${tint}" transform="translate(-14,-8)"/></svg>
        <svg class="sil" viewBox="0 0 1920 1080" style="filter:blur(9px)">
          <defs><linearGradient id="silg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#383b42"/><stop offset=".5" stop-color="#202226"/><stop offset="1" stop-color="#141518"/></linearGradient>
          <radialGradient id="silk" cx=".35" cy=".25" r=".5"><stop offset="0" stop-color="${tint}" stop-opacity=".16"/><stop offset="1" stop-color="${tint}" stop-opacity="0"/></radialGradient></defs>
          <path d="${SIL}" fill="url(#silg)"/><path d="${SIL}" fill="url(#silk)"/>
        </svg>
        <div class="grain"></div>
        <div class="vig"></div>
        <div class="ph">место ведущего</div>`;
    },
    run() {
      document.querySelectorAll('.scene').forEach(s => s.style.display = s.id === S ? 'block' : 'none');
      const root = document.getElementById(S);
      if (!root) { document.body.dataset.ready = '1'; return; }
      // сначала все шрифты: от них зависит раскладка, по которой меряются маркерные пометки
      Promise.all([...document.fonts].map(f => f.load().catch(() => null))).then(() => document.fonts.ready).then(() => {
        if (window.BUILD && BUILD[S]) BUILD[S](root);
        root.querySelectorAll('[data-a]').forEach(apply);
        if (window.POST && POST[S]) POST[S](root);
        const els = [...root.querySelectorAll('[data-a]')];
        /** видео: перейти к кадру f без перезагрузки страницы (кадр — чистая функция f) */
        G.seek = f => { F = f; G.F = f; els.forEach(apply); if (window.POST && POST[S]) POST[S](root); };
        requestAnimationFrame(() => { document.body.dataset.ready = '1'; });
      });
    }
  };
})();
