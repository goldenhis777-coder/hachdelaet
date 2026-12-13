/* MaksFX · премиум-подача, раунд 2: варианты 5–9 поверх тех же блоков KIT (kit.js).
   5 тёмный финтех · 6 маркер от руки · 7 изометрия · 8 бумажный коллаж · 9 полный 3D-мир (Blender)
   Скин = SK[N]: вход/выход/камера + bg(st) фон + post(st, блок) доводка + deco(st, el, t, вид) акценты
   (+ blocks{} — свои сцены блоков для 7 и 9). Данные и beats блоков — те же, что у вариантов 1–4. */
(function () {
  const { SK, E, R, fmt, u: U } = KIT;
  const { put, ent, ext, head, impact, counter, cl, hash, candles } = U;
  const svgNS = 'http://www.w3.org/2000/svg';
  const rectOf = (st, el, txt) => { let r = el.getBoundingClientRect(); if (txt) { const rg = document.createRange(); rg.selectNodeContents(el); const q = rg.getBoundingClientRect(); if (q.width > 0) r = q; } const c = st.root.getBoundingClientRect(); return { x: r.left - c.left, y: r.top - c.top, w: r.width, h: r.height }; };
  function overlay(st) { if (!st._ov) { st._ov = put(st, `<svg class="ovl" width="1920" height="1080" viewBox="0 0 1920 1080"></svg>`); } return st._ov; }
  function drawOn(st, path, t0, du = .45, ease = 'ioc') {      // штрих прорисовывается от t0
    const L = path.getTotalLength() + 2; path.style.strokeDasharray = `${L} ${L}`; path.style.strokeDashoffset = L;
    st.fx.push(t => { const u = R(t, t0, du, ease); path.style.strokeDashoffset = (L * (1 - u)).toFixed(1); path.style.opacity = u > 0 && t < st.exitAt ? 1 : (t >= st.exitAt ? Math.max(0, 1 - (t - st.exitAt) / .2) : 0); });
  }
  const P = (a) => a.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)}`).join(' ');
  // «рука»: эллипс с перехлёстом, подчёркивание, галочка, прямоугольник в два прохода
  function scribEllipse(cx, cy, rx, ry, seed) {
    const pts = [], n = 60, a0 = -2.2 + hash(seed) * .6;
    for (let i = 0; i <= n; i++) { const a = a0 + (i / n) * Math.PI * 2.18, k = 1 + (hash(seed + i * .37) - .5) * .05 + i / n * .06; pts.push([cx + Math.cos(a) * rx * k, cy + Math.sin(a) * ry * k]); }
    return P(pts);
  }
  function scribLine(x0, y, x1, seed, amp = 5) { const pts = []; for (let i = 0; i <= 24; i++) { const u = i / 24; pts.push([x0 + (x1 - x0) * u, y + Math.sin(u * 9 + seed) * amp * (.6 + .4 * hash(seed + i)) + u * 6]); } return P(pts); }
  function scribRect(x, y, w, h, seed) {
    const j = k => (hash(seed + k) - .5) * 10, pts = [[x + j(1), y + j(2)], [x + w + j(3), y + j(4)], [x + w + j(5), y + h + j(6)], [x + j(7), y + h + j(8)], [x + j(9) + 6, y + j(10) - 4], [x + 40, y + j(11)]];
    let d = `M${pts[0][0]},${pts[0][1]}`;
    for (let i = 1; i < pts.length; i++) { const [px, py] = pts[i - 1], [qx, qy] = pts[i]; d += ` Q${(px + qx) / 2 + j(20 + i)},${(py + qy) / 2 + j(30 + i)} ${qx},${qy}`; }
    return d;
  }
  const shade = (hex, f) => { const n = parseInt(hex.slice(1), 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255, m = v => Math.round(f < 1 ? v * f : v + (255 - v) * (f - 1)); return `rgb(${m(r)},${m(g)},${m(b)})`; };

  /* ================= 5. ТЁМНЫЙ ФИНТЕХ ================= */
  SK[5] = { name: 'ТЁМНЫЙ ФИНТЕХ', dark: true,
    enter: u => ({ o: cl(u * 1.8), y: 22 * (1 - u), wy: .15 + .85 * u, b: 6 * (1 - u) }), ein: 'oq', edur: .6,
    exit: u => ({ o: 1 - u, y: -14 * u, b: 8 * u }),
    cam: (t, d) => { const u = E.ios(cl(t / d)); return { s: 1 + .03 * u, x: 8 - 16 * u }; },
    bg(st) {
      st.bgl.innerHTML = `<div class="mesh"><i style="background:#00C2A8"></i><i style="background:#6D5EF6"></i><i style="background:#0EA5E9"></i><i style="background:#22C55E"></i></div><div class="lines5"></div>`;
      const bl = [...st.bgl.querySelectorAll('.mesh i')];
      const K = [[300, 200, .9, 1.3], [1500, 850, 1.1, .7], [1600, 150, .6, 1.7], [400, 900, 1.4, .9]];
      st.bgu = t => bl.forEach((b, i) => { const [x, y, fx, fy] = K[i]; b.style.transform = `translate(${x + Math.sin(t * fx + i) * 120 - 450}px,${y + Math.cos(t * fy + i * 2) * 90 - 450}px) scale(${1 + .12 * Math.sin(t * .9 + i)})`; });
    },
    post(st, type) {
      if (type === 'growth') st.cam.querySelectorAll('.bar rect').forEach((r, i) => { r.setAttribute('fill', i % 2 ? 'url(#g5t)' : 'url(#g5v)'); });
      st.defs.insertAdjacentHTML('beforeend', `<linearGradient id="g5t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2FE6CB"/><stop offset="1" stop-color="#0B6F63"/></linearGradient>
        <linearGradient id="g5v" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A69BFF"/><stop offset="1" stop-color="#3B31A8"/></linearGradient>`);
    },
    deco(st, el, t0, kind) {
      if (!el || kind === 'none') return;
      if (kind === 'circle' || kind === 'cross') {     // неоновое «дыхание» свечения
        const col = getComputedStyle(el).color;
        st.fx.push(t => { const u = R(t, t0, .5), p = u * (.75 + .25 * Math.sin((t - t0) * 6)); el.style.textShadow = u > 0 ? `0 0 ${(8 + 26 * p).toFixed(0)}px ${col}, 0 0 ${(2 + 6 * p).toFixed(0)}px ${col}` : ''; });
      } else if (kind === 'underline') {
        const r = rectOf(st, el, true), ln = put(st, `<i class="nl5" style="left:${r.x}px;top:${r.y + r.h + 4}px;width:${r.w}px"></i>`);
        st.A.on(ln, t => ({ sx: R(t, t0, .5, 'ioc'), o: t > st.exitAt ? 0 : 1 }));
      }
    } };

  /* ================= 6. МАРКЕР ОТ РУКИ ================= */
  SK[6] = { name: 'МАРКЕР ОТ РУКИ', dark: false,
    enter: u => ({ o: cl(u * 4), wx: u, rz: -.6 * (1 - u) }), ein: 'ioc', edur: .55,
    exit: u => ({ o: 1 - u, y: -12 * u }),
    cam: (t, d) => { const u = cl(t / d); return { s: 1 + .02 * u, x: -8 * u, rz: -.15 * u }; },
    bg(st) {
      st.bgl.innerHTML = `<div class="paper6"></div>`;
      st.defs.insertAdjacentHTML('beforeend', `<filter id="rough6" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="1" class="turb6"/><feDisplacementMap in="SourceGraphic" scale="5"/></filter>
        <pattern id="h6t" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(40)"><rect width="14" height="14" fill="#00C2A8" fill-opacity=".18"/><line x1="0" y1="0" x2="0" y2="14" stroke="#00957F" stroke-width="5"/></pattern>
        <pattern id="h6v" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(-40)"><rect width="14" height="14" fill="#6D5EF6" fill-opacity=".15"/><line x1="0" y1="0" x2="0" y2="14" stroke="#6D5EF6" stroke-width="5"/></pattern>`);
      const tb = st.defs.querySelector('.turb6');
      st.bgu = t => tb.setAttribute('seed', 1 + Math.floor(t * 8) % 4);      // «кипение» линии 8 раз в секунду
    },
    post(st, type) {
      const ov = overlay(st);
      st.cam.querySelectorAll('.pnl, .term, .tile').forEach((el, i) => {      // каждая плашка обводится маркером, когда появляется
        if (el.closest('.ovl')) return;
        const r = rectOf(st, el), t0 = (el._t0 ?? 0) + .05;
        const p = document.createElementNS(svgNS, 'path'); p.setAttribute('d', scribRect(r.x - 6, r.y - 6, r.w + 12, r.h + 12, i * 7 + 3));
        p.setAttribute('class', el.classList.contains('tile') ? 'mk6 thin' : 'mk6'); ov.appendChild(p); drawOn(st, p, t0, el.classList.contains('tile') ? .3 : .55);
      });
      st.cam.querySelectorAll('svg.chs, .ringw svg').forEach(s => s.style.filter = 'url(#rough6)');
      if (type === 'growth') st.cam.querySelectorAll('.bar rect').forEach((r, i) => { r.setAttribute('fill', i % 2 ? 'url(#h6t)' : 'url(#h6v)'); r.setAttribute('stroke', i % 2 ? '#00957F' : '#6D5EF6'); r.setAttribute('stroke-width', 4); });
      ov.style.filter = 'url(#rough6)';
    },
    deco(st, el, t0, kind) {
      if (!el || kind === 'none') return;
      const ov = overlay(st), r = rectOf(st, el, true), p = document.createElementNS(svgNS, 'path'), seed = r.x * .01 + r.y * .003;
      if (kind === 'circle') { p.setAttribute('d', scribEllipse(r.x + r.w / 2, r.y + r.h / 2, r.w / 2 + 34, r.h / 2 + 22, seed)); p.setAttribute('class', 'mk6 red'); }
      else if (kind === 'underline' || kind === 'cross') { p.setAttribute('d', scribLine(r.x - 6, r.y + r.h + 6, r.x + r.w + 10, seed)); p.setAttribute('class', kind === 'cross' ? 'mk6 red' : 'mk6 teal'); }
      else if (kind === 'check') { const x = r.x - 78, y = r.y + r.h / 2; p.setAttribute('d', `M${x},${y} Q${x + 10},${y + 14} ${x + 18},${y + 24} Q${x + 34},${y - 6} ${x + 52},${y - 30}`); p.setAttribute('class', 'mk6 teal'); }
      else return;
      ov.appendChild(p); drawOn(st, p, t0, kind === 'check' ? .25 : .45);
    } };

  /* ================= 8. БУМАЖНЫЙ КОЛЛАЖ ================= */
  const torn = (seed, n = 14, a = 1.1) => {      // рваный край: полигон в процентах
    const pts = [], side = (k, f) => { for (let i = 0; i <= n; i++) { const u = i / n, j = (hash(seed + k * 31 + i * 1.7) - .5) * a * 2; pts.push(f(u, j)); } };
    side(1, (u, j) => `${(u * 100).toFixed(1)}% ${(j + a).toFixed(2)}%`); side(2, (u, j) => `${(100 - a + j).toFixed(2)}% ${(u * 100).toFixed(1)}%`);
    side(3, (u, j) => `${(100 - u * 100).toFixed(1)}% ${(100 - a + j).toFixed(2)}%`); side(4, (u, j) => `${(j + a).toFixed(2)}% ${(100 - u * 100).toFixed(1)}%`);
    return `polygon(${pts.join(',')})`;
  };
  const NEWS = 'Биткоин снова у максимумов, трейдеры спорят о плече. Комиссия биржи съедает маленький счёт быстрее, чем кажется. Риск на сделку считают в процентах от депозита, а не в долларах. Серия минусов случается чаще, чем через раз. Пополнения растят счёт быстрее, чем удачные сделки. ';
  SK[8] = { name: 'БУМАЖНЫЙ КОЛЛАЖ', dark: false, tq: 12,
    enter: u => ({ o: u > .15 ? 1 : 0, y: -40 * (1 - u), rz: 4 * (1 - u), s: 1.06 - .06 * u }), ein: 'ob', edur: .5,
    exit: u => ({ o: u < .6 ? 1 : 0, y: 30 * u, rz: -3 * u }),
    cam: (t, d) => { const u = cl(t / d); return { s: 1 + .025 * u, x: -10 * u }; },
    pre(st, el) {        // подёргивание стоп-моушена: у каждого слоя своё, меняется 12 раз в секунду
      if (!el.parentElement || !el.parentElement.classList.contains('cam')) return '';
      const k = (el._jk ??= (st._jn = (st._jn || 0) + 1)), f = Math.floor((st.t || 0) * 12);
      return `translate(${((hash(k * 3.1 + f) - .5) * 2.4).toFixed(2)}px,${((hash(k * 5.7 + f) - .5) * 2.4).toFixed(2)}px) rotate(${((hash(k * 7.3 + f) - .5) * .5).toFixed(2)}deg) rotate(${((hash(k * 9.1) - .5) * 2.4).toFixed(2)}deg)`;
    },
    bg(st) {
      const col = (x, y, w, h, r, s) => `<div class="news8" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px;transform:rotate(${r}deg);clip-path:${torn(s, 10, 1.6)}"><b>РЫНКИ · ${['ДЕПОЗИТ', 'РИСК', 'КРИПТА'][s % 3]}</b>${(NEWS + NEWS + NEWS).slice(s * 13, s * 13 + Math.floor(w * h / 230))}</div>`;
      st.bgl.innerHTML = `<div class="kraft8"></div>${col(-40, 640, 380, 520, -4, 1)}${col(1640, 520, 360, 600, 3, 2)}${col(-60, -60, 300, 300, 2, 3)}`;
    },
    post(st, type) {
      st.cam.querySelectorAll('.pnl, .term, .tile, .chip, .okp, .stamp').forEach((el, i) => {
        el.classList.add('pp8');
        const pp = document.createElement('div'); pp.className = 'paper8'; pp.style.clipPath = torn(i * 11 + 5, el.classList.contains('pnl') ? 18 : 8, el.classList.contains('pnl') ? .7 : 2);
        el.insertBefore(pp, el.firstChild);
        el.dataset.f = 'drop-shadow(0 6px 5px rgba(60,40,20,.28)) drop-shadow(0 1px 1px rgba(60,40,20,.25))';
        if (el.classList.contains('pnl') && i % 2 === 0) el.insertAdjacentHTML('beforeend', `<i class="tape8" style="left:${30 + hash(i) * 60}%;transform:rotate(${(hash(i + 3) - .5) * 14}deg)"></i>`);
      });
      if (type === 'chart') {      // вырезка настоящего скрина TradingView слева, график чуть уменьшен к правому краю
        const w = st.cam.querySelector('.chw'); w.style.transformOrigin = '100% 50%'; w.dataset.t = 'scale(.82)';
        const c = put(st, `<div class="cut8 tv8" style="left:40px;top:290px;width:380px;height:600px;clip-path:${torn(77, 12, 1.6)}"></div>`);
        st.A.on(c, ent(st, .15, 0), ext(st));
        const cap = put(st, `<div class="capt8" style="left:60px;top:905px">так это выглядит в TradingView</div>`); st.A.on(cap, ent(st, .3, 0), ext(st));
      }
      if (type === 'list') {
        const c = put(st, `<div class="cut8 host8" style="left:1400px;top:250px;width:430px;height:640px;clip-path:${torn(91, 12, 1.6)}"></div>`);
        st.A.on(c, ent(st, .2, 0), ext(st));
        st.cam.querySelectorAll('.pnl').forEach(p => { p.style.left = '120px'; p.style.width = '1240px'; });
        st.cam.querySelectorAll('.li, .hl').forEach(p => { p.style.left = '170px'; p.style.width = '1150px'; });
        const lt = st.cam.querySelector('.lt'); if (lt) lt.style.left = '200px';
      }
    },
    deco(st, el, t0, kind) {       // жёлтый маркер-выделитель под ключевым
      if (!el || kind === 'none' || kind === 'check') return;
      const r = rectOf(st, el, true), red = kind === 'cross';
      const m = put(st, `<i class="hl8 ${red ? 'r' : ''}" style="left:${r.x - 12}px;top:${r.y + r.h * (kind === 'underline' || red ? .55 : .12)}px;width:${r.w + 24}px;height:${r.h * (kind === 'underline' || red ? .42 : .8)}px"></i>`);
      st.cam.insertBefore(m, st.cam.firstChild.nextSibling);
      st.A.on(m, t => ({ wx: R(t, t0, .3, 'oc'), o: t > st.exitAt ? 0 : 1 }));
    } };

  /* ================= 7. ИЗОМЕТРИЯ ================= */
  const C7 = { ground: '#2E3570', gold: '#FFC24A', teal: '#2FE6CB', red: '#FF5A5F', green: '#4ADE80', violet: '#8B7BFF', white: '#F4F6FA', yel: '#FFD60A', ink: '#141633' };
  function isoP(S, OX, OY) { return (x, y, z = 0) => [OX + (x - y) * S * .866, OY + (x + y) * S * .5 - z * S]; }
  function prism(Pf, pts, z0, z1, col, op = 1) {     // вертикальная призма над многоугольником pts (xy), видимые грани + верх
    let a2 = 0; for (let i = 0; i < pts.length; i++) { const [x0, y0] = pts[i], [x1, y1] = pts[(i + 1) % pts.length]; a2 += x0 * y1 - x1 * y0; }
    const sg = a2 > 0 ? 1 : -1, faces = [];
    for (let i = 0; i < pts.length; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[(i + 1) % pts.length], nx = (y1 - y0) * sg, ny = -(x1 - x0) * sg;
      if (nx + ny <= 1e-6) continue;
      const f = nx / (Math.abs(nx) + Math.abs(ny) + 1e-9) > .5 ? .62 : (ny / (Math.abs(nx) + Math.abs(ny) + 1e-9) > .5 ? .8 : .7);
      faces.push([(x0 + x1 + y0 + y1), `<path d="${P([Pf(x0, y0, z0), Pf(x1, y1, z0), Pf(x1, y1, z1), Pf(x0, y0, z1)])}Z" fill="${shade(col, f)}" fill-opacity="${op}"/>`]);
    }
    faces.sort((a, b) => a[0] - b[0]);
    return faces.map(f => f[1]).join('') + `<path d="${P(pts.map(([x, y]) => Pf(x, y, z1)))}Z" fill="${shade(col, 1.12)}" fill-opacity="${op}"/>`;
  }
  const boxI = (Pf, x, y, z, w, d, h, col, op) => prism(Pf, [[x, y], [x + w, y], [x + w, y + d], [x, y + d]], z, z + h, col, op);
  function cylI(Pf, S, x, y, z, r, h, col) {
    const [bx, by] = Pf(x, y, z), [tx, ty] = Pf(x, y, z + h), rx = r * S * 1.2247, ry = r * S * .7071;
    return `<path d="M${bx - rx},${by} A${rx},${ry} 0 0 0 ${bx + rx},${by} L${tx + rx},${ty} L${tx - rx},${ty} Z" fill="${shade(col, .72)}" stroke="${shade(col, .5)}" stroke-width="1.6"/><ellipse cx="${tx}" cy="${ty}" rx="${rx}" ry="${ry}" fill="${shade(col, 1.08)}" stroke="${shade(col, .8)}" stroke-width="1.5"/>`;
  }
  function person(x, y, col, pose = 0, s = 1) {          // плоский человечек: голова, тело, руки (pose 0 — стоит, 1 — руки вверх, -1 — сник)
    const arm = pose > 0 ? -34 : pose < 0 ? 26 : 10, slump = pose < 0 ? 14 : 0;
    return `<g transform="translate(${x},${y}) scale(${s})"><ellipse cx="0" cy="2" rx="22" ry="7" fill="#000" opacity=".25"/>
      <path d="M-9,0 L-7,-30 M9,0 L7,-30" stroke="${C7.ink}" stroke-width="7" stroke-linecap="round"/>
      <rect x="-15" y="${-66 + slump}" width="30" height="42" rx="13" fill="${col}"/>
      <path d="M-13,${-56 + slump} L-26,${-56 + arm + slump} M13,${-56 + slump} L26,${-56 + arm + slump}" stroke="${col}" stroke-width="8" stroke-linecap="round"/>
      <circle cx="0" cy="${-80 + slump * 1.3}" r="14" fill="#F3C9A8"/><path d="M-14,${-84 + slump * 1.3} Q0,${-100 + slump * 1.3} 14,${-84 + slump * 1.3}" fill="${C7.ink}"/></g>`;
  }
  function svgLayer(st, z = 0) { const s = put(st, `<svg class="iso7" width="1920" height="1080" viewBox="0 0 1920 1080"></svg>`); return s; }
  const ease = (t, a, d, e = 'oc') => R(t, a, d, e);

  SK[7] = { name: 'ИЗОМЕТРИЯ', dark: true,
    enter: u => ({ o: cl(u * 2.5), y: 26 * (1 - u), s: .9 + .1 * u }), ein: 'ob', edur: .5,
    exit: u => ({ o: 1 - u, y: 20 * u }),
    cam: (t, d) => { const u = E.ios(cl(t / d)); return { s: 1 + .03 * u, y: -6 * u }; },
    bg(st) {
      const stars = Array.from({ length: 40 }, (_, i) => `<i style="left:${hash(i) * 1920}px;top:${hash(i + 50) * 700}px;opacity:${.25 + hash(i + 9) * .5};transform:scale(${.5 + hash(i + 3)})"></i>`).join('');
      st.bgl.innerHTML = `<div class="sky7"></div><div class="stars7">${stars}</div><div class="hill7" style="left:-200px;top:760px;width:1100px;height:700px;background:#232A5C"></div><div class="hill7" style="left:900px;top:820px;width:1300px;height:700px;background:#1E2452"></div>`;
    },
    blocks: {} };
  const B7 = SK[7].blocks;
  const ent7 = (st, t0) => ent(st, t0, 0, .5);

  B7.compare = (st, d, bt) => {
    const sfx = [], A = st.A, S = 100, Pf = isoP(S, 960, 690);
    head(st, d, 0);
    const svg = svgLayer(st); st.cam.insertBefore(svg, st.cam.children[2] || null);
    const sides = [[d.a, -2.2, 2.2], [d.b, 2.2, -2.2]];
    const lab = sides.map(([sd, x, y], i) => {
      const [sx] = Pf(x, y, 0), red = sd.end <= 0;
      const g = put(st, `<div class="cmp7" style="left:${sx - 330}px;top:222px;width:660px"><div class="nm">${sd.name} · риск <b class="r">${sd.risk}</b></div><div class="num tnum"><span class="cnt">100 $</span></div>
        <div class="mks">${Array.from({ length: d.n }, () => `<i class="mk">${sd.loss}</i>`).join('')}</div></div>`);
      A.on(g, ent7(st, .1 + i * .1), ext(st));
      g.querySelectorAll('.mk').forEach((m, j) => A.on(m, t => { const u = ease(t, bt.m + j * bt.mstep, .3, 'ob'); return { o: cl(u * 3), s: .3 + .7 * u }; }));
      counter(st, g.querySelector('.cnt'), bt.cnt + (i ? .1 : 0), bt.cntd, d.start, sd.end, 0, ' $', 'oq');
      if (red) st.fx.push(t => g.querySelector('.cnt').style.color = t > bt.cnt + .1 + bt.cntd ? 'var(--red)' : '');
      const res = put(st, `<div class="res7 ${red ? 'mut' : ''}" style="left:${sx - 400}px;width:800px">${sd.res}</div>`); A.on(res, ent7(st, bt.res + i * .25), ext(st));
      return { sx, red };
    });
    const lossAt = (i, k) => {           // когда монета k (снизу) стопки i улетает
      if (i === 1) { const j = Math.floor((9 - k) / 2); return j < d.n ? bt.m + j * bt.mstep + .06 + ((9 - k) % 2) * .05 : 1e9; }
      return k === 9 ? bt.m + (d.n - 1) * bt.mstep + .06 : 1e9;
    };
    st.fx.push(t => {
      let s = '';
      sides.forEach(([sd, x, y], i) => {
        const pu = ease(t, .1 + i * .1, .5, 'ob');
        s += boxI(Pf, x - 1.3, y - 1.3, -.35 * (1 - pu) - .3, 2.6, 2.6, .3, '#3B4489');
        for (let k = 0; k < 10; k++) {
          const tl = lossAt(i, k), u = (t - tl) / .7, du = ease(t, .25 + k * .035 + i * .1, .3, 'ob');
          if (u > 1) continue;
          if (u > 0) { const dir = i ? 1 : -1; s += `<g opacity="${(1 - u * u).toFixed(3)}">${cylI(Pf, S, x + dir * 1.6 * u, y - dir * 1.6 * u, k * .13 + 1.8 * Math.sin(Math.PI * Math.min(1, u)) - 2.5 * u * u, .6, .13, C7.gold)}</g>`; continue; }
          if (du <= 0) continue;
          s += cylI(Pf, S, x, y, k * .13 + (1 - du) * 1.5, .6, .13, C7.gold);
        }
        const [px, py] = Pf(x + 1.0, y + 1.0, 0); const broke = i === 1 && t > bt.cnt + .1 + bt.cntd;
        s += person(px + (i ? 60 : -60), py + 10, i ? '#FF8A5B' : C7.teal, broke ? -1 : (i === 0 && t > bt.res ? 1 : 0), 1.1);
      });
      svg.innerHTML = s;
    });
    A.on(svg, t => ({ o: t > st.exitAt ? 1 - cl((t - st.exitAt) / .3) : 1 }));
    if (d.stamp) {
      const sp = put(st, `<div class="stamp" style="left:960px;top:560px">${d.stamp}</div>`); sp.dataset.t = 'translate(-50%,-50%) rotate(-9deg)';
      A.on(sp, t => { const u = ease(t, bt.stamp, .32, 'oq'); return t < bt.stamp ? { o: 0 } : { o: cl(u * 3), s: 2.1 - 1.1 * u }; }, ext(st));
      impact(st, 960, 560, bt.stamp + .2, '#FF5A5F', 20); sfx.push([bt.stamp + .2, 'thud', -3, 0, .9]);
    }
    for (let j = 0; j < d.n; j++) sfx.push([bt.m + j * bt.mstep, 'click', -4], [bt.m + j * bt.mstep + .06, 'tick', -8, .4]);
    sfx.push([.1, 'pik', -8], [bt.cnt + .1 + bt.cntd, 'thud', -4, .3, .8], [bt.res, 'pik', -7]);
    return { sfx, strong: bt.stamp + .8 };
  };

  B7.bignum = (st, d, bt) => {
    const sfx = [], A = st.A, S = 92, Pf = isoP(S, 1290, 900);
    head(st, d, 0);
    const svg = svgLayer(st);
    const nm = put(st, `<div class="big7 tnum" style="left:120px;top:340px;width:820px">0 %</div>`); A.on(nm, ent7(st, .2), ext(st));
    counter(st, nm, bt.cnt, bt.cntd, 0, d.value, d.dec, d.suf, 'ioc');
    const cap = put(st, `<div class="cap7" style="left:130px;top:560px;width:800px">${d.cap}</div>`); A.on(cap, ent7(st, bt.cap), ext(st));
    st.fx.push(t => {
      const v = E.ioc(cl((t - bt.cnt) / bt.cntd)) * d.value / 100, pu = ease(t, .05, .5, 'ob'), H = 5.2;
      let s = boxI(Pf, -2.3, -2.3, -.4 - .5 * (1 - pu), 4.6, 4.6, .4, '#3B4489');
      // резервуар: задняя стенка, жидкость, передняя стеклянная стенка
      const [bx, by] = Pf(0, 0, 0), [tx, ty] = Pf(0, 0, H), rx = 1.7 * S * 1.2247, ry = 1.7 * S * .7071, [lx, ly] = Pf(0, 0, H * v);
      s += `<ellipse cx="${bx}" cy="${by}" rx="${rx}" ry="${ry}" fill="#1B2050"/>`;
      if (v > .002) s += `<path d="M${bx - rx},${by} A${rx},${ry} 0 0 0 ${bx + rx},${by} L${lx + rx},${ly} L${lx - rx},${ly} Z" fill="${shade(C7.red, .8)}"/><ellipse cx="${lx}" cy="${ly}" rx="${rx}" ry="${ry}" fill="${shade(C7.red, 1.15)}"/>`;
      for (let k = 1; k < 10; k++) { const [gx, gy] = Pf(0, 0, H * k / 10); s += `<path d="M${gx + rx * .98},${gy + 4} q-14,6 -28,8" stroke="#fff" stroke-opacity=".35" stroke-width="3" fill="none"/>`; }
      s += `<path d="M${bx - rx},${by} L${tx - rx},${ty} M${bx + rx},${by} L${tx + rx},${ty}" stroke="${C7.white}" stroke-opacity=".7" stroke-width="4"/><ellipse cx="${tx}" cy="${ty}" rx="${rx}" ry="${ry}" fill="#fff" fill-opacity=".06" stroke="${C7.white}" stroke-opacity=".8" stroke-width="4"/>`;
      s += `<path d="M${bx - rx + 30},${by - 40} L${tx - rx + 30},${ty + 10}" stroke="#fff" stroke-opacity=".25" stroke-width="16" stroke-linecap="round"/>`;
      const [px, py] = Pf(2.2, -0.2, 0); s += person(px + 40, py, C7.teal, t > bt.cnt + bt.cntd ? 1 : 0, 1.2);
      svg.innerHTML = s;
    });
    A.on(svg, t => ({ o: t > st.exitAt ? 1 - cl((t - st.exitAt) / .3) : 1 }));
    impact(st, 1290, 900 - 5.2 * 92 * .976, bt.cnt + bt.cntd, '#FF5A5F', 14);
    sfx.push([.05, 'pik', -8], [bt.cnt, 'whoosh', -14], [bt.cnt + bt.cntd, 'pik', -4, 0, 1.1], [bt.cap, 'click', -4]);
    return { sfx, strong: bt.cnt + bt.cntd + .5 };
  };

  function brick(st, x, y, w, h, col, html, dep = 30, cls = '') {     // кирпич в изометрии: фасад + верх + бок; надпись — на фасаде
    const dx = dep * .866, dy = dep * .5;
    return put(st, `<div class="brk7 ${cls}" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px"><svg width="${w + dx + 4}" height="${h + dy + 4}" style="position:absolute;left:0;top:${-dy}px;overflow:visible">
      <path d="M0,${dy} L${dx},0 L${w + dx},0 L${w},${dy}Z" fill="${shade(col, 1.15)}"/><path d="M${w},${dy} L${w + dx},0 L${w + dx},${h} L${w},${h + dy}Z" fill="${shade(col, .62)}"/>
      <rect x="0" y="${dy}" width="${w}" height="${h}" fill="${col}"/></svg><div class="fx7" style="height:${h}px;top:0">${html}</div></div>`);
  }
  B7.formula = (st, d, bt) => {
    const sfx = [], A = st.A;
    head(st, d, 0);
    // меряем надписи, потом строим кирпичи
    const meas = put(st, `<div class="frow7m">${d.parts.map(p => `<span>${p.op || p.t}</span>`).join('')}</div>`);
    const ws = [...meas.children].map(e => e.getBoundingClientRect().width); meas.remove();
    const gap = 20, tw = d.parts.reduce((a, p, i) => a + (p.op ? 60 : ws[i] + 56) + gap, -gap);
    let x = 960 - tw / 2 - 12;
    d.parts.forEach((p, i) => {
      const t = bt.f0 + i * bt.fstep;
      if (p.op) { const o = put(st, `<div class="op7" style="left:${x}px;top:300px;width:60px">${p.op}</div>`); A.on(o, ent7(st, t), ext(st)); x += 60 + gap; return; }
      const w = ws[i] + 56, b = brick(st, x, 290, w, 90, p.c === 'red' ? C7.red : '#3E4A9E', `<span>${p.t}</span>`);
      A.on(b, t2 => { const u = ease(t2, t, .5, 'ob'); return t2 >= st.exitAt ? null : { o: cl(u * 4), y: -160 * (1 - u) }; }, ext(st)); x += w + gap;
      sfx.push([t + .25, 'tick', -6]);
    });
    // пример: числа на кирпичах пониже
    const seq = d.example, mw = put(st, `<div class="frow7m big">${seq.map(([tx]) => `<span>${tx}</span>`).join('')}</div>`);
    const ws2 = [...mw.children].map(e => e.getBoundingClientRect().width); mw.remove();
    const tw2 = seq.reduce((a, [tx], i) => a + (tx.length <= 1 ? 70 : ws2[i] + 50) + gap, -gap); x = 960 - tw2 / 2 - 12;
    let k = 0;
    seq.forEach(([tx, pi, c], j) => {
      const op = tx.length <= 1, t = bt.x0 + (op ? k : k++) * bt.xstep - (op ? .06 : 0), res = c && c.includes('res');
      if (op) { const o = put(st, `<div class="op7 big" style="left:${x}px;top:468px;width:70px">${tx}</div>`); A.on(o, ent7(st, t), ext(st)); x += 70 + gap; return; }
      const w = ws2[j] + 50, b = brick(st, x, 455, w, 116, res ? C7.violet : (c === 'red' ? C7.red : C7.white), `<span class="${res || c === 'red' ? 'w' : 'd'}">${tx}</span>`, 36, 'big');
      A.on(b, t2 => { const u = ease(t2, t, .5, 'ob'); return t2 >= st.exitAt ? null : { o: cl(u * 4), y: -160 * (1 - u) }; }, ext(st)); x += w + gap;
      sfx.push([t + .25, res ? 'pik' : 'tick', res ? -4 : -6]);
      if (res) impact(st, x - w / 2 - gap, 510, t + .4, C7.violet, 12);
    });
    if (d.term) {
      const tc = brick(st, 400, 690, 1120, 190, C7.white, `<div class="term7"><div class="tt">ТЕРМИН</div><div class="tw"><b>${d.term.w}</b> — ${d.term.d}</div></div>`, 40, 'term');
      A.on(tc, t2 => { const u = ease(t2, bt.term, .55, 'ob'); return t2 >= st.exitAt ? null : { o: cl(u * 4), y: 120 * (1 - u) }; }, ext(st)); sfx.push([bt.term, 'click', 0]);
      const pp = put(st, `<svg class="iso7" width="1920" height="1080"></svg>`); st.fx.push(t => { const u = ease(t, bt.term + .3, .4, 'ob'); pp.innerHTML = u > 0 && t < st.exitAt ? person(1590, 880, C7.teal, 1, 1.1 * u) : ''; });
    }
    return { sfx, strong: bt.term + .7 };
  };

  B7.chart = (st, d, bt) => {        // график как постройка: свечи-башни уходят вправо-вверх вдоль оси −y, у задней стены — сетка цен
    const sfx = [], A = st.A, S = 62, Pf = isoP(S, 500, 1000);
    const cs = candles(d), N = cs.length, a = .3, Z = p => 5.6 * (p - d.lo) / (d.hi - d.lo), ie = d.entryI, U = i => .5 + i * a, UE = U(N) + .4;
    const bx = (u0, u1, x0, x1, z, h, col, op) => boxI(Pf, x0, -u1, z, x1 - x0, u1 - u0, h, col, op);
    const hd = put(st, `<div class="hd"><span class="kick">${d.label}</span><span class="ex">${d.ex}</span></div>`); A.on(hd, ent7(st, 0), ext(st));
    const svg = svgLayer(st);
    d.grid.forEach(p => { const [sx, sy] = Pf(-.9, 0, Z(p)); const e = put(st, `<div class="gl7" style="left:${sx - 168}px;top:${sy - 20}px">${fmt(p)}</div>`); A.on(e, ent7(st, .1), ext(st)); });
    const reveal = t => (ie + 1) * R(t, bt.draw, bt.drawd, 'ioc') + (N - ie - 1) * R(t, bt.run, bt.rund, 'ioc');
    const hitT = bt.run + bt.rund, ue = U(ie);
    st.fx.push(t => {
      const pu = ease(t, 0, .5, 'ob');
      let s = `<path d="${P([Pf(-.9, 0, 0), Pf(-.9, -UE, 0), Pf(-.9, -UE, 6.2), Pf(-.9, 0, 6.2)])}Z" fill="#262C62" fill-opacity=".9"/>`;
      for (const p of d.grid) s += `<path d="${P([Pf(-.9, 0, Z(p)), Pf(-.9, -UE, Z(p))])}" stroke="#4C569F" stroke-width="2.5"/>`;
      s += bx(0, UE, -.9, .9, -.4 - .6 * (1 - pu), .4, '#3B4489');
      const z = R(t, bt.zone, .5, 'ioc');
      if (z > 0) s += bx(ue, UE, -.55, .55, Z(d.entry) - (Z(d.entry) - Z(d.stop)) * z, (Z(d.entry) - Z(d.stop)) * z, C7.red, .4);
      const n = reveal(t);
      for (let i = N - 1; i >= 0; i--) {
        const c = cs[i], u = cl(n - i); if (u <= 0) continue;
        const col = c.c >= c.o ? C7.green : C7.red, e = E.ob(u), z0 = Z(Math.min(c.o, c.c)), h = Math.max(.06, Math.abs(Z(c.c) - Z(c.o)));
        s += boxI(Pf, -.02, -U(i) - .02, Z(c.lo), .04, .04, Math.max(.01, (Z(c.hi) - Z(c.lo)) * e), shade(col, .7));
        s += boxI(Pf, -.09, -U(i) - .09, z0 + (1 - e) * h * .5, .18, .18, h * e, col);
      }
      for (const [p, bk, col] of [[d.stop, 'stop', C7.red], [d.entry, 'entry', C7.white], [d.target, 'target', C7.green]]) {
        const e = R(t, bt[bk], .5, 'ioc'); if (e > 0) s += bx(ue, ue + (UE - ue) * e, -.55, .55, Z(p) - .03, .06, col, .95);
      }
      if (z > 0) s += bx(ue, UE, -.55, .55, Z(d.entry), (Z(d.target) - Z(d.entry)) * z, C7.green, .16);
      const hu = ease(t, hitT, .4, 'ob');
      if (hu > 0) { const [fx, fy] = Pf(0, -U(N - 1), Z(cs[N - 1].hi) + .05); s += person(fx, fy, C7.teal, 1, 1.05 * hu) + `<path d="M${fx + 30},${fy - 8} l0,${-110 * hu}" stroke="#fff" stroke-width="5"/><path d="M${fx + 30},${fy - 8 - 110 * hu} l56,17 l-56,17z" fill="${C7.green}"/>`; }
      svg.innerHTML = s;
    });
    A.on(svg, t => ({ o: t > st.exitAt ? 1 - cl((t - st.exitAt) / .3) : 1 }));
    const chip = (cls, txt, p, bk) => { const [sx, sy] = Pf(.55, -UE, Z(p)); const c = put(st, `<div class="chip ${cls}" style="left:${sx + 26}px;top:${sy - 26}px">${txt}</div>`); A.on(c, ent7(st, bt[bk] + .15), ext(st)); return c; };
    chip('g', `ЦЕЛЬ ${fmt(d.target)} · ${d.tgtTxt}`, d.target, 'target'); chip('n', `ВХОД ${fmt(d.entry)}`, d.entry, 'entry'); chip('r', `СТОП ${fmt(d.stop)} · ${d.stopTxt}`, d.stop, 'stop');
    const [hx, hy] = Pf(0, -U(N - 1), Z(cs[N - 1].hi));
    const ok = put(st, `<div class="okp" style="left:${hx - 420}px;top:${hy - 110}px">ЦЕЛЬ ВЗЯТА</div>`); A.on(ok, t => { const u = ease(t, hitT, .35, 'ob'); return t < hitT ? { o: 0 } : { o: cl(u * 3), s: .4 + .6 * u }; }, ext(st));
    impact(st, hx, hy - 40, hitT, C7.green, 16);
    sfx.push([.05, 'pik', -8], [bt.draw, 'whoosh', -16], [bt.entry, 'click', -2], [bt.stop, 'click', -2, .2], [bt.target, 'click', -2, -.2], [bt.zone, 'whoosh', -18], [hitT, 'pik', -4, 0, 1.15]);
    return { sfx, strong: hitT + .35 };
  };

  B7.list = (st, d, bt) => {
    const sfx = [], A = st.A, n = d.items.length, top = 300, rowH = 128;
    head(st, { kick: d.kick, ex: d.ex }, 0);
    const lt = put(st, `<div class="lt" style="left:150px;top:${top - 110}px">${d.title}</div>`); A.on(lt, ent7(st, .05), ext(st));
    const svg = svgLayer(st);
    const its = d.items.map((tx, i) => { const t = bt.i0 + i * bt.istep, el = put(st, `<div class="li7" style="left:330px;top:${top + i * rowH}px"><span class="lx">${tx}</span></div>`); A.on(el, ent7(st, t), ext(st)); sfx.push([t, 'click', -3]); return t; });
    st.fx.push(t => {
      let s = '';
      its.forEach((ti, i) => {        // плитка с номером падает на место
        const u = ease(t, ti - .05, .45, 'ob'); if (u <= 0) return;
        const x = 160, y = top + i * rowH + 10 - 140 * (1 - u), w = 120, h = 74, dx = 34, dy = 20, col = i === its.filter(q => t >= q).length - 1 ? C7.yel : '#4A56B0';
        s += `<path d="M${x},${y + dy} L${x + dx},${y} L${x + w + dx},${y} L${x + w},${y + dy}Z" fill="${shade(col, 1.15)}"/><path d="M${x + w},${y + dy} L${x + w + dx},${y} L${x + w + dx},${y + h - dy} L${x + w},${y + h}Z" fill="${shade(col, .6)}"/>
          <rect x="${x}" y="${y + dy}" width="${w}" height="${h - dy}" fill="${col}"/><text x="${x + w / 2}" y="${y + dy + 44}" text-anchor="middle" class="n7 ${col === C7.yel ? 'd' : ''}">${i + 1}</text>`;
      });
      // человечек прыгает на последнюю появившуюся плитку
      let cur = -1; its.forEach((ti, i) => { if (t >= ti) cur = i; });
      if (cur >= 0) { const hop = Math.sin(Math.PI * cl((t - its[cur]) / .35)) * 50, y = top + cur * rowH + 22 - hop; s += person(132, y, C7.teal, t - its[cur] < .35 ? 1 : 0, .8); }
      svg.innerHTML = s;
      st.cam.querySelectorAll('.li7').forEach((e, i) => e.classList.toggle('on', i === cur));
    });
    A.on(svg, t => ({ o: t > st.exitAt ? 1 - cl((t - st.exitAt) / .3) : 1 }));
    return { sfx, strong: bt.i0 + (n - 1) * bt.istep + .6 };
  };

  B7.growth = (st, d, bt) => {       // столбики уходят вправо-вверх: рост виден и по высоте, и по «дороге»
    const sfx = [], A = st.A, M = d.months, S = 74, Pf = isoP(S, 560, 1000);
    const tot = [], base = []; let c = d.start; for (let m = 0; m <= M; m++) { tot.push(c); base.push(c - d.add * m); c = c * (1 + d.r) + d.add; }
    const solo = d.start * Math.pow(1 + d.r, M), a = .62, H = v => 6.6 * v / d.max, U = m => .7 + m * a, UE = U(M) + .7;
    head(st, d, 0);
    const svg = svgLayer(st);
    st.fx.push(t => {
      const pu = ease(t, 0, .5, 'ob');
      let s = boxI(Pf, -.8, -UE, -.35 - .5 * (1 - pu), 1.6, UE, .35, '#3B4489');
      const so = R(t, bt.lab + .2, .5, 'ioc');
      if (so > 0) s += boxI(Pf, -.75, -UE * so, H(solo) - .02, .06, UE * so, .04, C7.white, .9);
      for (let m = M; m >= 0; m--) {
        const u = R(t, bt.cols + m * bt.step, .5, 'ob'); if (u <= 0) continue;
        s += boxI(Pf, -.2, -U(m) - .2, 0, .4, .4, H(base[m]) * u, C7.teal) + boxI(Pf, -.2, -U(m) - .2, H(base[m]) * u, .4, .4, (H(tot[m]) - H(base[m])) * u, C7.violet);
      }
      const hu = R(t, bt.lab, .4, 'ob');
      if (hu > 0) { const [px, py] = Pf(0, -U(M), H(tot[M])); s += person(px, py + 8, C7.yel, 1, hu); }
      svg.innerHTML = s;
    });
    A.on(svg, t => ({ o: t > st.exitAt ? 1 - cl((t - st.exitAt) / .3) : 1 }));
    const [lx, ly] = Pf(0, -U(M), H(tot[M]));
    const lab = put(st, `<div class="glab" style="left:${lx + 60}px;top:${ly - 40}px;width:440px;text-align:left;color:#A99CFF">≈ ${fmt(Math.round(tot[M] / 5) * 5)} $</div>`); A.on(lab, ent7(st, bt.lab), ext(st));
    const [sx, sy] = Pf(-.75, 0, H(solo));
    const sl = put(st, `<div class="slab2" style="left:${sx - 470}px;top:${sy - 30}px">без пополнений ≈ ${fmt(Math.round(solo / 5) * 5)} $</div>`); A.on(sl, ent7(st, bt.lab + .25), ext(st));
    const lg = put(st, `<div class="leg"><span><i style="background:${C7.teal}"></i>${d.legA}</span><span><i style="background:${C7.violet}"></i>${d.legB}</span></div>`); A.on(lg, ent7(st, bt.leg), ext(st));
    for (const m of [0, 6, 12]) { const [mx, my] = Pf(.8, -U(m), 0); const e = put(st, `<div class="mlab" style="left:${mx - 60}px;top:${my + 10}px">${m} мес</div>`); A.on(e, ent7(st, .2), ext(st)); }
    impact(st, lx, ly - 40, bt.lab, C7.yel, 14);
    sfx.push([.05, 'pik', -8], [bt.cols, 'whoosh', -16], [bt.lab, 'pik', -4, .3, 1.1], [bt.leg, 'click', -4]);
    return { sfx, strong: bt.lab + .7 };
  };

  /* ================= 9. ПОЛНЫЙ 3D-МИР (кадры Blender + надписи по якорям сцены) ================= */
  function seq(st, name, fps = 15) {
    const W = window.W3D && W3D[name]; if (!W) throw new Error('нет кадров w3d/' + name);
    const n = W.n;
    st.bgl.innerHTML = `<div class="seq9">${Array.from({ length: n }, (_, f) => `<img src="w3d/${name}/f_${String(f).padStart(3, '0')}.jpg" style="display:none">`).join('')}</div><div class="seqv9"></div>`;
    const ims = [...st.bgl.querySelectorAll('.seq9 img')]; let last = -1;
    const fi = t => Math.max(0, Math.min(n - 1, Math.round(t * fps)));
    st.fx.unshift(t => { const f = fi(t); if (f !== last) { if (last >= 0) ims[last].style.display = 'none'; ims[f].style.display = 'block'; last = f; } });
    return (k, t) => W.frames[fi(t)][k];
  }
  const at9 = (st, el, an, k, dx = 0, dy = 0, ax = .5, ay = 1) => st.fx.push(t => { const [x, y] = an(k, t); el.style.left = (x - el.offsetWidth * ax + dx).toFixed(1) + 'px'; el.style.top = (y - el.offsetHeight * ay + dy).toFixed(1) + 'px'; });
  SK[9] = { name: 'ПОЛНЫЙ 3D-МИР', dark: true,
    enter: u => ({ o: cl(u * 1.6), y: 20 * (1 - u), b: 10 * (1 - u) }), ein: 'oc', edur: .55,
    exit: u => ({ o: 1 - u, b: 12 * u }),
    cam: () => ({ s: 1 }),
    bg(st) { st.bgl.innerHTML = ''; },
    blocks: {} };
  const B9 = SK[9].blocks;
  B9.formula = (st, d, bt) => { seq(st, 'bg'); return KIT.blocks.formula(st, d, bt); };
  B9.list = (st, d, bt) => { seq(st, 'bg'); return KIT.blocks.list(st, d, bt); };
  B9.compare = (st, d, bt) => {
    const an = seq(st, 'compare'), sfx = [], A = st.A;
    head(st, d, 0);
    [d.a, d.b].forEach((sd, i) => {
      const red = sd.end <= 0, g = put(st, `<div class="cmp9"><div class="nm">${sd.name} · риск <b class="r">${sd.risk}</b></div><div class="num tnum"><span class="cnt">100 $</span></div>
        <div class="mks">${Array.from({ length: d.n }, () => `<i class="mk">${sd.loss}</i>`).join('')}</div></div>`);
      A.on(g, ent(st, .15 + i * .1, i), ext(st)); at9(st, g, an, i ? 'B_lab' : 'A_lab', 0, -40);
      g.querySelectorAll('.mk').forEach((m, j) => A.on(m, t => { const u = R(t, bt.m + j * bt.mstep, .3, 'ob'); return { o: cl(u * 3), s: .3 + .7 * u }; }));
      counter(st, g.querySelector('.cnt'), bt.cnt + (i ? .1 : 0), bt.cntd, d.start, sd.end, 0, ' $', 'oq');
      if (red) st.fx.push(t => g.querySelector('.cnt').style.color = t > bt.cnt + .1 + bt.cntd ? 'var(--red)' : '');
      const res = put(st, `<div class="res9 ${red ? 'mut' : ''}">${sd.res}</div>`); A.on(res, ent(st, bt.res + i * .25, 2, .45), ext(st)); at9(st, res, an, i ? 'B_base' : 'A_base', 0, 40, .5, 0);
      SK[5].deco(st, g.querySelector('.cnt'), bt.cnt + .1 + bt.cntd + .05, red ? 'circle' : 'none');
    });
    for (let j = 0; j < d.n; j++) sfx.push([bt.m + j * bt.mstep, 'click', -4], [bt.m + j * bt.mstep + .06, 'tick', -7, .4]);
    sfx.push([bt.a, 'click', 0, -.3], [bt.b, 'click', 0, .3], [bt.cnt + bt.cntd, 'pik', -6, -.3, .9], [bt.cnt + .1 + bt.cntd, 'thud', -4, .3, .8], [bt.res, 'pik', -7]);
    const sp = put(st, `<div class="stamp" style="left:960px;top:560px">${d.stamp}</div>`); sp.dataset.t = 'translate(-50%,-50%) rotate(-9deg)';
    A.on(sp, t => { const u = R(t, bt.stamp, .32, 'oq'); return t < bt.stamp ? { o: 0 } : { o: cl(u * 3), s: 2.1 - 1.1 * u, b: 6 * (1 - u) }; }, ext(st));
    impact(st, 960, 560, bt.stamp + .2, '#EF4444', 20); sfx.push([bt.stamp + .2, 'thud', -3, 0, .9]);
    return { sfx, strong: bt.stamp + .8 };
  };
  B9.bignum = (st, d, bt) => {
    const an = seq(st, 'bignum'), A = st.A;
    head(st, d, 0);
    const nm = put(st, `<div class="big9 tnum">0 %</div>`); A.on(nm, ent(st, .25), ext(st)); at9(st, nm, an, 'c', 0, 0, .5, .5);
    counter(st, nm, bt.cnt, bt.cntd, 0, d.value, d.dec, d.suf, 'ioc');
    SK[5].deco(st, nm, bt.cnt + bt.cntd + .05, 'circle');
    const cap = put(st, `<div class="cap" style="top:930px">${d.cap}</div>`); A.on(cap, ent(st, bt.cap, 2, .5), ext(st));
    return { sfx: [[.05, 'pik', -8], [bt.cnt, 'whoosh', -14], [bt.cnt + bt.cntd, 'pik', -4, 0, 1.1], [bt.cap, 'click', -4]], strong: bt.cnt + bt.cntd + .5 };
  };
  B9.chart = (st, d, bt) => {
    const an = seq(st, 'chart'), A = st.A;
    const hd = put(st, `<div class="hd"><span class="kick">${d.label}</span><span class="ex">${d.ex}</span></div>`); A.on(hd, ent(st, 0), ext(st));
    d.grid.forEach(p => { const e = put(st, `<div class="gl9">${fmt(p)}</div>`); A.on(e, ent(st, .1)); at9(st, e, an, 'g' + p, -10, 0, 1, .5); });
    const chip = (cls, txt, k, bk) => { const c = put(st, `<div class="chip ${cls}">${txt}</div>`); A.on(c, ent(st, bt[bk] + .25, 1, .4), ext(st)); at9(st, c, an, k, -6, -14, 1, 1); };
    chip('g', `ЦЕЛЬ ${fmt(d.target)} · ${d.tgtTxt}`, 'T', 'target'); chip('n', `ВХОД ${fmt(d.entry)}`, 'E', 'entry'); chip('r', `СТОП ${fmt(d.stop)} · ${d.stopTxt}`, 'S', 'stop');
    const hitT = bt.run + bt.rund;
    const ok = put(st, `<div class="okp">ЦЕЛЬ ВЗЯТА</div>`); at9(st, ok, an, 'hit', -40, -50, 1, 1);
    A.on(ok, t => { const u = R(t, hitT, .35, 'ob'); return t < hitT ? { o: 0 } : { o: cl(u * 3), s: .4 + .6 * u }; }, ext(st));
    return { sfx: [[.05, 'pik', -8], [bt.draw, 'whoosh', -16], [bt.entry, 'click', -2], [bt.stop, 'click', -2, .2], [bt.target, 'click', -2, -.2], [bt.zone, 'whoosh', -18], [hitT, 'pik', -4, 0, 1.15]], strong: hitT + .35 };
  };
  B9.growth = (st, d, bt) => {
    const an = seq(st, 'growth'), A = st.A, M = d.months;
    let c = d.start; for (let m = 0; m < M; m++) c = c * (1 + d.r) + d.add;
    const solo = d.start * Math.pow(1 + d.r, M);
    head(st, d, 0);
    const lab = put(st, `<div class="glab" style="width:auto">≈ ${fmt(Math.round(c / 5) * 5)} $</div>`); A.on(lab, ent(st, bt.lab, 1, .5), ext(st)); at9(st, lab, an, 'top', -40, 60, 1, 1);
    SK[5].deco(st, lab, bt.lab + .45, 'circle');
    const sl = put(st, `<div class="slab2">без пополнений ≈ ${fmt(Math.round(solo / 5) * 5)} $</div>`); A.on(sl, ent(st, bt.lab + .3, 2, .45), ext(st)); at9(st, sl, an, 'solo', 0, -12, 0, 1);
    const lg = put(st, `<div class="leg"><span><i style="background:var(--ac)"></i>${d.legA}</span><span><i style="background:var(--neu)"></i>${d.legB}</span></div>`); A.on(lg, ent(st, bt.leg, 1, .45), ext(st));
    for (const m of [0, 6, 12]) { const e = put(st, `<div class="mlab">${m} мес</div>`); A.on(e, ent(st, .3), ext(st)); at9(st, e, an, 'm' + m, 0, 10, .5, 0); }
    return { sfx: [[.05, 'pik', -8], [bt.cols, 'whoosh', -16], [bt.lab, 'pik', -4, .3, 1.1], [bt.leg, 'click', -4]], strong: bt.lab + .7 };
  };
})();
