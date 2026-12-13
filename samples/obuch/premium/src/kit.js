/* MaksFX · премиум-подача объясняющей графики (проба 13.12.2026). Библиотека блоков + 4 варианта подачи («скины»).

   Вызов блока:
     const st = KIT.stage(root, skinId, {label});                  // сцена: фон, камера, свет, зерно — по варианту 1..4
     const b  = KIT.blocks.compare(st, data, beats);               // блок строится внутрь st.cam; данные — тексты/числа/цвета понятий
     b.update(t)  // кадр — чистая функция t (секунды от начала блока); b.dur, b.strong (сильный момент), b.sfx [[t, звук, дБ, пан]]
   beats — моменты появления (секунды от начала блока): в ролике сюда ставятся времена произнесённых слов (at(...)),
   в пробе — значения по умолчанию из DEF.<блок>.beats. Цвета понятий: 'red' риск/потеря, 'green' плюс/сходится, 'ac' акцент,
   'neu' нейтральные числа (сумма сделки, пополнения). Блоки: compare, bignum, formula, chart, list, growth (+ term, stamp внутри).
*/
(function () {
  const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const E = {
    lin: u => u, oc: u => 1 - Math.pow(1 - u, 3), oq: u => 1 - Math.pow(1 - u, 4), ox: u => u >= 1 ? 1 : 1 - Math.pow(2, -10 * u),
    ioc: u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2, ios: u => -(Math.cos(Math.PI * u) - 1) / 2,
    iq: u => u * u * u,
    ob: u => { const s = 1.6; return 1 + (s + 1) * Math.pow(u - 1, 3) + s * Math.pow(u - 1, 2); },
    sp: u => u >= 1 ? 1 : 1 - Math.exp(-6.2 * u) * Math.cos(12.5 * u),          // пружина с перелётом
    sps: u => u >= 1 ? 1 : 1 - Math.exp(-8 * u) * Math.cos(9 * u),             // мягкая пружина
  };
  const R = (t, a, d, e = 'oc') => E[e](cl((t - a) / Math.max(d, 1e-6)));
  const fmt = (v, dec = 0, pre = '', suf = '') => { const s = Math.abs(v).toFixed(dec).split('.'); s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, ' '); return (v < 0 ? '−' : '') + pre + s.join(',') + suf; };
  const hash = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const COL = { red: 'var(--red)', green: 'var(--plusd)', ac: 'var(--acd)', neu: 'var(--neu)', ink: 'var(--ink)' };

  /* ---------- анимация: элемент + функции состояния ---------- */
  function Anim(pre) {
    const L = [], M = new Map();
    const on = (el, ...fns) => { if (!el) return el; for (const f of fns) if (f && f._t0 !== undefined && el._t0 === undefined) el._t0 = f._t0; if (M.has(el)) M.get(el).push(...fns); else { const a = [...fns]; M.set(el, a); L.push([el, a]); } return el; };
    const apply = t => {
      for (const [el, fns] of L) {
        let o = 1, x = 0, y = 0, z = 0, s = 1, sx = 1, sy = 1, rx = 0, ry = 0, rz = 0, b = 0, by = 0, wx = 1, wy = 1, any = false, any3 = false;
        for (const f of fns) {
          const q = f(t); if (!q) continue;
          if (q.o !== undefined) o *= q.o;
          if (q.x) x += q.x; if (q.y) y += q.y; if (q.z) { z += q.z; any3 = true; }
          if (q.s !== undefined) s *= q.s; if (q.sx !== undefined) sx *= q.sx; if (q.sy !== undefined) sy *= q.sy;
          if (q.rx) { rx += q.rx; any3 = true; } if (q.ry) { ry += q.ry; any3 = true; } if (q.rz) rz += q.rz;
          if (q.b) b += q.b; if (q.by) by += q.by; if (q.wx !== undefined) wx *= q.wx; if (q.wy !== undefined) wy *= q.wy;
          any = true;
        }
        if (!any) continue;
        el.style.opacity = cl(o).toFixed(3);
        const base = el.dataset.t || '';
        el.style.transform = `${pre ? pre(el) : ''} ${base} translate3d(${x.toFixed(2)}px,${y.toFixed(2)}px,${z.toFixed(1)}px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) rotate(${rz.toFixed(2)}deg) scale(${(s * sx).toFixed(4)},${(s * sy).toFixed(4)})`;
        if (by > .2 && el._mb) { el._mb.setAttribute('stdDeviation', `0 ${by.toFixed(1)}`); el.style.filter = `url(#${el._mbid})` + (b > .05 ? ` blur(${b.toFixed(1)}px)` : ''); }
        else el.style.filter = b > .05 ? `blur(${b.toFixed(2)}px) ${el.dataset.f || ''}` : (el.dataset.f || '');
        if (wx < 1 || wy < 1 || el._wc) { el._wc = 1; el.style.clipPath = wx >= 1 && wy >= 1 ? 'none' : `inset(${((1 - wy) * 104 - 2).toFixed(1)}% ${((1 - wx) * 104 - 2).toFixed(1)}% -4% -4%)`; }
      }
    };
    return { on, apply, L };
  }
  let MBN = 0;
  function motionBlurable(el, defs) {        // вертикальное «смазывание» счётчика по скорости
    const id = 'mb' + (MBN++);
    defs.insertAdjacentHTML('beforeend', `<filter id="${id}" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur id="${id}g" stdDeviation="0 0"/></filter>`);
    el._mbid = id; el._mb = defs.querySelector('#' + id + 'g');
  }

  /* ---------- скины: вход/выход/камера/фон/удар ---------- */
  const SK = {
    1: { name: 'ГЛУБИНА · 2.5D', dark: false, depth: 1,
      enter: (u, k = 0) => ({ o: cl(u * 1.6), z: -520 * (1 - u), rx: 10 * (1 - u), b: 9 * (1 - u) }), ein: 'oq', edur: .62,
      exit: u => ({ o: 1 - u, z: 420 * E.iq(u), b: 14 * u }),
      cam: (t, d) => { const u = E.ios(cl(t / d)); return { ry: 5.5 - 9 * u, rx: 3.2 - 2 * u, s: 1 + .045 * u, x: 30 - 60 * u }; } },
    2: { name: 'СТЕКЛО ПОВЕРХ КОМНАТЫ', dark: true, depth: 0,
      enter: u => ({ o: cl(u * 1.4), y: 36 * (1 - u), s: .965 + .035 * u, b: 16 * (1 - u) }), ein: 'oc', edur: .55,
      exit: u => ({ o: 1 - u, s: 1 + .03 * u, b: 18 * u }),
      cam: (t, d) => { const u = cl(t / d); return { s: 1 + .025 * u, y: -6 * u }; } },
    3: { name: 'КИНЕТИКА', dark: false, depth: 0,
      enter: u => ({ o: cl(u * 3), s: .35 + .65 * u, rz: -5 * (1 - u) }), ein: 'sp', edur: .7,
      exit: u => ({ o: 1 - E.iq(u), s: 1 - .55 * E.iq(u), b: 6 * u }),
      cam: (t, d) => { const u = cl(t / d); return { x: 24 - 48 * u, s: 1.0 + .035 * u, rz: .25 - .5 * u }; } },
    4: { name: '3D-ОБЪЕКТЫ', dark: false, depth: 0,
      enter: u => ({ o: cl(u * 2.2), y: -90 * (1 - u) }), ein: 'ob', edur: .55,
      exit: u => ({ o: 1 - u, y: 60 * E.iq(u), b: 6 * u }),
      cam: (t, d) => { const u = E.ios(cl(t / d)); return { s: 1 + .04 * u, y: -8 * u }; } },
  };

  /* ---------- сцена ---------- */
  function stage(root, sid, o = {}) {
    const sk = SK[sid], cr = { rx: 0, ry: 0 };
    const A = Anim(sk.pre ? (el => sk.pre(st, el)) : sid === 1 ? (el => el.parentElement && el.parentElement.classList.contains('cam') ? `perspective(1900px) rotateX(${cr.rx.toFixed(3)}deg) rotateY(${cr.ry.toFixed(3)}deg)` : 'perspective(1900px)') : null);
    root.innerHTML = `<div class="stage v${sid}">
      <svg width="0" height="0" style="position:absolute"><defs class="mbdefs"></defs></svg>
      <div class="bgl"></div><div class="persp"><div class="cam"></div></div><div class="fgl"></div>
      <div class="light"></div><div class="grain"></div><div class="vig"></div>
      ${o.label ? `<div class="vlab"><b>${sid}</b>${sk.name}</div>` : ''}</div>`;
    const S = root.firstElementChild, bgl = S.querySelector('.bgl'), fgl = S.querySelector('.fgl'), cam = S.querySelector('.cam');
    const st = { sid, sk, A, root: S, cam, bgl, fgl, defs: S.querySelector('.mbdefs'), dur: 4, fx: [], deco: (el, t, kind, o) => sk.deco ? sk.deco(st, el, t, kind, o) : null };
    // фон по варианту
    if (sid === 1) {
      bgl.innerHTML = `<div class="b1grid"></div><div class="blob" style="left:-260px;top:-300px;width:1100px;height:900px;background:#00C2A8;opacity:.16"></div>
        <div class="blob" style="right:-300px;bottom:-360px;width:1200px;height:1000px;background:#6D5EF6;opacity:.11"></div>
        <div class="blob" style="left:700px;top:620px;width:700px;height:500px;background:#FFD60A;opacity:.07"></div>`;
      fgl.innerHTML = [[40, 140, 120, '#00C2A8', .16], [1830, 980, 170, '#6D5EF6', .10], [1780, 40, 80, '#ffffff', .6], [-30, 1000, 110, '#ffffff', .6], [1040, -70, 70, '#00C2A8', .12]]
        .map(([x, y, r, c, op], i) => `<i class="bok" data-i="${i}" style="left:${x}px;top:${y}px;width:${r}px;height:${r}px;background:${c};opacity:${op}"></i>`).join('');
      const grid = bgl.querySelector('.b1grid'), blobs = bgl.querySelectorAll('.blob'), boks = fgl.querySelectorAll('.bok');
      st.bgu = t => { const c = sk.cam(t, st.dur); grid.style.transform = `translate(${(c.x || 0) * .35 + c.ry * 6}px,${c.rx * 4}px) scale(${1.04 + (c.s - 1) * .4})`;
        blobs.forEach((b, i) => b.style.transform = `translate(${c.ry * (10 + i * 8)}px,${c.rx * 6}px)`);
        boks.forEach((b, i) => b.style.transform = `translate(${-c.ry * (40 + i * 14) - (c.x || 0) * 1.6}px,${-c.rx * 18}px)`); };
    } else if (sid === 2) {
      bgl.innerHTML = `<div class="room"></div><div class="roomtint"></div>`;
      const room = bgl.querySelector('.room');
      st.bgu = t => { const u = cl(t / st.dur); room.style.transform = `scale(${1.16 + .03 * u}) translate(${-10 * u}px,${-4 * u}px)`; };
    } else if (sid === 3) {
      bgl.innerHTML = `<div class="b3grid"></div><div class="blob" style="left:-240px;top:-280px;width:1000px;height:820px;background:#00C2A8;opacity:.14"></div>
        <div class="blob" style="right:-260px;bottom:-320px;width:1000px;height:900px;background:#6D5EF6;opacity:.09"></div>`;
      const g = bgl.querySelector('.b3grid'), bl = bgl.querySelectorAll('.blob');
      st.bgu = t => { g.style.transform = `translate(${-t * 14}px,${-t * 5}px)`; bl[0].style.transform = `translate(${Math.sin(t * .8) * 40}px,${t * 10}px)`; bl[1].style.transform = `translate(${-t * 16}px,${Math.cos(t) * 30}px)`; };
    } else if (sk.bg) { sk.bg(st); st.bgu = st.bgu || (() => {}); }
    else {
      bgl.innerHTML = `<div class="cyc"></div><div class="floorlight"></div>`;
      st.bgu = () => {};
    }
    const grain = S.querySelector('.grain');
    st.update = t0 => {
      const t = sk.tq ? Math.floor(t0 * sk.tq + 1e-6) / sk.tq : t0;      // стоп-моушен: время ступеньками
      st.t = t; st.bgu(t);
      const c = sk.cam(t, st.dur);
      cr.rx = c.rx || 0; cr.ry = c.ry || 0;      // вариант 1: наклон камеры раздаётся каждому слою отдельно (без preserve-3d — софт-рендер не режет пересечения)
      cam.style.transform = `translate(${(c.x || 0).toFixed(2)}px,${(c.y || 0).toFixed(2)}px) rotate(${(c.rz || 0).toFixed(3)}deg) scale(${(c.s || 1).toFixed(4)})`;
      const f = Math.floor(t * 30); grain.style.backgroundPosition = `${Math.floor(hash(f) * 512)}px ${Math.floor(hash(f + 99) * 512)}px`;
      A.apply(t);
      for (const fx of st.fx) fx(t);
    };
    return st;
  }

  /* ---------- общие кирпичи ---------- */
  const ent = (st, t0, k = 0, du) => { const f = t => { if (t >= st.exitAt) return null; const u = R(t, t0, du || st.sk.edur, st.sk.ein); return st.sk.enter(u, k); }; f._t0 = t0; return f; };
  const ext = st => t => (st.exitAt < 1e8 && t > st.exitAt) ? st.sk.exit(R(t, st.exitAt, st.exitDur, 'lin')) : null;
  function put(st, html, parent) { const p = parent || st.cam; const d = document.createElement('div'); d.innerHTML = html.trim(); const el = d.firstElementChild; p.appendChild(el); return el; }
  function head(st, o, t0) {
    const h = put(st, `<div class="hd">${o.kick ? `<span class="kick">${o.kick}</span>` : ''}${o.ex ? `<span class="ex">${o.ex}</span>` : ''}</div>`);
    st.A.on(h, ent(st, t0), ext(st));
    if (o.title) { const tt = put(st, `<div class="ttl">${o.title}</div>`); st.A.on(tt, ent(st, t0 + .08), ext(st)); }
    return h;
  }
  /** удар: искры (3), вспышка-кольцо (1, 2), блики-звёзды (4) */
  function impact(st, x, y, t0, col = '#EF4444', n = 18, parent) {
    const sid = st.sid, p = parent || st.cam;
    const box = put(st, `<div class="fx" style="left:${x}px;top:${y}px"></div>`, p);
    if (sid === 3 || sid === 4) {
      const parts = [];
      for (let i = 0; i < n; i++) {
        const a = (i / n) * Math.PI * 2 + hash(i + t0 * 7) * .5, v = 300 + hash(i * 3.1 + t0) * 320, L = 22 + hash(i * 1.7) * 22;
        const c = sid === 4 ? (i % 3 ? '#FFC24A' : '#fff') : (i % 3 === 0 ? '#FFD60A' : col);
        const e = document.createElement('i'); e.className = sid === 4 ? 'star' : 'spark'; e.style.background = c; if (sid === 3) e.style.width = L + 'px';
        box.appendChild(e); parts.push([e, a, v]);
      }
      const ring = document.createElement('b'); ring.className = 'ring'; ring.style.borderColor = sid === 4 ? '#FFC24A' : col; box.appendChild(ring);
      st.fx.push(t => {
        const u = (t - t0) / .5; box.style.display = u < 0 || u > 1 ? 'none' : 'block'; if (u < 0 || u > 1) return;
        for (const [e, a, v] of parts) {
          const d = v * E.oc(u) * .7, gx = Math.cos(a) * d, gy = Math.sin(a) * d + 160 * u * u;
          e.style.transform = `translate(${gx}px,${gy}px) rotate(${a * 57.3 + (sid === 4 ? u * 200 : 0)}deg) scale(${sid === 4 ? (1 - u) * 1.2 : (1 - u) * 1.2 + .1},${sid === 4 ? (1 - u) * 1.2 : 1})`;
          e.style.opacity = (1 - E.iq(u)).toFixed(3);
        }
        const ru = E.oc(cl(u / .6)); ring.style.transform = `translate(-50%,-50%) scale(${.2 + ru * 1.6})`; ring.style.opacity = (1 - ru) * .9;
      });
    } else {
      const ring = document.createElement('b'); ring.className = sid === 2 ? 'glow2' : 'glow1'; box.appendChild(ring);
      st.fx.push(t => { const u = (t - t0) / .8; box.style.display = u < 0 || u > 1 ? 'none' : 'block'; if (u < 0 || u > 1) return;
        ring.style.transform = `translate(-50%,-50%) scale(${.3 + E.oc(u) * 1.4})`; ring.style.opacity = ((1 - u) * (sid === 2 ? .85 : .6)).toFixed(3); });
    }
    return box;
  }
  /** счётчик: цифры набегают; в кинетике — со смазом по скорости и пружиной на посадке */
  function counter(st, el, t0, du, from, to, dec = 0, suf = ' $', ease = 'oq', land) {
    const kin = st.sid === 3;
    if (kin) motionBlurable(el, st.defs);
    st.A.on(el, t => {
      const u = cl((t - t0) / du), v = from + (to - from) * E[ease](u);
      const u2 = cl((t - 1 / 30 - t0) / du), v2 = from + (to - from) * E[ease](u2);
      el.textContent = fmt(v, dec, '', suf);
      if (land && t >= t0 + du) el.textContent = land;
      if (!kin) return null;
      const sp = Math.abs(v - v2) / Math.max(1, Math.abs(to - from)) * 30;      // доля диапазона в секунду
      const lu = R(t, t0 + du - .05, .5, 'sp');
      return { by: Math.min(14, sp * 9), s: t > t0 + du - .05 ? 1 + .12 * Math.sin(lu * Math.PI) * (1 - lu) : 1 };
    });
  }
  const sfxL = [];

  /* ---------- монеты (вариант 4): спрайты Blender, якорь стопки — середина низа ---------- */
  const CO = { dir: 'coins/', w: 660, h: 780, ax: 330, ay: 626, step: 23.6, fx: 330, fy: 364 };
  function stack(st, x, y, sc, nf, parent) {          // nf(t) → число монет; все 21 спрайт уже в DOM — переключаем видимость (кадр не ждёт загрузки)
    const el = put(st, `<div class="stkw" style="left:${x - CO.ax * sc}px;top:${y - CO.ay * sc}px;width:${CO.w * sc}px;height:${CO.h * sc}px">${Array.from({ length: 21 }, (_, n) => `<img class="stk" src="${CO.dir}stack_${String(n).padStart(2, '0')}.png" style="width:100%;height:100%;display:none">`).join('')}</div>`, parent);
    const ims = [...el.children]; let last = -1;
    st.fx.push(t => { const n = Math.max(0, Math.min(20, Math.round(nf(t)))); if (n !== last) { if (last >= 0) ims[last].style.display = 'none'; ims[n].style.display = 'block'; last = n; } });
    return { el, topY: n => y - (n * CO.step) * sc };
  }
  function flyCoin(st, x0, y0, sc, t0, du, dx, dy, mode = 'off', parent) {   // монета слетает (off) или падает сверху на стопку (in)
    const el = put(st, `<div class="stkw" style="left:0;top:0;width:${CO.w * sc}px;height:${CO.h * sc}px;opacity:0">${Array.from({ length: 12 }, (_, k) => `<img class="stk" src="${CO.dir}flip_${String(k).padStart(2, '0')}.png" style="width:100%;height:100%;display:none">`).join('')}</div>`, parent);
    const ims = [...el.children]; let last = -1;
    st.fx.push(t => {
      const u = (t - t0) / du; if (u < 0 || u > 1) { el.style.opacity = 0; return; }
      let x, y, k, op = 1, b = 0;
      if (mode === 'off') { const e = E.oc(u); x = x0 + dx * e; y = y0 - 140 * Math.sin(Math.PI * Math.min(1, u * 1.1)) + dy * u * u; k = Math.floor(u * 20) % 12; op = 1 - E.iq(u); b = 3 * u; }
      else { const e = E.iq(u); x = x0 + dx * (1 - e); y = y0 + dy * (1 - e); k = Math.floor((1 - u) * 14) % 12; op = cl(u * 4); }
      if (k !== last) { if (last >= 0) ims[last].style.display = 'none'; ims[k].style.display = 'block'; last = k; }
      el.style.opacity = op; el.style.filter = b > .1 ? `blur(${b}px)` : '';
      el.style.transform = `translate(${x - CO.fx * sc}px,${y - CO.fy * sc}px)`;
    });
  }

  /* ================= БЛОКИ ================= */
  const blocks = {};

  /* 1. А против Б */
  blocks.compare = (st, d, bt) => {
    const sfx = [], A = st.A, v4 = st.sid === 4;
    head(st, d, 0);
    const marks = side => Array.from({ length: d.n }, (_, j) => `<i class="mk">${side.loss}</i>`).join('');
    const sides = [d.a, d.b].map((sd, i) => {
      const x = i ? 1000 : 150, red = sd.end <= 0;
      if (!v4) {
        const el = put(st, `<div class="pnl cmp" style="left:${x}px;top:250px;width:770px;height:720px">
          <div class="nm">${sd.name}</div>
          <div class="num tnum"><span class="cnt">${fmt(d.start, 0, '', ' $')}</span></div>
          <div class="rk">риск на сделку: <b class="r">${sd.risk}</b></div>
          <div class="mks">${marks(sd)}</div>
          <div class="res ${red ? 'mut' : ''}">${sd.res}</div></div>`);
        if (st.sid === 1) el.dataset.t = `rotateY(${i ? -7 : 7}deg)`;
        return { el, sd, red, x };
      }
      const cx = i ? 1330 : 590;
      const el = put(st, `<div class="cmp4" style="left:${cx - 330}px;top:236px;width:660px">
          <div class="nm">${sd.name} · риск <b class="r">${sd.risk}</b></div>
          <div class="num tnum"><span class="cnt">${fmt(d.start, 0, '', ' $')}</span></div>
          <div class="mks">${marks(sd)}</div></div>`);
      const res = put(st, `<div class="res4 ${red ? 'mut' : ''}" style="left:${cx - 400}px;width:800px">${sd.res}</div>`);
      return { el, sd, red, x, cx, res };
    });
    const tA = [bt.a, bt.b];
    sides.forEach((s, i) => {
      A.on(s.el, ent(st, .05 + i * .1, i), ext(st));
      const rk = s.el.querySelector('.rk'); if (rk) A.on(rk, ent(st, tA[i], 1, .4), ext(st));
      sfx.push([tA[i], 'click', 0, i ? .3 : -.3]);
      s.el.querySelectorAll('.mk').forEach((m, j) => { const t = bt.m + j * bt.mstep; A.on(m, t2 => { const u = R(t2, t, .3, st.sid === 3 ? 'sp' : 'ob'); return { o: cl(u * 3), s: .3 + .7 * u, y: st.sid === 4 ? -30 * (1 - u) : 0 }; }); if (!i) sfx.push([t, 'click', -4, 0]); });
      const c = s.el.querySelector('.cnt');
      counter(st, c, bt.cnt + (i ? .1 : 0), bt.cntd, d.start, s.sd.end, 0, ' $', 'oq');
      if (s.red) { st.fx.push(t => { c.style.color = t > bt.cnt + .1 + bt.cntd - .02 ? 'var(--red)' : ''; }); }
      const res = s.res || s.el.querySelector('.res');
      A.on(res, ent(st, bt.res + i * .25, 2, .45), ext(st));
      st.deco(res, bt.res + i * .25 + .45, s.red ? 'cross' : 'underline');
      st.deco(c, bt.cnt + (i ? .1 : 0) + bt.cntd + .05, s.red ? 'circle' : 'none');
      if (!s.red) { const imx = v4 ? s.cx : s.x + 385; impact(st, imx, v4 ? 420 : 470, bt.cnt + bt.cntd, 'var(--plus)', 10); }
      else impact(st, v4 ? s.cx : s.x + 385, v4 ? 420 : 470, bt.cnt + .1 + bt.cntd, '#EF4444', 22);
    });
    sfx.push([bt.cnt + bt.cntd, 'pik', -6, -.3, .9], [bt.cnt + .1 + bt.cntd, 'thud', -4, .3, .8], [bt.res, 'pik', -7, -.3], [bt.res + .25, 'tick', -6, .3]);
    if (v4) {          // стопки монет: 10 монет = 100 $; Б теряет 2 монеты на минус, А — одну монету за 5 минусов (5 × 2 $)
      const sc = 1.0, fy = 905;
      sides.forEach((s, i) => {
        const per = i ? 2 : 0;
        const nf = t => { let n = 10; for (let j = 0; j < d.n; j++) if (t >= bt.m + j * bt.mstep + .08) n -= per; if (!i && t >= bt.m + (d.n - 1) * bt.mstep + .08) n -= 1; return n; };
        const sk = stack(st, s.cx, fy, sc, nf); A.on(sk.el, ent(st, .15 + i * .1), ext(st));
        for (let j = 0; j < d.n; j++) {
          const t = bt.m + j * bt.mstep + .06;
          if (i) for (let q = 0; q < 2; q++) { const n0 = 10 - j * 2 - q; flyCoin(st, s.cx, fy - (n0 - .5) * CO.step * sc, sc * .95, t + q * .05, .75, 240 + q * 90, 420, 'off'); sfx.push([t + q * .05, 'tick', -8, .4]); }
          else if (j === d.n - 1) { flyCoin(st, s.cx, fy - 9.5 * CO.step * sc, sc * .95, t, .75, -260, 420, 'off'); sfx.push([t, 'tick', -8, -.4]); }
        }
        const sh = put(st, `<div class="cshadow" style="left:${s.cx - 260}px;top:${fy - 30}px"></div>`); st.cam.insertBefore(sh, sk.el); A.on(sh, ent(st, .15), ext(st));
      });
    }
    // штамп-вердикт
    if (d.stamp) {
      const sx = 960, sy = v4 ? 560 : 600;
      const sp = put(st, `<div class="stamp" style="left:${sx}px;top:${sy}px">${d.stamp}</div>`);
      sp.dataset.t = 'translate(-50%,-50%) rotate(-9deg)';
      A.on(sp, t => { const u = R(t, bt.stamp, .32, st.sid === 3 ? 'sp' : 'oq'); return t < bt.stamp ? { o: 0 } : { o: cl(u * 3), s: 2.1 - 1.1 * u, b: 6 * (1 - u) }; }, ext(st));
      impact(st, sx, sy, bt.stamp + .2, '#EF4444', 26);
      const dim = t => { const u = R(t, bt.stamp + .05, .35, 'oc'); return u > 0 ? { o: 1 - .3 * u, b: 1.2 * u } : null; };
      sides.forEach(s => { A.on(s.el, dim); if (s.res) A.on(s.res, dim); });
      sfx.push([bt.stamp + .2, 'thud', -3, 0, .9], [bt.stamp + .22, 'click', -2]);
    }
    return { sfx, strong: bt.stamp + .8 };
  };

  /* 2. Счётчик и большая цифра (кольцо-доля) */
  blocks.bignum = (st, d, bt) => {
    const sfx = [], A = st.A, sid = st.sid, R0 = 290, cx = 960, cy = 545, Lc = 2 * Math.PI * R0, col = COL[d.col || 'red'];
    head(st, d, 0);
    if (sid !== 4) {
      const p = put(st, `<div class="pnl" style="left:420px;top:180px;width:1080px;height:800px"></div>`); A.on(p, ent(st, .02), ext(st));
      if (sid === 3) A.on(p, t => { const u = R(t, 0, .7, 'sp'); return { sx: .25 + .75 * u, sy: .2 + .8 * R(t, .08, .7, 'sp') }; });
    }
    const g = put(st, `<div class="ringw" style="left:${cx - 330}px;top:${cy - 330 - (sid === 4 ? 0 : 20)}px"></div>`);
    if (sid !== 4) {
      g.innerHTML = `<svg width="660" height="660" viewBox="-330 -330 660 660" style="overflow:visible">
        <circle r="${R0}" fill="none" class="trk" stroke-width="44"/>
        <circle r="${R0}" fill="none" stroke="${col}" stroke-width="44" stroke-linecap="round" class="arc" transform="rotate(-90)" style="stroke-dasharray:${Lc} ${Lc};stroke-dashoffset:${Lc}"/>
        <g class="hd2"><circle r="30" fill="#fff"/><circle r="16" fill="${col}"/></g></svg>`;
    } else {      // псевдо-3D: толстое кольцо лежит на полу — слои «стенки» + верхняя грань
      const ry = .42, layers = 16; let s = '';
      for (let k = layers; k >= 0; k--) {
        const top = k === 0;
        s += `<g transform="translate(0,${k * 2.1}) scale(1,${ry})"><circle r="${R0}" fill="none" stroke="${top ? 'url(#trkTop)' : '#C9D1DC'}" stroke-width="58"/>
          <circle r="${R0}" fill="none" stroke="${top ? 'url(#arcTop)' : '#B91C1C'}" stroke-width="58" class="arc" transform="rotate(-90)" style="stroke-dasharray:${Lc} ${Lc};stroke-dashoffset:${Lc}"/></g>`;
      }
      g.innerHTML = `<svg width="660" height="660" viewBox="-330 -330 660 660" style="overflow:visible"><defs>
        <linearGradient id="trkTop" x1="0" y1="-1" x2="0" y2="1" gradientUnits="objectBoundingBox"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E2E7EE"/></linearGradient>
        <linearGradient id="arcTop" x1="-300" y1="-300" x2="300" y2="300" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#FF8A8A"/><stop offset=".45" stop-color="#EF4444"/><stop offset="1" stop-color="#C81E1E"/></linearGradient>
        <radialGradient id="flsh"><stop offset="0" stop-color="#0E1116" stop-opacity=".22"/><stop offset="1" stop-color="#0E1116" stop-opacity="0"/></radialGradient></defs>
        <ellipse cx="14" cy="${R0 * ry + 60}" rx="${R0 + 80}" ry="60" fill="url(#flsh)"/>${s}</svg>`;
      g.style.top = (cy + 180 - 330) + 'px';
    }
    A.on(g, ent(st, .1), ext(st));
    const arcs = g.querySelectorAll('.arc'), hd2 = g.querySelector('.hd2');
    st.fx.push(t => { const u = E.ioc(cl((t - bt.cnt) / bt.cntd)) * d.value / 100; arcs.forEach(a => a.style.strokeDashoffset = (Lc * (1 - u)).toFixed(1));
      if (hd2) { const a = -Math.PI / 2 + u * 2 * Math.PI; hd2.setAttribute('transform', `translate(${(Math.cos(a) * R0).toFixed(1)},${(Math.sin(a) * R0).toFixed(1)})`); hd2.style.opacity = u > .01 && u < .999 ? 1 : 0; } });
    if (sid === 3) A.on(g, t => ({ s: R(t, .1, .8, 'sp') }));
    const nm = put(st, `<div class="big tnum ${sid === 4 ? 'ext3d' : ''}" style="left:${cx - 400}px;top:${sid === 4 ? 395 : cy - 88}px;width:800px">0 %</div>`);
    A.on(nm, ent(st, .25, 1), ext(st));
    counter(st, nm, bt.cnt, bt.cntd, 0, d.value, d.dec, d.suf, 'ioc');
    st.deco(nm, bt.cnt + bt.cntd + .05, 'circle');
    const cap = put(st, `<div class="cap" style="top:${sid === 4 ? 905 : 865}px">${d.cap}</div>`);
    A.on(cap, ent(st, bt.cap, 2, .5), ext(st));
    impact(st, cx, sid === 4 ? 490 : cy - 20, bt.cnt + bt.cntd, '#EF4444', 16);
    sfx.push([.05, 'pik', -8], [bt.cnt, 'whoosh', -14], [bt.cnt + bt.cntd, 'pik', -4, 0, 1.1], [bt.cap, 'click', -4]);
    return { sfx, strong: bt.cnt + bt.cntd + .5 };
  };

  /* 3. Формула по частям + термин */
  blocks.formula = (st, d, bt) => {
    const sfx = [], A = st.A, sid = st.sid;
    head(st, d, 0);
    if (sid !== 4) { const p = put(st, `<div class="pnl" style="left:110px;top:170px;width:1700px;height:830px"></div>`); A.on(p, ent(st, 0), ext(st)); }
    const row = put(st, `<div class="frow">${d.parts.map(p => p.op ? `<span class="op">${p.op}</span>` : `<span class="tile ${p.c || ''}">${p.t}</span>`).join('')}</div>`);
    const ex = put(st, `<div class="xrow"></div>`);
    const kids = [...row.children];
    let k = 0;
    const tiles = [];
    kids.forEach((el, i) => {
      const p = d.parts[i], t = bt.f0 + i * bt.fstep;
      A.on(el, ent(st, t, i, sid === 3 ? .6 : .5), ext(st));
      if (!p.op) sfx.push([t, 'click', -3, (i / kids.length - .5) * .6]);
      tiles.push([el, p, i]);
    });
    // пример: та же формула числами — «1 $ ÷ 0,5 × 100 = 200 $»; части появляются по одной, результат — последним
    const seq = d.example;              // [[текст, индекс части формулы или null, класс]]
    ex.innerHTML = `<div class="xflex">${seq.map(([tx, , c]) => `<span class="${tx.length <= 1 ? 'xop' : 'xv'} ${c || ''}">${tx}</span>`).join('')}</div>`;
    const xs = [...ex.firstElementChild.children];
    let k3 = 0;
    seq.forEach(([tx, pi, c], j) => {
      const n = xs[j], isOp = tx.length <= 1;
      const t = bt.x0 + (isOp ? k3 : k3++) * bt.xstep - (isOp ? .06 : 0);
      const isRes = c && c.includes('res');
      if (sid === 3 && pi !== null && pi !== undefined) {      // морфинг: копия плитки формулы съезжает вниз и превращается в число
        const tr = kids[pi].getBoundingClientRect(), nr = n.getBoundingClientRect();
        const gh = put(st, `<span class="ghost ${d.parts[pi].c || ''}" style="left:${tr.left}px;top:${tr.top}px;width:${tr.width}px;height:${tr.height}px">${d.parts[pi].t}</span>`);
        const dx = nr.left + nr.width / 2 - (tr.left + tr.width / 2), dy = nr.top + nr.height / 2 - (tr.top + tr.height / 2);
        motionBlurable(gh, st.defs);
        A.on(gh, tt => { if (tt < t || tt > t + .6) return { o: 0 }; const u = R(tt, t, .5, 'ioc'); return { o: u < .7 ? .9 : .9 * (1 - (u - .7) / .3), x: dx * u, y: dy * u, sx: 1 - .3 * u, sy: 1 + .3 * Math.sin(Math.PI * u), by: 9 * Math.sin(Math.PI * u) }; });
        A.on(n, tt => { const u = R(tt, t + .32, .45, 'sp'); return { o: cl(u * 2.5), s: .6 + .4 * u }; }, ext(st));
      } else A.on(n, ent(st, t, 2, .45), ext(st));
      if (!isOp) sfx.push([t, isRes ? 'pik' : 'click', isRes ? -4 : -3]);
      if (isRes) st.deco(n, t + .45, 'circle');
      if (isRes) { const nr = n.getBoundingClientRect(); impact(st, nr.left + nr.width / 2, nr.top + nr.height / 2, t + .3, 'var(--neu)', 12); }
    });
    // термин
    if (d.term) {
      const tc = put(st, `<div class="term"><div class="tt">ТЕРМИН</div><div class="tw"><b class="r">${d.term.w}</b> — ${d.term.d}</div></div>`);
      A.on(tc, ent(st, bt.term, 3, .55), ext(st));
      if (sid === 1) tc.dataset.t = 'translateZ(90px)';
      st.deco(tc.querySelector('b'), bt.term + .45, 'underline');
      sfx.push([bt.term, 'click', 0, -.3]);
    }
    return { sfx, strong: bt.term + .7 };
  };

  /* 4. График цены: вход, стоп, цель, зоны */
  function candles(d) {
    // детерминированный учебный ряд: путь через опорные точки + шум
    const K = d.path, N = d.n, out = []; let prev = K[0][1];
    for (let i = 0; i < N; i++) {
      const x = i / (N - 1); let j = 0; while (j < K.length - 2 && K[j + 1][0] < x) j++;
      const [x0, y0] = K[j], [x1, y1] = K[j + 1], u = (x - x0) / (x1 - x0), uu = u * u * (3 - 2 * u);
      const c = y0 + (y1 - y0) * uu + (hash(i * 3.3) - .5) * d.noise;
      const o = prev, hi = Math.max(o, c) + hash(i * 7.1) * d.noise * .6, lo = Math.min(o, c) - hash(i * 5.7) * d.noise * .6;
      out.push({ o, c, hi, lo }); prev = c;
    }
    return out;
  }
  blocks.chart = (st, d, bt) => {
    const sfx = [], A = st.A, sid = st.sid;
    const W = 1680, H = 840, L = 120, T = 170, px0 = 190, px1 = 1220, py0 = 150, py1 = 790;
    const cs = candles(d), N = cs.length;
    const X = i => px0 + (px1 - px0) * (i + .5) / N, Y = p => py1 - (py1 - py0) * (p - d.lo) / (d.hi - d.lo), cw = (px1 - px0) / N * .62;
    const win = put(st, `<div class="pnl chw ${sid === 4 ? 'slab' : ''}" style="left:${L}px;top:${T}px;width:${W}px;height:${H}px">
      <div class="chh"><span class="sym">${d.label}</span><span class="ex">${d.ex}</span></div></div>`);
    if (sid === 1) win.dataset.t = 'rotateY(-6deg) rotateX(4deg)';
    A.on(win, ent(st, 0), ext(st));
    const up = sid === 2 ? '#34D399' : '#16A34A', dn = sid === 2 ? '#FF6B6B' : '#EF4444';
    let g = '';
    for (const p of d.grid) g += `<line x1="${px0}" x2="${px1}" y1="${Y(p)}" y2="${Y(p)}" class="gl"/><text x="${px0 - 20}" y="${Y(p) + 11}" text-anchor="end" class="gt">${fmt(p)}</text>`;
    const cnd = cs.map((c, i) => { const yb = Y(Math.max(c.o, c.c)), hb = Math.max(3, Math.abs(Y(c.o) - Y(c.c))), col = c.c >= c.o ? up : dn;
      return `<g class="cd" data-i="${i}" style="transform-origin:${X(i)}px ${Y(c.c)}px"><line x1="${X(i)}" x2="${X(i)}" y1="${Y(c.hi)}" y2="${Y(c.lo)}" stroke="${col}" stroke-width="3"/><rect x="${X(i) - cw / 2}" y="${yb}" width="${cw}" height="${hb}" rx="2.5" fill="${col}"/></g>`; }).join('');
    const ie = d.entryI, xE = X(ie);
    const line = cs.map((c, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)},${Y(c.c).toFixed(1)}`).join(' ');
    const svg = put(st, `<svg class="chs" width="${W}" height="${H}" style="left:0;top:0">
      <g class="grid">${g}</g>
      <rect class="zr" x="${xE}" y="${Y(d.entry)}" width="${px1 - xE + 30}" height="${Y(d.stop) - Y(d.entry)}" fill="${dn}" fill-opacity=".15"/>
      <rect class="zg" x="${xE}" y="${Y(d.target)}" width="${px1 - xE + 30}" height="${Y(d.entry) - Y(d.target)}" fill="${up}" fill-opacity=".13"/>
      ${sid === 3 ? `<path class="pl" d="${line}" fill="none" stroke="var(--ink)" stroke-width="4" stroke-linejoin="round" opacity=".55"/>` : ''}
      <g class="cds">${cnd}</g>
      <line class="lE" x1="${xE}" x2="${px1 + 30}" y1="${Y(d.entry)}" y2="${Y(d.entry)}" stroke="var(--ink)" stroke-width="4" stroke-dasharray="14 10"/>
      <line class="lS" x1="${xE}" x2="${px1 + 30}" y1="${Y(d.stop)}" y2="${Y(d.stop)}" stroke="${dn}" stroke-width="5"/>
      <line class="lT" x1="${xE}" x2="${px1 + 30}" y1="${Y(d.target)}" y2="${Y(d.target)}" stroke="${up}" stroke-width="5"/>
      <g class="dotE" transform="translate(${xE},${Y(d.entry)})"><circle r="17" fill="#fff"/><circle r="10" fill="var(--ink)"/></g>
    </svg>`, win);
    const chip = (cls, txt, y) => { const c = put(st, `<div class="chip ${cls}" style="left:${px1 + 46}px;top:${y - 30}px">${txt}</div>`, win); return c; };
    const cT = chip('g', `ЦЕЛЬ ${fmt(d.target)} · ${d.tgtTxt}`, Y(d.target)), cE = chip('n', `ВХОД ${fmt(d.entry)}`, Y(d.entry)), cS = chip('r', `СТОП ${fmt(d.stop)} · ${d.stopTxt}`, Y(d.stop));
    if (sid === 1) { svg.querySelector('.cds').style.transform = 'translateZ(0px)'; [cT, cE, cS].forEach(c => c.dataset.t = 'translateZ(70px)'); svg.style.transformStyle = 'preserve-3d'; }
    const cds = [...svg.querySelectorAll('.cd')];
    const reveal = t => { const n1 = (ie + 1) * R(t, bt.draw, bt.drawd, 'ioc'), n2 = (N - ie - 1) * R(t, bt.run, bt.rund, 'ioc'); return n1 + n2; };
    const pl = svg.querySelector('.pl'); let plL = 0; if (pl) { plL = pl.getTotalLength(); pl.style.strokeDasharray = `${plL} ${plL}`; }
    st.fx.push(t => {
      const n = reveal(t);
      cds.forEach((c, i) => {
        const u = cl(n - i);
        if (sid === 3) { const uu = E.sp(cl((n - i - .2) / 1.4)); c.style.transform = `scaleY(${Math.max(.001, uu)})`; c.style.opacity = cl(uu * 3); }
        else if (sid === 4) { c.style.transform = `translateY(${-30 * (1 - E.ob(u))}px)`; c.style.opacity = u; }
        else c.style.opacity = u;
      });
      if (pl) pl.style.strokeDashoffset = plL * (1 - cl(n / N));
      const e = R(t, bt.entry, .4), s = R(t, bt.stop, .5, sid === 3 ? 'sp' : 'ioc'), tg = R(t, bt.target, .5, sid === 3 ? 'sp' : 'ioc'), z = R(t, bt.zone, .5, sid === 3 ? 'sp' : 'ioc');
      const lE = svg.querySelector('.lE'), lS = svg.querySelector('.lS'), lT = svg.querySelector('.lT'), dE = svg.querySelector('.dotE');
      lE.setAttribute('x2', xE + (px1 + 30 - xE) * e); dE.style.opacity = cl(e * 3); dE.setAttribute('transform', `translate(${xE},${Y(d.entry)}) scale(${.4 + .6 * E.ob(e)})`);
      lS.setAttribute('x2', xE + (px1 + 30 - xE) * s); lS.style.opacity = cl(s * 4);
      lT.setAttribute('x2', xE + (px1 + 30 - xE) * tg); lT.style.opacity = cl(tg * 4);
      const zr = svg.querySelector('.zr'), zg = svg.querySelector('.zg');
      zr.setAttribute('height', Math.max(0, (Y(d.stop) - Y(d.entry)) * z)); zg.setAttribute('height', Math.max(0, (Y(d.entry) - Y(d.target)) * z)); zg.setAttribute('y', Y(d.entry) - (Y(d.entry) - Y(d.target)) * z);
      zr.style.opacity = cl(z * 3); zg.style.opacity = cl(z * 3);
    });
    A.on(cE, ent(st, bt.entry + .15, 1, .4)); A.on(cS, ent(st, bt.stop + .15, 1, .4)); A.on(cT, ent(st, bt.target + .15, 1, .4));
    const hitT = bt.run + bt.rund;
    const ok = put(st, `<div class="okp" style="left:${px1 - 330}px;top:${Y(d.target) - 118}px">ЦЕЛЬ ВЗЯТА</div>`, win);
    A.on(ok, t => { const u = R(t, hitT, .35, sid === 3 ? 'sp' : 'ob'); return t < hitT ? { o: 0 } : { o: cl(u * 3), s: .4 + .6 * u }; });
    impact(st, L + px1 - 20, T + Y(d.target), hitT, 'var(--plus)', 16);
    st.deco(ok, hitT + .3, 'circle');
    if (sid === 4) { const rf = put(st, `<div class="refl" style="left:${L}px;top:${T + H + 6}px;width:${W}px"></div>`); A.on(rf, ent(st, 0), ext(st)); }
    sfx.push([.05, 'pik', -8], [bt.draw, 'whoosh', -16], [bt.entry, 'click', -2], [bt.stop, 'click', -2, .2], [bt.target, 'click', -2, -.2], [bt.zone, 'whoosh', -18], [hitT, 'pik', -4, 0, 1.15]);
    return { sfx, strong: hitT + .35 };
  };

  /* 5. Список / шпаргалка */
  blocks.list = (st, d, bt) => {
    const sfx = [], A = st.A, sid = st.sid, n = d.items.length, top = 300, rowH = 128;
    head(st, { kick: d.kick, ex: d.ex }, 0);
    let p = null;
    if (sid !== 1 && sid !== 4) { p = put(st, `<div class="pnl" style="left:200px;top:170px;width:1520px;height:850px"></div>`); A.on(p, ent(st, 0), ext(st)); }
    const ttl = put(st, `<div class="lt" style="left:290px;top:${top - 104}px">${d.title}</div>`); A.on(ttl, ent(st, .05), ext(st));
    const hl = put(st, `<div class="hl" style="left:262px;top:${top}px;height:${rowH - 14}px"></div>`);
    const its = d.items.map((tx, i) => {
      const el = put(st, `<div class="li ${sid === 1 || sid === 4 ? 'pnl lic' : ''}" style="left:${sid === 1 || sid === 4 ? 250 : 262}px;top:${top + i * rowH}px"><span class="no">${i + 1}</span><span class="lx">${tx}</span></div>`);
      const t = bt.i0 + i * bt.istep;
      if (sid === 1) el.dataset.t = `translateZ(${(n - i) * 14}px)`;
      A.on(el, ent(st, t, i, sid === 3 ? .6 : .5), ext(st));
      sfx.push([t, 'click', -3, -.2 + i * .1]);
      st.deco(el.querySelector('.no'), t + .25, 'check');
      return [el, t];
    });
    st.cam.insertBefore(hl, its[0][0]);
    if (sid === 1 || sid === 4) hl.style.display = 'none';
    // подсветка активного пункта: едет за последним появившимся (в кинетике — пружиной и с растяжкой)
    st.fx.push(t => {
      let pos = 0, str = 0;
      for (let i = 0; i < n; i++) { const u = R(t, its[i][1], .45, sid === 3 ? 'sps' : 'ioc'); pos = i ? pos + u : u * 0; if (i && t > its[i][1] && t < its[i][1] + .3) str = Math.sin(Math.PI * cl((t - its[i][1]) / .3)); }
      hl.style.transform = `translateY(${pos * rowH}px) scaleY(${1 + (sid === 3 ? .35 * str : 0)})`; hl.style.opacity = cl((t - its[0][1]) * 4) * (st.exitAt < t ? 0 : 1);
      its.forEach(([el], i) => el.classList.toggle('on', Math.abs(pos - i) < .5));
    });
    return { sfx, strong: bt.i0 + (n - 1) * bt.istep + .6 };
  };

  /* 6. Рост: столбцы со сложным процентом и пополнениями */
  blocks.growth = (st, d, bt) => {
    const sfx = [], A = st.A, sid = st.sid, M = d.months;
    const tot = [], base = [];
    let c = d.start; for (let m = 0; m <= M; m++) { tot.push(c); base.push(c - d.add * m); c = c * (1 + d.r) + d.add; }
    const solo = d.start * Math.pow(1 + d.r, M);
    head(st, d, 0);
    if (sid !== 4) {
      const p = put(st, `<div class="pnl" style="left:110px;top:170px;width:1700px;height:830px"></div>`); A.on(p, ent(st, 0), ext(st));
      if (sid === 1) p.dataset.t = 'rotateY(-4deg)';
      const x0 = 330, x1 = 1400, y0 = 330, y1 = 860, mx = d.max, X = m => x0 + (x1 - x0) * m / M, Y = v => y1 - (y1 - y0) * v / mx, bw = (x1 - x0) / M * .62;
      let g = '';
      for (const v of d.grid) g += `<line x1="${x0 - 40}" x2="${x1 + 40}" y1="${Y(v)}" y2="${Y(v)}" class="gl"/><text x="${x0 - 60}" y="${Y(v) + 12}" text-anchor="end" class="gt">${fmt(v)} $</text>`;
      for (const m of [0, 3, 6, 9, 12]) g += `<text x="${X(m)}" y="${y1 + 54}" text-anchor="middle" class="gt">${m}</text>`;
      g += `<text x="${x1 + 40}" y="${y1 + 100}" text-anchor="end" class="gt">месяцы</text>`;
      const bars = tot.map((v, m) => `<g class="bar" data-m="${m}" style="transform-origin:${X(m)}px ${y1}px"><rect x="${X(m) - bw / 2}" y="${Y(v)}" width="${bw}" height="${Y(0) - Y(v)}" rx="10" fill="var(--neu)"/>
        <rect x="${X(m) - bw / 2}" y="${Y(base[m])}" width="${bw}" height="${Y(0) - Y(base[m])}" rx="10" fill="var(--ac)"/></g>`).join('');
      const crv = tot.map((v, m) => `${m ? 'L' : 'M'}${X(m)},${Y(v) - 22}`).join(' ');
      const svg = put(st, `<svg class="chs" width="1920" height="1080" style="left:0;top:0">${g}
        <line x1="${x0 - 40}" x2="${x1 + 40}" y1="${Y(solo)}" y2="${Y(solo)}" stroke="var(--mut)" stroke-width="4" stroke-dasharray="12 10" class="solo"/>
        ${bars}<path class="crv" d="${crv}" fill="none" stroke="var(--ink)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
        <g class="cdot"><circle r="16" fill="#fff"/><circle r="9" fill="var(--ink)"/></g></svg>`);
      if (sid === 1) svg.dataset.t = 'rotateY(-4deg) translateZ(40px)';
      A.on(svg, ent(st, .05), ext(st));
      const bs = [...svg.querySelectorAll('.bar')], crvE = svg.querySelector('.crv'), cd = svg.querySelector('.cdot'), CL = crvE.getTotalLength();
      crvE.style.strokeDasharray = `${CL} ${CL}`;
      st.fx.push(t => {
        bs.forEach((b, m) => { const u = R(t, bt.cols + m * bt.step, .5, sid === 3 ? 'sp' : (sid === 1 ? 'oq' : 'oc')); b.style.transform = `scaleY(${Math.max(.001, u)})`; b.style.opacity = cl(u * 4); });
        const cu = R(t, bt.curve, bt.cols + M * bt.step + .4 - bt.curve, 'ioc'); crvE.style.strokeDashoffset = CL * (1 - cu);
        const pt = crvE.getPointAtLength(CL * cu); cd.setAttribute('transform', `translate(${pt.x},${pt.y})`); cd.style.opacity = cu > .01 ? 1 : 0;
        const so = svg.querySelector('.solo'); so.style.opacity = R(t, bt.lab + .2, .4);
      });
      const lab = put(st, `<div class="glab tnum" style="left:${X(M) - 330}px;top:${Y(tot[M]) - 132}px;width:400px">≈ ${fmt(Math.round(tot[M] / 5) * 5)} $</div>`);
      A.on(lab, ent(st, bt.lab, 1, .5), ext(st));
      st.deco(lab, bt.lab + .4, 'circle');
      const sl = put(st, `<div class="slab2" style="left:${x1 + 56}px;top:${Y(solo) - 52}px">без пополнений<br>≈ ${fmt(Math.round(solo / 5) * 5)} $</div>`);
      A.on(sl, ent(st, bt.lab + .25, 2, .45), ext(st));
      impact(st, X(M), Y(tot[M]) - 30, bt.lab, 'var(--neu)', 14);
    } else {          // вариант 4: стопки монет каждые 2 месяца, монета = 50 $
      const ms = [0, 2, 4, 6, 8, 10, 12], sc = .6, fy = 905, x0 = 330, dx = 210;
      ms.forEach((m, k) => {
        const x = x0 + k * dx, nEnd = Math.min(20, Math.round(tot[m] / d.coin)), tS = bt.cols + k * bt.step * 2.2;
        const nf = t => t < tS ? 0 : (t < tS + .6 ? Math.min(nEnd - 1, 1 + Math.floor(cl((t - tS) / .4) * (nEnd - 1))) : nEnd);   // последняя монета — та, что падает сверху
        const sh = put(st, `<div class="cshadow s" style="left:${x - 150}px;top:${fy - 22}px"></div>`); A.on(sh, ent(st, .1), ext(st));
        const sk = stack(st, x, fy, sc, nf); A.on(sk.el, ext(st));
        flyCoin(st, x, fy - (nEnd - .5) * CO.step * sc, sc * .95, tS + .3, .3, 0, -260, 'in');
        const lb = put(st, `<div class="clab tnum ${m === 12 ? 'last' : ''}" style="left:${x - 160}px;width:320px;top:${fy - nEnd * CO.step * sc - (m === 12 ? 160 : 100)}px">${m === 12 ? '≈ ' : ''}${fmt(Math.round(tot[m] / 5) * 5)} $</div>`);
        A.on(lb, ent(st, tS + .55, k, .4), ext(st));
        const ml = put(st, `<div class="mlab" style="left:${x - 100}px;top:${fy + 40}px">${m} мес</div>`); A.on(ml, ent(st, .15 + k * .04), ext(st));
        sfx.push([tS + .6, 'tick', -6, -.5 + k * .16]);
      });
      impact(st, x0 + 6 * dx, fy - 20 * CO.step * sc - 60, bt.lab, '#FFC24A', 14);
      const sl = put(st, `<div class="slab2" style="left:${x0 - 140}px;top:330px">без пополнений через год ≈ ${fmt(Math.round(solo / 5) * 5)} $</div>`); A.on(sl, ent(st, bt.lab + .25, 2, .45), ext(st));
    }
    const lg = put(st, `<div class="leg"><span><i style="background:var(--ac)"></i>${d.legA}</span><span><i style="background:var(--neu)"></i>${d.legB}</span></div>`);
    if (sid === 4) lg.innerHTML = `<span>1 монета = ${d.coin} $</span><span class="mut">${d.legA} · ${d.legB}</span>`;
    A.on(lg, ent(st, bt.leg, 1, .45), ext(st));
    sfx.push([.05, 'pik', -8], [bt.cols, 'whoosh', -16], [bt.lab, 'pik', -4, .3, 1.1], [bt.leg, 'click', -4]);
    return { sfx, strong: bt.lab + .7 };
  };

  /* обёртка: сцена + блок + выход */
  function make(root, sid, type, data, o = {}) {
    const st = stage(root, sid, o);
    const bt = Object.assign({}, data.beats);
    st.dur = data.dur; st.exitAt = o.exit === false ? 1e9 : data.dur - .32; st.exitDur = .32;
    const r = (st.sk.blocks && st.sk.blocks[type] ? st.sk.blocks[type] : blocks[type])(st, data, bt);
    if (st.sk.post) st.sk.post(st, type, data, bt);
    return { dur: data.dur, strong: Math.min(r.strong, data.dur - .4), sfx: r.sfx.concat(o.exit === false ? [] : [[data.dur - .3, 'whoosh', -17]]), update: st.update, st };
  }
  window.KIT = { make, stage, blocks, SK, E, R, fmt, u: { Anim, ent, ext, put, head, impact, counter, motionBlurable, stack, flyCoin, candles, cl, hash, COL, CO } };
})();
