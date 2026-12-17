/* ================= слова голоса ================= */
const NRM = w => w.toLowerCase().replace(/ё/g, 'е').replace(/́/g, '').replace(/[^0-9a-zа-я]/g, '');
const ERR = [];
function at(line, sub, n = 1, end = false) {               // начало n-го слова реплики line, начинающегося с sub
  const s = NRM(sub); let k = 0;
  for (const w of WD) if (w[0] === line && w[1].startsWith(s)) { k++; if (k === n) return end ? w[3] : w[2]; }
  ERR.push(`нет слова «${sub}» (${n}) в реплике ${line}`); return LN[line][0];
}
const ae = (l, s, n = 1) => at(l, s, n, true);
const ls = l => LN[l][0], le = l => LN[l][1];

/* ================= МОНТАЖ =================
   SHOTS = [[id, старт (сек голоса voice_final), вид, параметры]]. Вид host — только в кусках HeyGen (heygen/heygen_map.json: реплики 0, 2–7, 9–10,
   12–13, 17, 21–22, 25–26, 28, 33, 36, 49–50, 57, 59, 63, 67–70, 73–75). Остальное (≈ 2/3 ролика) — графика и TradingView (tvx). */
const HOST = (crop, o = {}) => Object.assign({ crop }, o);
window.SHOTS = [
  // ---------- ХУК: первый кадр — Макс ----------
  ['h0', 0.0, 'host', HOST('wide')],
  ['g_hook', at(0, 'улетает') - .12, 'hook'],
  ['h1', ls(2) - .1, 'host', HOST('close')],
  ['h2', ls(3) - .1, 'host', HOST('wide', { cap: [['НЕ', at(3, 'перестаете')], ['ДОГОНЯТЬ', at(3, 'гоняться')], ['—', at(3, 'спокойно')], ['ЖДАТЬ', at(3, 'ждете'), 1]], capOut: 36.55 })],
  ['h3', ls(4) - .1, 'host', HOST('close')],
  ['g_blur', at(4, 'это', 2) - .1, 'blur'],
  ['h4', at(4, 'просто') + .3, 'host', HOST('wide')],
  ['g_month', at(5, 'целом') - .1, 'month'],
  ['h5', at(5, 'которая') + .2, 'host', HOST('close')],
  // ---------- УЗНАВАНИЕ, «Я МАКС», ПОДПИСКА, ПЛАН ----------
  ['h6', ls(6) - .15, 'host', HOST('wide')],
  ['h7', ls(7) - .02, 'host', HOST('close')],
  ['g_sub', ls(8) - .02, 'tvx'],
  ['p1', ls(9) - .1, 'host', HOST('sh1', { card: 'plan' })],
  ['ip1', at(9, 'потом') - .3, 'tvx'],
  ['p2', at(9, 'биткоине') - .15, 'host', HOST('sh1', { card: 'plan' })],
  ['ip2', at(9, 'чтобы') - .05, 'tvx'],
  ['p3', at(9, 'и', 2) - .2, 'host', HOST('sh1', { card: 'plan' })],
  // ---------- УРОК 1 — свеча за минуту ----------
  ['u1a', 92.0, 'host', HOST('wide')],
  ['g_candle', ls(11) - .02, 'candle'],
  ['u1b', ls(12) - .05, 'host', HOST('close')],
  ['g_buy', at(12, 'зеленая') - .25, 'candle', { buy: 1 }],
  // ---------- УРОК 2 — сигнал ----------
  ['u2a', 118.7, 'host', HOST('wide')],
  ['tv_sig', ls(14) - .04, 'tvx'],
  ['u2b', ls(17) - .03, 'host', HOST('sh1', { card: 'term', term: ['ИМБАЛАНС (FVG)', 'дырка между хвостиками 1-й и 3-й свечи: цену пролетели одним рывком'], cardIn: at(17, 'имбаланс') })],
  ['g_mirror', ls(18) - .02, 'mirror'],
  ['tv_find', at(19, 'пять') - .05, 'tvx'],
  ['u2c', ls(21) - .03, 'host', HOST('wide', { cap: [['ПАУЗА', at(21, 'паузу')], ['—', at(21, 'паузу') + .3], ['НАЙДИТЕ', at(21, 'поискать'), 1], ['САМИ', at(21, 'поискать') + .3, 1]], capOut: 181.75 })],
  // ---------- УРОК 3 — почему возвращается ----------
  ['u3a', 182.45, 'host', HOST('close')],
  ['g_why', ls(23) - .06, 'why'],
  ['u3b', ls(25) - .06, 'host', HOST('wide')],
  ['g_e4', at(25, 'дырка') - .2, 'tvx'],
  ['u3c', ls(26) - .06, 'host', HOST('close')],
  ['g_two', at(26, 'бывает') - .1, 'two'],
  // ---------- УРОК 4 — вход в 3 шага ----------
  ['u4a', 233.85, 'host', HOST('wide')],
  ['g_entry', ls(29) - .06, 'entry'],
  ['g_entry2', ls(32) - .1, 'entry', { part: 2 }],
  ['u4b', ls(33) - .06, 'host', HOST('sh1', { card: 'term', term: ['R (ЭР)', 'сколько теряете, если сработал стоп; обычно 1 % от счёта'], cardIn: at(33, 'эр') })],
  ['g_rr', ls(34) - .05, 'entry', { part: 3 }],
  ['g_size', ls(35) - .02, 'size'],
  // ---------- УРОК 5 — два примера ----------
  ['u5a', 317.9, 'host', HOST('wide')],
  ['tv_s1', ls(37) - .04, 'tvx'],
  ['tv_s2', ls(38) - .04, 'tvx'],
  ['tv_s3', ls(40) - .04, 'tvx'],
  ['tv_n1', ls(42) - .04, 'tvx'],
  ['tv_n2', ls(44) - .04, 'tvx'],
  ['tv_n3', ls(46) - .04, 'tvx'],
  ['u5b', ls(49) - .04, 'host', HOST('sh1', { card: 'tg' })],
  // ---------- УРОК 6 — как держать прибыль ----------
  ['u6a', 422.95, 'host', HOST('close')],
  ['tv_trail', ls(51) - .04, 'tvx'],
  ['g_bars', ls(54) - .3, 'bars'],
  ['g_half', ls(56) - .02, 'half'],
  // ---------- УРОК 7 — три ошибки ----------
  ['u7a', 480.0, 'host', HOST('wide')],
  ['g_err1', ls(58) - .04, 'err', { n: 1 }],
  ['tv_e1', at(58, 'вы') - .1, 'tvx'],
  ['u7b', ls(59) - .02, 'host', HOST('wide', { cap: [['СНАЧАЛА', at(59, 'где')], ['ВОЗВРАТ,', at(59, 'ждать'), 1], ['ПОТОМ', at(59, 'потом')], ['ВХОД', at(59, 'потом') + .3]], capOut: 502.95 })],
  ['g_err2', ls(60) - .03, 'err', { n: 2 }],
  ['tv_e2', at(60, 'на', 1) - .1, 'tvx'],
  ['g_err3', ls(61) - .03, 'err', { n: 3 }],
  ['g_minute', at(61, 'на', 1) - .1, 'minute'],
  ['g_fee', ls(62) - .02, 'fee'],
  ['u7c', ls(63) - .03, 'host', HOST('close')],
  ['g_novm', ls(64) - .02, 'novm'],
  ['g_stats', ls(65) - .02, 'stats'],
  ['u7d', ls(67) - .02, 'host', HOST('wide', { cap: [['ДЫРКИ', at(67, 'берете')], ['—', at(67, 'берете') + .3], ['ПО', at(67, 'только'), 1], ['ДВИЖЕНИЮ', at(67, 'ту'), 1]], capOut: 576.4 })],
  // ---------- ИТОГ ----------
  ['f1', 576.9, 'host', HOST('sh1', { card: 'rules' })],
  ['f2', ls(70) - .1, 'host', HOST('close')],
  ['tv_task', 597.5, 'tvx'],
  ['g_demo', ls(72) - .04, 'democard'],
  ['f3', ls(73) - .06, 'host', HOST('wide')],
  ['f4', ls(74) - .06, 'host', HOST('sh1', { card: 'next' })],
  ['g_end', 643.25, 'endcard'],
];
// вставки без голоса: [секунда голоса, длительность (сек исходной скорости), кадр]. Заставки уроков — ровно на старт следующего куска.
window.GAPS = [
  [92.0, 2.4, 'z1'], [118.7, 2.4, 'z2'], [182.45, 2.4, 'z3'], [233.85, 2.4, 'z4'], [317.9, 2.4, 'z5'], [422.95, 2.4, 'z6'], [480.0, 2.4, 'z7'],
  [576.9, 5.6, 'g_all'],
];
window.GAPSHOTS = {
  z1: ['zast', { n: 1, t: 'СВЕЧА<br>ЗА МИНУТУ', ic: 'candle' }], z2: ['zast', { n: 2, t: 'СИГНАЛ:<br>ТРИ СВЕЧИ', ic: 'three' }],
  z3: ['zast', { n: 3, t: 'ПОЧЕМУ ЦЕНА<br>ВОЗВРАЩАЕТСЯ', ic: 'back' }], z4: ['zast', { n: 4, t: 'ВХОД<br>В 3 ШАГА', ic: 'steps' }],
  z5: ['zast', { n: 5, t: 'ДВА ПРИМЕРА<br>НА БИТКОИНЕ', ic: 'btc' }], z6: ['zast', { n: 6, t: 'КАК ДЕРЖАТЬ<br>ПРИБЫЛЬ', ic: 'ladder' }],
  z7: ['zast', { n: 7, t: 'ТРИ ОШИБКИ', ic: 'err' }],
  g_all: ['allrules', { gap: 5.6 }],
};
window.END = 643.25 + 15.0;
window.TG_LINK = true;                      // «ССЫЛКА В ОПИСАНИИ» на вставке Telegram и на плашке (решение владельца 13.12)

(() => { for (let i = 1; i < SHOTS.length; i++) if (!(SHOTS[i][1] > SHOTS[i - 1][1])) ERR.push(`порядок: ${SHOTS[i][0]} (${SHOTS[i][1]}) ≤ ${SHOTS[i - 1][0]}`); })();

/* ================= ЗВУКИ: snd(t голоса, вид, дБ, панорама, высота). В вставках без голоса t — от начала вставки (GAP) ================= */
window.AUD = []; let CURGAP = null, CUREND = 1e9;
const snd = (t, k, db = 0, pan = 0, p = 1) => { if (t < T0 - .01 || t >= CUREND) return; window.AUD.push([+t.toFixed(3), k, db, pan, p, CURGAP]); };
const CAPCLK = t => snd(t - .05, 'click', 10);
const MARK = t => snd(t, 'file:marker_swipe:0:0.55', -24);
const CIRC = t => snd(t, 'file:marker_circle:0:0.6', -24);
const COIN = t => snd(t, 'file:money_coin_ping:0:0.8', -20);
const KEY = t => snd(t, 'file:keyboard_key:0:0.25', -24);

/* ================= ДВИЖОК ================= */
const Q = new URLSearchParams(location.search);
let SID = Q.get('s') || 'h0';
let T0 = +(Q.get('t0') ?? 0);
const fr = t => ((t - T0) * 30).toFixed(2);
const A = (k, t, du, ea = 'outCubic', ...r) => `${k} ${fr(t)} ${du} ${ea} ${r.join(' ')}`.trim();
const EZ = { lin: u => u, io: G.E.inOutCubic, out: G.E.outCubic, in: G.E.inCubic };
function kv(keys, t) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) { const [a, va] = keys[i], [b, vb, ea] = keys[i + 1]; if (t <= b) return va + (vb - va) * (EZ[ea] || EZ.io)((t - a) / Math.max(1e-6, b - a)); }
  return keys[keys.length - 1][1];
}
function KF(root) {
  const t = T0 + G.F / 30;
  root.querySelectorAll('[data-k]').forEach(el => {
    const k = el._k || (el._k = JSON.parse(el.dataset.k));
    if (k.op) el.style.opacity = kv(k.op, t);
    if (k.s || k.tx || k.ty || k.rot) el.style.transform = `${el.dataset.t || ''} translate(${k.tx ? kv(k.tx, t) : 0}px,${k.ty ? kv(k.ty, t) : 0}px) scale(${k.s ? kv(k.s, t) : 1}) rotate(${k.rot ? kv(k.rot, t) : 0}deg)`;
    if (k.w) el.style.width = kv(k.w, t) + '%';
    if (k.h) el.style.height = kv(k.h, t) + '%';
    if (k.bl) el.style.filter = `blur(${kv(k.bl, t)}px)`;
  });
  root.querySelectorAll('[data-grow]').forEach(el => {
    if (el._h === undefined) { const cs = getComputedStyle(el); el._h = el.offsetHeight; el._pt = parseFloat(cs.paddingTop); el._pb = parseFloat(cs.paddingBottom); el.style.overflow = 'hidden'; }
    const e = G.P((+el.dataset.grow - T0) * 30 - 2, 10, 'inOutCubic');
    el.style.height = (el._h * e) + 'px'; el.style.paddingTop = (el._pt * e) + 'px'; el.style.paddingBottom = (el._pb * e) + 'px';
  });
}
const K = o => `data-k='${JSON.stringify(o)}'`;
function camKeys(keys) {
  const s = keys.map(k => [k[0], k[1], k[4]]), tx = keys.map(k => [k[0], -(k[2] - 960) * k[1], k[4]]), ty = keys.map(k => [k[0], -(k[3] - 540) * k[1], k[4]]);
  return K({ s, tx, ty });
}
const drift = (t0, t1, s1 = 1.03) => camKeys([[t0, 1.0, 960, 540], [t1, s1, 960, 540, 'lin']]);
const shotEnd = id => { const i = SHOTS.findIndex(s => s[0] === id); return i >= 0 && i + 1 < SHOTS.length ? SHOTS[i + 1][1] : END; };
const ex = (t = 'ПРИМЕР') => `<span class="ex">${t}</span>`;
const U = (t, du = 9, amt = 26) => `data-a="${A('up', t, du, 'outCubic', amt)}"`;
const POP = (t, du = 9, amt = .6) => `data-a="${A('pop', t, du, 'outBack', amt)}"`;
const FADE = (t, du = 8) => `data-a="${A('fade', t, du)}"`;
const LEFT = (t, du = 11, amt = 90) => `data-a="${A('left', t, du, 'outCubic', amt)}"`;
const CHK = `<svg width="46" height="46" viewBox="0 0 54 54"><path d="M12 28l10 10 20-22" stroke="#fff" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const XX = `<svg width="40" height="40" viewBox="0 0 54 54"><path d="M14 14l26 26M40 14L14 40" stroke="#fff" stroke-width="8" stroke-linecap="round"/></svg>`;
const nf = (v, d = 0) => v.toLocaleString('ru-RU', { minimumFractionDigits: d, maximumFractionDigits: d }).replace(/ /g, ' ');
const PERSON = c => `<svg class="ppl" viewBox="0 0 46 60"><circle cx="23" cy="14" r="11" fill="${c}"/><path d="M3 58c0-14 9-24 20-24s20 10 20 24z" fill="${c}"/></svg>`;
const cl01 = x => Math.max(0, Math.min(1, x));

/* слайд: карточка на весь экран, строки по центру. rows: [{eq:[[txt,t,cls],..], cls, snd}, {h:html, t}] */
function slide(root, o) {
  const t0 = o.t0 ?? T0, t1 = o.t1 ?? shotEnd(SID);
  if (o.sound !== false) snd(t0 + .02, 'pik', -8);
  const rows = (o.rows || []).map(r => {
    if (r.eq) return `<div class="eq ${r.cls || ''}" style="${r.st || ''}">${r.eq.map(([txt, t, c]) => { if (r.snd !== false && t > t0 + .1 && !/^[÷×=+−<≥→≈(),]$/.test(txt.trim())) snd(t, 'click', -3); return `<span class="${c || 'n'}" ${U(t, 8, 26)}>${txt}</span>`; }).join('')}</div>`;
    return `<div style="${r.st || ''}" ${r.t !== undefined ? U(r.t, 9, 24) : ''}>${r.h}</div>`;
  }).join('');
  root.innerHTML = `<div class="bg"></div><div class="cam" ${o.cam || drift(t0, t1, 1.03)}><div class="card big" ${o.enter === 'none' ? '' : `data-a="${A(o.enter || 'pop', t0 + .01, 8, 'outCubic', o.enter === 'up' ? 50 : .95)}"`}>
    ${o.kick ? `<div class="abs" style="left:90px;top:64px"><span class="kick">${o.kick}</span></div>` : ''}
    ${o.ex !== false ? `<div class="abs" style="left:${o.exl ?? 90}px;bottom:56px">${ex(o.ex || 'ПРИМЕР')}</div>` : ''}
    <div class="sl ${o.top ? 'top' : ''}" style="${o.slst || ''}">${rows}</div>${o.extra || ''}</div></div>`;
}
/* светлая карточка-термин внутри графики (тот же вид, что карточка у ведущего) */
function ltc(w, d, t, o = {}) {
  if (t > T0 + .05) snd(t, 'click', 2, -.5);
  const op = o.tOut ? K({ op: [[0, 1], [o.tOut, 1], [o.tOut + .25, 0, 'lin']] }) : '';
  return `<div class="abs" style="left:${o.x ?? 64}px;top:${o.y ?? 236}px;width:${o.w ?? 520}px;z-index:5" ${op}><div class="ltc" ${t > T0 + .05 ? LEFT(t) : ''}>
    <div class="top">ТЕРМИН</div><div class="h nw" style="font-size:${o.fs ?? 52}px">${w}</div><div class="d">${d}</div></div></div>`;
}

/* ================= выпуск 5: общие куски ================= */
const CARD = (inner, o = {}) => `<div class="bg"></div><div class="cam" ${o.cam || drift(T0, shotEnd(SID), o.z ?? 1.03)}><div class="card big" ${o.enter === 'none' ? '' : `data-a="${A('pop', T0 + .01, 8, 'outCubic', .95)}"`}>
    ${o.kick ? `<div class="abs" style="left:90px;top:64px"><span class="kick">${o.kick}</span></div>` : ''}
    ${o.ex ? `<div class="abs" style="left:90px;bottom:56px">${ex(o.ex)}</div>` : ''}${inner}</div></div>${o.outer || ''}`;
const NOCARD = (inner, o = {}) => `<div class="bg"></div><div class="cam" ${o.cam || drift(T0, shotEnd(SID), o.z ?? 1.03)}>${inner}</div>${o.outer || ''}`;
const GRN = '#22C55E', RED = '#EF4444', TEAL = '#00C2A8', TEALD = '#00957F', NEU = '#6D5EF6', INK = '#0E1116', GRY = '#98A1AE';
const OUT = (t, du = 7) => `${A('out', t, du, 'lin', 0)}`;
const DA = (...a) => `data-a="${a.filter(Boolean).join('; ')}"`;
/* рисованная свечная схема стиля A: координаты — пиксели внутри контейнера; Y(p) — цена → y */
function sch(o) {
  const Y = p => o.y0 - (p - o.p0) * o.k, X = i => o.x0 + i * o.dx, W = o.w ?? Math.round(o.dx * .62);
  const S = {
    Y, X, W,
    cand(i, op, hi, lo, cl, t, m = {}) {
      const col = m.col || (cl >= op ? GRN : RED), x = X(i), yt = Y(hi), yb = Y(lo), bt = Y(Math.max(op, cl)), bb = Y(Math.min(op, cl));
      const grow = m.grow ? `growy ${fr(t)} ${m.grow} outCubic` : (t > T0 + .02 ? `up ${fr(t)} 7 outCubic 18` : '');
      const og = m.grow ? (cl >= op ? '50% 100%' : '50% 0%') : '50% 50%';
      const fade = m.tOut ? `; ${OUT(m.tOut)}` : '';
      return `<div class="cd" style="left:${x - W / 2}px;top:${yt}px;width:${W}px;height:${yb - yt}px;transform-origin:${og};${m.st || ''}" ${grow || fade ? `data-a="${grow}${fade}"` : ''}>
        <div class="wk" style="top:0;height:100%;background:${col};opacity:${m.op ?? 1}"></div><div class="bd" style="top:${bt - yt}px;height:${Math.max(5, bb - bt)}px;background:${col};opacity:${m.op ?? 1}"></div></div>`;
    },
    // пунктир от хвостика вправо
    dash(x, p, len, t, m = {}) { return `<div class="dl" style="left:${x}px;top:${Y(p) - 2}px;width:${len}px;border-color:${m.col || TEALD}" data-a="growx ${fr(t)} ${m.du ?? 10} inOutSine${m.tOut ? '; ' + OUT(m.tOut) : ''}"></div>`; },
    // зона-дырка
    zone(x, pLo, pHi, w, t, m = {}) { return `<div class="gz" style="left:${x}px;top:${Y(pHi)}px;width:${w}px;height:${Y(pLo) - Y(pHi)}px;transform-origin:left;${m.st || ''}" data-a="growx ${fr(t)} ${m.du ?? 12} inOutSine${m.tOut ? '; ' + OUT(m.tOut) : ''}"></div>`; },
    hline(x, p, w, col, t, m = {}) { return `<div class="abs" style="left:${x}px;top:${Y(p) - (m.th ?? 5) / 2}px;width:${w}px;height:0;border-top:${m.th ?? 5}px ${m.dash ? 'dashed' : 'solid'} ${col};transform-origin:left" data-a="growx ${fr(t)} ${m.du ?? 10} inOutSine${m.tOut ? '; ' + OUT(m.tOut) : ''}"></div>`; },
    lab(x, p, html, t, m = {}) { return `<div class="abs nw" style="left:${x}px;top:${Y(p) + (m.dy ?? -22)}px;${m.st || ''}" ${t > T0 + .02 ? `data-a="up ${fr(t)} 8 outCubic 16${m.tOut ? '; ' + OUT(m.tOut) : ''}"` : (m.tOut ? `data-a="${OUT(m.tOut)}"` : '')}>${html}</div>`; },
  };
  return S;
}
const pillH = (txt, bg, fg, fs = 34) => `<span class="mk" style="position:static;display:inline-block;background:${bg};color:${fg};font-size:${fs}px">${txt}</span>`;
const CUR = `<svg width="44" height="58" viewBox="0 0 44 58" style="filter:drop-shadow(0 4px 8px rgba(0,0,0,.45))"><path d="M4 3 L4 46 L15 36 L23 54 L31 50 L23 33 L38 33 Z" fill="#fff" stroke="#0E1116" stroke-width="3" stroke-linejoin="round"/></svg>`;
// курсор в рисовках: keys [[t, x, y]], клики — список времён
function curH(keys, clicks = [], tOut) {
  const tx = keys.map(k => [k[0], k[1], 'io']), ty = keys.map(k => [k[0], k[2], 'io']);
  const sh = [[keys[0][0] - .3, 0], [keys[0][0] - .05, 1]];
  if (tOut) sh.push([tOut, 1], [tOut + .25, 0]);
  clicks.forEach(t => snd(t, 'click', 2));
  const sc = clicks.length ? [[0, 1], ...clicks.flatMap(t => [[t - .08, 1], [t, .84], [t + .14, 1]])] : null;
  return `<div class="abs" style="left:0;top:0;z-index:20" ${K({ tx, ty, op: sh, ...(sc ? { s: sc } : {}) })}>${CUR}</div>`;
}

/* ================= ВЕДУЩИЙ: слой поверх ================= */
const PLANE = `<svg viewBox="0 0 24 24"><path fill="#fff" d="M21.9 3.3 2.7 10.7c-1.3.5-1.3 1.3-.2 1.6l4.9 1.5 1.9 5.8c.2.6.4.9.9.9.4 0 .6-.2.9-.4l2.4-2.3 5 3.7c.9.5 1.6.2 1.8-.9l3.3-15.4c.3-1.4-.5-2-1.6-1.5zM8.7 13.6l10.4-6.6c.5-.3 1-.1.6.2l-8.9 8-.3 3.8-1.8-5.4z"/></svg>`;
// плашка Telegram въезжает на первом плане с ведущим и после графики длиннее 15 с; иначе стоит сразу
function tgSlide(id) {
  const i = SHOTS.findIndex(s => s[0] === id);
  let j = i - 1; while (j >= 0 && SHOTS[j][2] !== 'host') j--;
  if (j < 0) return true;
  const a = SHOTS[j + 1][1], b = SHOTS[i][1];
  const gaps = GAPS.filter(g => g[0] >= a - 1e-6 && g[0] <= b + 1e-6).reduce((s, g) => s + g[1], 0);
  return j + 1 < i && (b - a + gaps) > 15;
}
function buildHost(root, id, o) {
  let h = '';
  if (o.card === 'term') h += termCard(o.term, o.cardIn);
  if (o.card === 'plan') h += planCard();
  if (o.card === 'tg') h += tgCard();
  if (o.card === 'next') h += nextCard();
  if (o.card === 'rules') h += rulesCard();
  const sl = tgSlide(id);
  h += `<div class="cps" ${sl ? `data-a="${A('left', T0 + .2, 10, 'outCubic', 30)}"` : ''}><div class="cpr"><div class="t">ПОДПИСЫВАЙТЕСЬ<br>НА МОЙ TELEGRAM</div>${PLANE}</div>${TG_LINK ? '<div class="s">ССЫЛКА В ОПИСАНИИ</div>' : ''}</div>`;
  if (o.cap) {
    CAPCLK(o.cap[0][1]);
    h += `<div class="kb">` + o.cap.map(([w, t, y], i) => `<span class="${y ? 'y' : ''}" data-a="${A('up', t, 8, 'outCubic', 36)}; ${A('out', o.capOut + i * 4 / 30, 6, 'lin', 0)}">${w}</span>`).join('') + `</div>`;
  }
  root.innerHTML = h;
}
function termCard([w, d], tin) {
  const first = tin > T0 + .05;
  if (first) snd(tin, 'click', 2, -.5);
  const fs = Math.min(56, Math.floor(450 / (w.length * .74)));
  return `<div class="sc"><div class="pp" ${first ? `data-a="${A('left', tin, 11, 'outCubic', 90)}"` : ''}><div class="top">ТЕРМИН</div><div class="h nw" style="font-size:${fs}px">${w}</div><div class="d" ${first ? `data-a="${A('fade', tin + .25, 8)}"` : ''}>${d}</div></div></div>`;
}
function planCard() {
  const tR = at(9, 'биткоине') - .15 + .12;        // после врезки ip1
  const items = [['СВЕЧА ЗА МИНУТУ', at(9, 'минута')], ['СИГНАЛ: ТРИ СВЕЧИ', at(9, 'сам')], ['ПОЧЕМУ ЦЕНА ВОЗВРАЩАЕТСЯ', at(9, 'почему')], ['ВХОД В 3 ШАГА', at(9, 'как')],
    ['ДВА ПРИМЕРА НА БИТКОИНЕ', tR], ['КАК ДЕРЖАТЬ ПРИБЫЛЬ', at(9, 'как', 2)], ['ТРИ ОШИБКИ', at(9, 'три')]];
  items.forEach(([, t]) => snd(t, 'click', 2, -.5));
  return `<div class="sc pl" style="width:780px;top:120px"><div class="pp" data-a="${A('left', ls(9) + .05, 11, 'outCubic', 90)}"><div class="top">ПЛАН · 7 УРОКОВ</div>
    ${items.map(([tx, t], i) => `<div class="it" style="padding:13px 30px 12px;${i ? '' : 'border-top:none'}" ${i ? `data-grow="${t}"` : ''} ${U(t, 10, 26)}>
      <div class="no" style="width:48px;height:48px;font-size:24px;position:relative">${i + 1}</div><div class="tt nw" style="font-size:34px;position:relative;align-self:center">${tx}</div></div>`).join('')}</div></div>`;
}
function tgCard() {
  const t = T0 + .15; snd(t, 'click', 0, -.5); snd(t + .4, 'click', 2, -.5); snd(t + .8, 'pik', -10, -.5);
  return `<div class="ph" style="left:70px;top:120px" data-a="${A('left', t, 12, 'outCubic', 120)}"><div class="scr"><div class="isl"></div>
    <div class="av" style="background:none"><img src="../tg/avatar_tw_1024.png" style="width:100%;height:100%;border-radius:50%;display:block"></div><div class="nm">ТРЕЙДВОКЕР</div><div class="sub">канал</div>
    <div class="btn" ${POP(t + .4, 9, .8)}>ПОДПИСАТЬСЯ</div>
    <div class="about" ${U(t + .55, 9, 20)}><small>О канале</small><b>Финансы и крипта <i>простым языком</i></b></div>
    <div class="tags" ${U(t + .7, 9, 20)}><span>#биткоин</span><span>#рынки</span><span>#новости</span></div></div></div>
    ${TG_LINK ? `<div class="lnk" style="left:40px;top:924px;width:460px" ${U(t + .8, 9, 24)}>ССЫЛКА В ОПИСАНИИ</div>` : ''}`;
}
function nextCard() {
  const t = at(74, 'расскажу'); snd(t, 'click', 2, -.5);
  return `<div class="sc" style="width:600px;top:240px"><div class="pp" data-a="${A('left', t - .1, 11, 'outCubic', 90)}"><div class="top">СЛЕДУЮЩИЙ УРОК</div>
    <div class="h">ДНЕВНИК<br>СДЕЛОК</div><div class="d">как записывать дырки, чтобы через месяц видеть, что работает</div></div></div>`;
}
const RULES = [['Большая свеча → хвостики соседей не касаются → <b>дырка</b>'], ['Ждём <b>возврата</b> в дырку'], ['Свеча закрылась за дыркой в нашу сторону → <b>вход</b>'],
  ['<b>Стоп</b> за всей дыркой, <b>цель 1 : 2</b>'], ['½ на цели, ½ — стоп за новыми дырками'], ['Только <b>по направлению</b> 4 ч, не на минутках']];
function rulesCard() {
  const lit = [[1, at(69, 'ждем'), at(69, 'стоп')], [3, at(69, 'стоп'), at(69, 'берем')], [5, at(69, 'берем'), le(69) + .4]];
  lit.forEach(([, t]) => snd(t, 'click', 0, -.5));
  return `<div class="sc rls" style="width:780px;top:150px"><div class="pp" data-a="${A('left', T0 + .1, 11, 'outCubic', 90)}"><div class="top">СИГНАЛ ЦЕЛИКОМ</div>
    ${RULES.map(([tx], i) => { const L = lit.find(l => l[0] === i);
      return `<div class="it" style="${i ? '' : 'border-top:none'}">${L ? `<div class="abs" style="inset:0;background:#FFF6CC" ${K({ op: [[0, 0], [L[1] - .1, 0], [L[1] + .15, 1], [L[2] - .1, 1], [L[2] + .15, 0]] })}></div>` : ''}
      <div class="no" style="position:relative">${i + 1}</div><div class="tt" style="position:relative;font-weight:600;font-family:Inter;font-size:30px">${tx.replace(/<b>/g, '<b style="font-weight:800">')}</div></div>`; }).join('')}</div></div>`;
}

/* ================= ГРАФИКА (стиль A) ================= */
// хук: купили на огромной зелёной свече — самый верх — стоп — цена ушла без вас
function buildHook(root) {
  const tUp = at(0, 'улетает'), tK = at(0, 'пару'), tKr = at(0, 'кричит'), tJ = at(0, 'жми'), tR = at(1, 'разворачивается'), tV = at(1, 'верх'),
    tS = at(1, 'выбивает'), tG = at(1, 'уходит'), tB = at(1, 'без');
  const S = sch({ x0: 170, dx: 74, y0: 800, p0: 94, k: 22.5, w: 46 });
  const D = [[100.5, 101.2, 99.6, 100.0], [100.0, 100.9, 99.4, 100.6], [100.6, 101.5, 100.1, 101.1], [101.1, 101.4, 99.9, 100.3], [100.3, 101.0, 99.7, 100.8],
    [100.8, 101.6, 100.4, 100.6], [100.6, 101.3, 100.0, 101.0], [101.0, 101.1, 100.0, 100.4], [100.4, 101.2, 100.1, 101.0]];
  let h = D.map((c, i) => S.cand(i, ...c, T0 - 1)).join('');
  h += S.cand(9, 101.0, 116.8, 100.7, 116.0, tUp, { grow: 22 });
  const rev = [[10, 116.0, 116.3, 112.6, 113.0, tR + .05], [11, 113.0, 113.6, 109.2, 109.6, tR + .7], [12, 109.6, 110.4, 106.3, 107.4, tS - .15]];
  const up = [[13, 107.4, 110.8, 107.0, 110.4, tG], [14, 110.4, 114.2, 110.0, 113.8, tG + .4], [15, 113.8, 118.0, 113.4, 117.6, tG + .8], [16, 117.6, 121.6, 117.2, 121.0, tG + 1.2]];
  rev.forEach(r => { h += S.cand(r[0], r[1], r[2], r[3], r[4], r[5], { grow: 9 }); snd(r[5], 'tick', -8); });
  up.forEach(r => { h += S.cand(r[0], r[1], r[2], r[3], r[4], r[5], { grow: 9 }); snd(r[5], 'tick', -9); });
  snd(tUp + .05, 'pik', -6, 0, 1.2); snd(tK, 'click', -2); snd(tKr, 'pik', -8); snd(tV, 'click', 0); snd(tS, 'thud', -6, 0, .9); snd(tB, 'click', -2);
  const xe = S.X(9);
  h += `<div class="abs nw" style="left:${xe + 46}px;top:${S.Y(113.5)}px" data-a="${A('up', tK, 9, 'outCubic', 20)}; ${OUT(tR - .1)}">${pillH('+2 000 $ за час', '#E9F9EF', '#15924A', 40)}</div>`;
  // кнопка КУПИТЬ и курсор
  h += `<div class="abs" style="left:1330px;top:150px" data-a="${A('pop', tKr - .1, 9, 'outBack', .8)}; ${OUT(tJ + 1.1, 8)}"><div style="position:relative;font:900 46px 'Mont';color:#fff;background:${GRN};border-radius:22px;padding:22px 44px 20px;box-shadow:0 14px 34px rgba(34,197,94,.35)" ${K({ s: [[0, 1], [tJ - .06, 1], [tJ, .9], [tJ + .16, 1]] })}>КУПИТЬ</div></div>`;
  h += curH([[tKr + .2, 1640, 420], [tJ - .1, 1420, 196], [tJ + .7, 1440, 230]], [tJ], tJ + 1.4);
  // вход
  h += `<div class="abs" style="left:${xe - 15}px;top:${S.Y(116) - 15}px;width:30px;height:30px;border-radius:50%;background:${NEU};box-shadow:0 0 0 7px #fff,0 6px 18px rgba(14,17,22,.3)" ${POP(tJ + .15, 9, .3)}></div>`;
  h += S.hline(xe, 116, 1150, NEU, tJ + .2, { dash: 1, th: 4, du: 12 });
  h += S.lab(xe - 210, 116, pillH('ВХОД', NEU, '#fff', 34), tJ + .25, { dy: -30 });
  // самый верх
  h += `<div class="abs" style="left:${xe - 70}px;top:${S.Y(116) - 70}px;width:140px;height:140px;border-radius:50%;border:7px solid #FFD60A" ${POP(tV, 10, .6)}></div>`;
  h += S.lab(xe + 90, 117.6, pillH('купили самый верх', '#FFF6CC', INK, 36), tV + .1, { dy: -40 });
  // стоп
  h += S.hline(S.X(7), 107, 1000, RED, tJ + .5, { th: 5, du: 12 });
  h += S.lab(S.X(7) - 10, 107, `<span style="font:800 32px Mont;color:${RED}">стоп</span>`, tJ + .6, { dy: -46 });
  h += S.lab(S.X(12) + 40, 106, pillH('выбило: −1 R', RED, '#fff', 38), tS + .1, { dy: 10 });
  // без вас
  h += `<svg class="abs" style="left:0;top:0;overflow:visible" width="1700" height="940"><path d="M${S.X(13)},${S.Y(108)} C${S.X(14)},${S.Y(112)} ${S.X(15) - 20},${S.Y(119)} ${S.X(16) + 30},${S.Y(122.2)}" fill="none" stroke="#98A1AE" stroke-width="6" stroke-dasharray="14 12" stroke-linecap="round" data-a="${A('draw', tB - .3, 14, 'inOutSine')}"/></svg>`;
  h += S.lab(S.X(16) + 50, 121.2, `<span style="font:italic 700 50px Inter;color:#5B6472">без вас</span>`, tB, { dy: -40 });
  const cam = camKeys([[T0, 1.14, 760, 560], [tUp + .8, 1.12, 760, 500], [tJ - .5, 1.04, 960, 470], [tR - .2, 1.04, 980, 480], [tS + .4, 1.1, 1040, 560], [tG - .3, 1.05, 1000, 480], [shotEnd(SID), 1.03, 980, 470, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'ПРИМЕР' });
}
// хук: размытая карточка «этот сигнал» — ответ не выдаём
function buildBlur(root) {
  const t3 = at(4, 'три'), tW = at(4, 'видели');
  snd(T0 + .03, 'pik', -6, 0, 1.1); snd(t3, 'click', 0);
  const S = sch({ x0: 640, dx: 210, y0: 760, p0: 0, k: 34, w: 120 });
  const c = S.cand(0, 2, 4.5, 1.2, 4, T0 - 1) + S.cand(1, 4, 15, 3.6, 14.2, T0 - 1) + S.cand(2, 14.2, 16.4, 9.2, 15.4, T0 - 1);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;filter:blur(15px);opacity:.85">${c}</div>
    <div class="abs nw" style="left:0;right:0;top:110px;text-align:center;font:900 92px 'Mont'" ${U(T0 + .1, 9, 30)}>ЭТОТ СИГНАЛ</div>
    <div class="abs nw" style="left:0;right:0;top:470px;text-align:center" ${POP(t3, 10, .6)}><span class="pill yl" style="font-size:52px;padding:18px 38px;box-shadow:0 20px 50px rgba(14,17,22,.25)">три свечи</span></div>
    <div class="abs nw aux" style="left:0;right:0;top:620px;text-align:center" ${U(tW, 9, 20)}>вы их видели сто раз</div>`, { z: 1.05 });
}
// хук: месяц биткоина — разница (не выдаём)
function buildMonth(root) {
  const tM = at(5, 'месяце'), tB = at(5, 'биткоина');
  snd(T0 + .03, 'pik', -8); snd(tB, 'click', -2, -.3); snd(tB + .25, 'click', -2, .3);
  const days = [...Array(30)].map((_, i) => `<span style="display:inline-block;width:46px;height:46px;border-radius:10px;margin:5px;background:${i % 7 === 5 || i % 7 === 6 ? '#B7EDE4' : '#DDE2EA'}" ${POP(T0 + .08 + i * .022, 5, .4)}></span>`).join('');
  const q = (x, t) => `<div class="box3" style="position:absolute;left:${x}px;top:520px;width:420px;height:300px;display:grid;place-items:center" ${U(t, 9, 40)}>
    <span style="font:900 170px 'Mont';color:#C9CED6">?</span></div>`;
  for (let i = 0; i < 8; i++) snd(T0 + .08 + i * .08, 'tick', -16);
  root.innerHTML = NOCARD(`<div class="abs" style="left:0;right:0;top:96px;text-align:center"><span class="kick" style="font-size:34px">1 МЕСЯЦ · ЧАСОВОЙ БИТКОИН</span></div>
    <div class="abs" style="left:560px;top:200px;width:800px;text-align:center">${days}</div>${q(500, tB)}${q(1000, tB + .25)}
    <div class="abs nw" style="left:930px;top:640px;font:900 64px 'Mont';color:#98A1AE" ${FADE(tB + .3, 8)}>vs</div>`, { z: 1.05 });
}
// урок 1: свеча
function buildCandle(root, o) {
  const buy = !!o.buy;
  const S = sch({ x0: 720, dx: 420, y0: 800, p0: 0, k: 50, w: 150 });
  const tC = at(11, 'каждая'), tH = at(11, 'один'), tT = at(11, 'тело'), tN = at(11, 'начала'), tZ = at(11, 'закончила'), tTe = at(11, 'тени'), tX = at(11, 'хвостики'),
    tZa = at(11, 'заносило'), tNo = at(11, 'но'), tUd = at(11, 'удержалась');
  const tP = buy ? at(12, 'покупатели') : 0, tKr = buy ? at(12, 'красная') : 0;
  if (!buy) { snd(tC, 'pik', -6); snd(tH, 'click', -2); snd(tT, 'click', 0); snd(tN, 'click', -3); snd(tZ, 'click', -3); snd(tTe, 'click', 0); snd(tZa, 'click', -3); snd(tNo, 'pik', -6); }
  else { snd(tP, 'click', 0, -.3); snd(tKr, 'click', 0, .3); }
  const g = [2, 13.5, 0.6, 11.2], r = [11.2, 12.6, 1.6, 3.4];
  let h = S.cand(0, ...g, buy ? T0 - 5 : tC, buy ? {} : { grow: 14 });
  const xg = S.X(0), xr = S.X(1), hw = S.W / 2;
  // тело: подсветка + подписи
  if (!buy) h += `<div class="abs" style="left:${xg - hw - 14}px;top:${S.Y(11.2) - 14}px;width:${S.W + 28}px;height:${S.Y(2) - S.Y(11.2) + 28}px;border:6px solid #FFD60A;border-radius:16px" data-a="${A('pop', tT, 9, 'outBack', .9)}; ${OUT(tTe - .1)}"></div>`;
  h += S.lab(xg - hw - 330, 2, `<span class="lbl" style="position:static;color:#3A3F47">НАЧАЛО ЧАСА →</span>`, buy ? T0 - 5 : tN, { dy: -24 });
  h += S.lab(xg - hw - 315, 11.2, `<span class="lbl" style="position:static;color:#3A3F47">КОНЕЦ ЧАСА →</span>`, buy ? T0 - 5 : tZ, { dy: -24 });
  // тени
  const wk = (x, p0, p1, t) => `<div class="abs" style="left:${x - 12}px;top:${S.Y(p1) - 8}px;width:24px;height:${S.Y(p0) - S.Y(p1) + 16}px;border-radius:12px;border:5px solid ${TEAL}" data-a="${A('pop', t, 9, 'outBack', .8)}; ${OUT(tNo - .1)}"></div>`;
  if (!buy) h += wk(xg, 11.2, 13.5, tTe) + wk(xg, .6, 2, tTe + .15);
  if (!buy) h += S.lab(xg + hw + 30, 13.5, `<span class="lbl" style="position:static;color:${TEALD}">← ТЕНЬ: сюда заносило</span>`, tZa, { dy: -22, tOut: tNo - .1 });
  // 1 свеча = 1 час
  if (!buy) h += `<div class="abs nw" style="left:90px;top:64px" ${U(tH, 9, 20)}><span class="kick">1 СВЕЧА = 1 ЧАС</span></div>`;
  // красная свеча
  h += S.cand(1, ...r, buy ? T0 - 5 : tNo, buy ? {} : { grow: 12 });
  h += S.lab(xr + hw + 30, 11.2, `<span class="lbl" style="position:static;color:#3A3F47">← НАЧАЛО</span>`, buy ? T0 - 5 : tNo + .4, { dy: -24 });
  h += S.lab(xr + hw + 30, 3.4, `<span class="lbl" style="position:static;color:#3A3F47">← КОНЕЦ</span>`, buy ? T0 - 5 : tUd, { dy: -24 });
  if (buy) {
    h += S.lab(xg - 180, 0, `<span class="pill gn" style="font-size:42px;width:360px;text-align:center;display:inline-block">ПОКУПАТЕЛИ</span>`, tP, { dy: 28 });
    h += S.lab(xr - 180, 0, `<span class="pill rd" style="font-size:42px;width:360px;text-align:center;display:inline-block">ПРОДАВЦЫ</span>`, tKr, { dy: 28 });
    h += `<div class="abs nw" style="left:0;right:0;top:64px;text-align:center" ${U(T0 + .1, 9, 20)}><span class="kick">КТО ЗА ЭТОТ ЧАС БЫЛ СИЛЬНЕЕ</span></div>`;
  }
  const term = buy ? '' : ltc('ТЕНЬ (ХВОСТИК)', 'куда цену заносило за время свечи, но там она не удержалась', tX, { x: 1290, y: 230, w: 520, fs: 46 });
  const cam = buy ? camKeys([[T0, 1.0, 960, 560], [shotEnd(SID), 1.04, 960, 580, 'lin']]) :
    camKeys([[T0, 1.12, 760, 520], [tT - .3, 1.1, 760, 520, 'lin'], [tT + .4, 1.16, 700, 560], [tTe - .2, 1.16, 720, 540, 'lin'], [tTe + .5, 1.08, 820, 500], [tNo - .2, 1.06, 860, 500, 'lin'], [tNo + .6, 1.0, 960, 540], [shotEnd(SID), 1.02, 960, 540, 'lin']]);
  root.innerHTML = CARD(h, { cam, ex: buy ? 'ПРИМЕР' : false }) + term;
}
// урок 2: на росте / на падении
function buildMirror(root) {
  const tP = at(18, 'падении'), tN = at(18, 'нижний'), tV = at(18, 'верхний'), tD = at(18, 'дырка');
  snd(tP, 'click', 0, .4); snd(tN, 'pik', -8, .4); snd(tV, 'pik', -8, .4); snd(tD, 'click', 2, .4);
  const L = sch({ x0: 240, dx: 120, y0: 760, p0: 0, k: 30, w: 70 }), R = sch({ x0: 1110, dx: 120, y0: 760, p0: 0, k: 30, w: 70 });
  let l = L.cand(0, 1, 4.4, .4, 3.6, T0 - 5) + L.cand(1, 3.6, 15.2, 3.2, 14.6, T0 - 5) + L.cand(2, 14.6, 16.8, 9.2, 16.2, T0 - 5);
  l += L.dash(L.X(0), 4.4, 520, T0 - 5) + L.dash(L.X(2), 9.2, 280, T0 - 5) + L.zone(L.X(0), 4.4, 9.2, 520, T0 - 5);
  l += L.lab(L.X(1) + 60, 6.8, `<span style="font:800 34px Mont;color:${TEALD}">дырка</span>`, T0 - 5, { dy: -20 });
  let r = R.cand(0, 16, 16.6, 12.8, 13.4, tP + .1) + R.cand(1, 13.4, 13.8, 2.2, 2.8, tP + .25) + R.cand(2, 2.8, 7.6, 1.2, 6.2, tP + .4);
  r += R.dash(R.X(0), 12.8, 520, tN) + R.dash(R.X(2), 7.6, 280, tV) + R.zone(R.X(0), 7.6, 12.8, 520, tD);
  r += R.lab(R.X(1) + 60, 10.2, `<span style="font:800 34px Mont;color:${TEALD}">дырка</span>`, tD + .2, { dy: -20 });
  const nums = (S, t) => [0, 1, 2].map(i => S.lab(S.X(i) - 15, 0, `<span style="font:800 34px Mont;color:#5B6472">${i + 1}</span>`, t, { dy: 6 })).join('');
  const head = (x, txt, t, c) => `<div class="abs nw" style="left:${x}px;top:130px" ${t > T0 + .02 ? U(t, 9, 20) : ''}><span class="pill ${c}" style="font-size:40px">${txt}</span></div>`;
  root.innerHTML = CARD(`<div class="abs" style="left:850px;top:120px;width:2px;height:720px;background:#E4E8EF"></div>${head(150, 'НА РОСТЕ', T0 - 5, 'gn')}${head(1010, 'НА ПАДЕНИИ', tP, 'rd')}
    <div class="abs" style="inset:0">${l}${nums(L, T0 - 5)}</div><div class="abs" style="inset:0" ${tP > T0 ? `data-a="${A('right', tP, 10, 'outCubic', 80)}"` : ''}>${r}${nums(R, tP + .3)}</div>`,
    { cam: camKeys([[T0, 1.0, 960, 540], [tP - .2, 1.02, 900, 540, 'lin'], [tP + .6, 1.04, 1080, 540], [shotEnd(SID), 1.02, 960, 540]]), ex: 'СХЕМА' });
}
// урок 3: почему цена возвращается
function buildWhy(root) {
  const tL = at(23, 'куча'), tN = at(23, 'не'), tS = at(23, 'ставят'), tZ = at(23, 'пониже'), tU = at(24, 'успел'), tPr = at(24, 'прибыль'), tO = at(24, 'откатывается'), tOp = at(24, 'опоздавшие');
  const S = sch({ x0: 520, dx: 86, y0: 860, p0: 0, k: 34, w: 52 });
  const D = [[1, 3, .5, 2.4], [2.4, 3.6, 1.8, 3.2], [3.2, 4.4, 2.6, 4.0], [4.0, 16.2, 3.6, 15.6], [15.6, 17.4, 12.6, 16.8], [16.8, 20.6, 16.2, 20.0], [20.0, 21.4, 18.8, 19.4]];
  let h = D.map((c, i) => S.cand(i, ...c, T0 + .05 + i * .06)).join('');
  h += S.dash(S.X(2), 4.4, 760, T0 + .5) + S.dash(S.X(4), 12.6, 600, T0 + .6) + S.zone(S.X(2), 4.4, 12.6, 760, T0 + .7);
  // не успели
  h += [0, 1, 2, 3].map(i => `<div class="abs" style="left:${110 + i * 58}px;top:${S.Y(7.5)}px" ${POP(tN + i * .08, 8, .5)}>${PERSON('#6D5EF6')}</div>`).join('');
  h += S.lab(96, 7.5, pillH('НЕ УСПЕЛИ', '#EEEBFE', NEU, 34), tN + .3, { dy: 74 });
  [0, 1, 2].forEach(i => { h += `<div class="abs" style="left:350px;top:${S.Y(5.8 + i * 2.4) - 2}px;width:${S.X(5) - 350}px;height:0;border-top:4px dashed ${NEU};transform-origin:left" data-a="growx ${fr(tS + i * .15)} 12 inOutSine"></div>`; });
  h += S.lab(S.X(5) + 30, 8.5, pillH('ЖДУТ ЗДЕСЬ', TEAL, '#fff', 34), tZ + .2, { dy: -24 });
  // успели
  h += [0, 1, 2].map(i => `<div class="abs" style="left:${S.X(6) + 70 + i * 58}px;top:${S.Y(21.6)}px" ${POP(tU + i * .08, 8, .5)}>${PERSON(GRN)}</div>`).join('');
  h += S.lab(S.X(6) + 260, 21.6, pillH('ЗАБИРАЮТ ПРИБЫЛЬ', '#E9F9EF', '#15924A', 34), tPr, { dy: 0 });
  // откат
  const P = [[S.X(6) + 30, S.Y(19.4)], [S.X(7), S.Y(17.6)], [S.X(8), S.Y(18.2)], [S.X(9), S.Y(14.8)], [S.X(10), S.Y(15.6)], [S.X(11), S.Y(11.6)]];
  h += `<svg class="abs" style="left:0;top:0;overflow:visible" width="1700" height="940"><path d="${P.map((p, i) => (i ? 'L' : 'M') + p[0] + ',' + p[1]).join(' ')}" fill="none" stroke="${INK}" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" data-a="${A('draw', tO, (tOp - tO) * 30, 'inOutSine')}"/></svg>`;
  h += `<div class="abs" style="left:${S.X(11) - 22}px;top:${S.Y(11.6) - 22}px;width:44px;height:44px;border-radius:50%;background:${TEAL};box-shadow:0 0 0 10px rgba(0,194,168,.25)" ${POP(tOp, 9, .3)}></div>`;
  snd(tN, 'click', 0, -.4); snd(tZ, 'click', -2, -.2); snd(tU, 'click', 0, .4); COIN(tPr); snd(tO, 'pik', -10); snd(tOp, 'click', 2);
  const cam = camKeys([[T0, 1.0, 960, 540], [tN - .3, 1.0, 960, 540, 'lin'], [tN + .5, 1.08, 760, 600], [tU - .4, 1.08, 760, 590, 'lin'], [tU + .4, 1.08, 1140, 420], [tO, 1.08, 1140, 440, 'lin'], [tOp - .2, 1.04, 1080, 560], [shotEnd(SID), 1.03, 1060, 560, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'СХЕМА' });
}
// урок 3: два исхода — улетела дальше / прошла насквозь
function buildTwoWays(root) {
  const tU = at(26, 'улетает'), tNo = at(26, 'ничего'), tB = at(27, 'бывает'), tS = at(27, 'насквозь'), tPr = at(27, 'правило'), tSt = at(27, 'стоп');
  snd(tU, 'pik', -8, -.4); snd(tNo, 'click', 0, -.4); snd(tB, 'pik', -8, .4); snd(tS, 'thud', -10, .4, 1.1); snd(tPr, 'click', 0, .4); snd(tSt, 'click', 0, .4);
  const box = (x, inner, t, head, col) => `<div class="box3" style="position:absolute;left:${x}px;top:150px;width:760px;height:760px" ${t > T0 + .02 ? U(t, 10, 40) : ''}>
    <div class="abs nw" style="left:40px;top:34px;font:900 46px 'Mont';color:${col}">${head}</div><div class="abs" style="inset:0">${inner}</div></div>`;
  const mini = (S, extraT) => S.cand(0, 1, 3, .4, 2.6, extraT) + S.cand(1, 2.6, 11.4, 2.2, 10.8, extraT + .06) + S.cand(2, 10.8, 12.6, 7.2, 12.2, extraT + .12) + S.zone(S.X(0), 3, 7.2, 560, extraT + .2);
  const A1 = sch({ x0: 110, dx: 74, y0: 640, p0: 0, k: 30, w: 44 }), A2 = sch({ x0: 110, dx: 74, y0: 450, p0: 0, k: 26, w: 44 });
  let l = mini(A1, T0 + .05);
  l += `<svg class="abs" style="left:0;top:0;overflow:visible" width="760" height="760"><path d="M${A1.X(2) + 20},${A1.Y(12)} C${A1.X(4)},${A1.Y(11)} ${A1.X(5)},${A1.Y(14)} ${A1.X(8)},${A1.Y(17.4)}" fill="none" stroke="${GRN}" stroke-width="8" stroke-linecap="round" data-a="${A('draw', tU, 22, 'inOutSine')}"/></svg>`;
  l += `<div class="abs nw" style="left:40px;top:650px" ${U(tNo, 9, 20)}><span class="pill gr" style="font-size:38px">СДЕЛКИ НЕТ · 0 R</span></div>`;
  let r = mini(A2, tB + .1);
  r += `<svg class="abs" style="left:0;top:0;overflow:visible" width="760" height="760"><path d="M${A2.X(2) + 20},${A2.Y(12)} C${A2.X(3) + 20},${A2.Y(9)} ${A2.X(4)},${A2.Y(2)} ${A2.X(6)},${A2.Y(-2.2)}" fill="none" stroke="${RED}" stroke-width="8" stroke-linecap="round" data-a="${A('draw', tS - .5, 20, 'inOutSine')}"/></svg>`;
  r += `<div class="abs nw" style="left:40px;top:580px;display:flex;flex-direction:column;gap:14px"><span class="pill gr" style="font-size:34px" ${U(tPr, 9, 20)}>ДО ВХОДА: СДЕЛКИ НЕТ</span><span class="pill rd" style="font-size:34px" ${U(tSt, 9, 20)}>ПОСЛЕ ВХОДА: СТОП, −1 R</span></div>`;
  root.innerHTML = NOCARD(`${box(150, l, T0 + .01, 'УЛЕТЕЛА ДАЛЬШЕ', '#15924A')}${box(1010, r, tB, 'ПРОШЛА НАСКВОЗЬ', RED)}
    <div class="abs" style="left:150px;top:950px">${ex('СХЕМА')}</div>`, { cam: camKeys([[T0, 1.04, 560, 540], [tB - .3, 1.04, 600, 540, 'lin'], [tB + .5, 1.0, 960, 540], [shotEnd(SID), 1.02, 1000, 540, 'lin']]) });
}

// урок 4: вход в 3 шага (part 1), стоп (part 2), цель 1 : 2 (part 3) — одна схема
function buildEntry(root, o) {
  const part = o.part || 1;
  const t1 = at(29, 'первый'), tDy = at(29, 'дырку'), tPr = at(29, 'прямоугольником'), tA = at(29, 'хвостика'), tC = at(29, 'хвостика', 2), tRu = at(29, 'руки');
  const t2 = at(30, 'второй'), tVe = at(30, 'вернется'), tCh = at(30, 'час'), tSu = at(30, 'сутки'), tZk = at(30, 'закрылась'), tNet = at(30, 'сигнала'), tIs = at(30, 'ищете');
  const t3 = at(31, 'третий'), tSv = at(31, 'свеча'), tZa = at(31, 'закроется'), tNad = at(31, 'над'), tPo = at(31, 'после'), tNr = at(31, 'раньше');
  const tSt = at(32, 'стоп'), tNi = at(32, 'ниже'), tSt2 = at(32, 'стоп', 2), tPv = at(32, 'проваливается'), tSt3 = at(32, 'стоп', 3), tMa = at(32, 'маленький');
  const tCe = at(34, 'цель'), tDv = at(34, 'два'), tCs = at(34, 'стоп'), tOd = at(34, 'один'), tRi = at(34, 'рискуете'), tZb = at(34, 'забираете');
  const S = sch({ x0: 850, dx: 66, y0: 880, p0: 0, k: 26, w: 42 });
  const D = [[1, 2.6, .5, 2.2], [2.2, 3.2, 1.6, 2.8], [2.8, 5.0, 2.4, 4.4], [4.4, 14.6, 4.0, 14.0], [14.0, 15.6, 9.0, 15.0]];
  const R2 = [[15.0, 17.6, 14.6, 17.0], [17.0, 18.4, 15.8, 16.2], [16.2, 16.6, 12.6, 13.0], [13.0, 13.4, 8.0, 8.6], [8.6, 9.6, 6.6, 7.4]];
  const tR2 = [tVe - 1.0, tVe - .7, tVe - .4, tVe - .1, tVe + .25];
  let h = D.map((c, i) => S.cand(i, ...c, T0 - 5)).join('');
  h += R2.map((c, i) => S.cand(5 + i, ...c, tR2[i], { grow: 7 })).join('');
  h += S.cand(10, 7.4, 10.8, 7.0, 10.2, tZa - .4, { grow: Math.round((tNad + .5 - tZa + .4) * 30) });
  if (part === 1) { tR2.forEach(t => snd(t, 'tick', -10)); snd(tZa - .4, 'pik', -8); }
  // 1 · 2 · 3
  h += [2, 3, 4].map((i, j) => S.lab(S.X(i) - 12, 0, `<span style="font:800 30px Mont;color:#5B6472">${j + 1}</span>`, T0 - 5, { dy: 10 })).join('');
  // шаг 1: прямоугольник
  h += `<div class="abs" style="left:${S.X(3) - 60}px;top:${S.Y(9.6) - 60}px;width:120px;height:${S.Y(4.4) - S.Y(9.6) + 120}px;border-radius:60px;border:6px solid #FFD60A" data-a="${A('pop', tDy, 9, 'outBack', .7)}; ${OUT(tPr - .1)}"></div>`;
  h += S.zone(S.X(2), 5.0, 9.0, 1790 - S.X(2), tPr, { du: 16 });
  h += `<div class="abs" style="left:${S.X(2) - 14}px;top:${S.Y(5.0) - 14}px;width:28px;height:28px;border-radius:50%;background:${TEALD};box-shadow:0 0 0 6px #fff" ${POP(tA, 8, .3)}></div>`;
  h += `<div class="abs" style="left:${S.X(4) - 14}px;top:${S.Y(9.0) - 14}px;width:28px;height:28px;border-radius:50%;background:${TEALD};box-shadow:0 0 0 6px #fff" ${POP(tC, 8, .3)}></div>`;
  if (part < 3) h += `<div class="abs nw" style="left:1640px;top:${S.Y(9.0) + 22}px" ${part === 1 ? U(tPr + .3, 9, 16) : ''}><span style="font:800 34px Mont;color:${TEALD}">дырка</span></div>`;
  // руки от кнопки
  if (part === 1) h += `<div class="abs" style="left:1500px;top:190px" data-a="${A('pop', tRu, 9, 'outBack', .7)}; ${OUT(tVe - 1.3)}"><div style="position:relative;font:900 40px 'Mont';color:#fff;background:#C9CED6;border-radius:20px;padding:18px 36px 16px">КУПИТЬ
    <div class="abs" style="left:-10px;right:-10px;top:50%;height:8px;margin-top:-4px;background:${RED};border-radius:4px;transform:rotate(-12deg)"></div></div><div class="aux nw" style="font-size:32px;margin-top:10px">руки от кнопки</div></div>`;
  // шаг 2: час? сутки? / отмена
  if (part === 1) h += `<div class="abs nw" style="left:840px;top:250px;display:flex;gap:12px" data-a="${OUT(t3 - .2)}">
    <span class="pill gr" style="font-size:32px" ${U(tCh, 8, 16)}>час?</span><span class="pill gr" style="font-size:32px" ${U(tSu, 8, 16)}>сутки?</span></div>`;
  if (part === 1) {
    const M = sch({ x0: 1530, dx: 60, y0: 400, p0: 0, k: 14, w: 34 });
    const ins = M.cand(0, 1, 3, .5, 2.6, T0 - 5) + M.cand(1, 2.6, 13, 2.2, 12.5, T0 - 5) + M.cand(2, 12.5, 14, 8.4, 13.6, T0 - 5) + M.zone(M.X(0), 3, 8.4, 240, T0 - 5, {}) +
      M.cand(3, 9.6, 10, -2.2, -1.5, tZk + .1, { grow: 8 });
    h += `<div class="box3" style="position:absolute;left:1450px;top:170px;width:360px;height:360px;box-shadow:0 2px 6px rgba(14,17,22,.08),0 24px 60px rgba(14,17,22,.18)" data-a="${A('pop', tZk - .25, 9, 'outCubic', .9)}; ${OUT(t3 - .2)}">
      <div class="abs" style="left:-1450px;top:-170px;width:1920px;height:1080px">${ins}</div>
      <div class="abs nw" style="left:0;right:0;bottom:16px;text-align:center" ${U(tNet, 8, 14)}><span class="pill rd" style="font-size:30px">СИГНАЛА НЕТ</span></div></div>`;
    snd(tZk - .25, 'pik', -8, .5); snd(tNet, 'bloop', -8, .5);
  }
  // шаг 3: вход после закрытия
  const xE = S.X(10);
  h += `<div class="abs" style="left:${xE - 16}px;top:${S.Y(10.2) - 16}px;width:32px;height:32px;border-radius:50%;background:${NEU};box-shadow:0 0 0 7px #fff,0 6px 18px rgba(14,17,22,.3);z-index:3" ${POP(tPo, 9, .3)}></div>`;
  h += S.hline(xE, 10.2, 1790 - xE, NEU, tPo + .1, { th: 5 });
  h += S.lab(xE + 40, 10.2, pillH('ВХОД', NEU, '#fff', 32), tPo + .15, { dy: -66 });
  if (part === 1) h += `<div class="abs nw" style="left:${S.X(9) - 40}px;top:${S.Y(10.8) - 70}px" data-a="${A('up', tNad, 8, 'outCubic', 14)}; ${OUT(tPo - .1)}"><span class="pill gn" style="font-size:30px">закрылась над дыркой</span></div>`;
  if (part === 1) { snd(tPo, 'click', 2); snd(tPo + .05, 'pik', -6, 0, 1.15); snd(tNr, 'click', -2); }
  if (part === 1) h += `<div class="abs nw" style="left:1000px;top:925px" ${U(tNr, 9, 20)}><span class="pill yl" style="font-size:38px">ВХОД — ПОСЛЕ ЗАКРЫТИЯ СВЕЧИ</span></div>`;
  // part 2: стоп
  const pS = 3.9;
  if (part >= 2) {
    h += S.hline(S.X(2) - 30, pS, 1790 - S.X(2) + 30, RED, tNi, { th: 6, du: 12 });
    h += S.lab(S.X(2) - 30, pS, pillH('СТОП', RED, '#fff', 32), tNi + .15, { dy: 12 });
    if (part === 2) {
      snd(tNi, 'pik', -6); snd(tPv, 'pik', -10); snd(tSt3, 'thud', -8, 0, 1.1); snd(tMa, 'click', -2);
      h += `<svg class="abs" style="left:0;top:0;overflow:visible" width="1920" height="1080"><path d="M${xE},${S.Y(10.2)} C${xE + 60},${S.Y(9)} ${xE + 80},${S.Y(7.6)} ${xE + 130},${S.Y(7.2)} S${xE + 190},${S.Y(5.4)} ${xE + 230},${S.Y(pS)}" fill="none" stroke="#98A1AE" stroke-width="7" stroke-dasharray="14 12" stroke-linecap="round" data-a="${A('draw', tPv - .1, 34, 'inOutSine')}"/></svg>`;
      h += `<div class="abs" style="left:${xE + 230 - 20}px;top:${S.Y(pS) - 20}px;width:40px;height:40px;border-radius:50%;background:${RED};box-shadow:0 0 0 7px #fff" ${POP(tSt3, 9, .3)}></div>`;
      h += S.lab(xE + 270, pS, pillH('стоп закрыл: −1 R', RED, '#fff', 34), tSt3 + .2, { dy: 18 });
      h += S.lab(xE + 270, pS, `<span class="aux" style="font-size:34px">минус ещё маленький</span>`, tMa, { dy: 86 });
    }
  }
  // part 3: цель 1 : 2
  if (part === 3) {
    const pT = 10.2 + 2 * (10.2 - pS);
    snd(tCe, 'pik', -6); snd(tDv, 'click', -2); snd(tCs, 'click', -2); snd(tOd, 'click', 2); snd(tRi, 'pik', -9); snd(tZb, 'pik', -9, 0, 1.2);
    h += S.hline(xE - 200, pT, 1790 - xE + 200, GRN, tCe, { th: 6, du: 12 });
    h += S.lab(xE - 200, pT, pillH('ЦЕЛЬ', GRN, '#fff', 32), tCe + .15, { dy: -62 });
    const br = (p0, p1, col, txt, t, x) => `<div class="abs" style="left:${x}px;top:${S.Y(p1)}px;width:18px;height:${S.Y(p0) - S.Y(p1)}px;border:6px solid ${col};border-left:none;border-radius:0 10px 10px 0;transform-origin:top" data-a="growy ${fr(t)} 10 outCubic"></div>
      <div class="abs nw" style="left:${x + 34}px;top:${(S.Y(p0) + S.Y(p1)) / 2 - 34}px" ${U(t + .1, 8, 14)}><span class="mk" style="position:static;display:inline-block;background:${col};font-size:44px">${txt}</span></div>`;
    h += br(10.2, pT, GRN, '2 R', tDv, 1650) + br(pS, 10.2, RED, '1 R', tCs, 1650);
    h += `<div class="abs" style="left:1620px;top:${S.Y(10.2) - 40}px;width:200px;height:${S.Y(pS) - S.Y(10.2) + 80}px;border-radius:24px;background:rgba(239,68,68,.10)" ${K({ op: [[0, 0], [tRi - .1, 0], [tRi + .2, 1], [tZb - .1, 1], [tZb + .2, 0]] })}></div>`;
    h += `<div class="abs" style="left:1620px;top:${S.Y(pT) - 40}px;width:200px;height:${S.Y(10.2) - S.Y(pT) + 80}px;border-radius:24px;background:rgba(34,197,94,.12)" ${K({ op: [[0, 0], [tZb - .1, 0], [tZb + .2, 1]] })}></div>`;
    h += `<div class="abs nw" style="left:850px;top:180px" ${POP(tOd, 10, .5)}><span class="pill yl" style="font-size:96px;padding:20px 48px">1 : 2</span></div>`;
  }
  // чек-лист
  const rows = [['ОТМЕТИЛИ ДЫРКУ', 'руки от кнопки', t1], ['ЖДЁМ ВОЗВРАТА', 'час, сутки — как решит рынок', t2], ['СВЕЧА ЗАКРЫЛАСЬ ВЫШЕ ДЫРКИ', 'вход — после закрытия', t3]];
  if (part === 1) rows.forEach(([, , t]) => { snd(t, 'click', 2, -.5); snd(t + .05, 'pik', -9, -.5, 1.15); });
  const nx = (i) => i + 1 < rows.length ? rows[i + 1][2] : 1e9;
  const ck = `<div class="box3 ckb" style="position:absolute;left:110px;top:150px;width:640px;padding:36px 44px" ${part === 1 ? U(T0 + .02, 9, 30) : ''}>
    <div class="nw" style="font:900 52px 'Mont';margin-bottom:10px">ВХОД · <span class="t">3 ШАГА</span></div>
    ${rows.map(([a, b, t], i) => `<div class="row" style="min-height:190px">${`<div class="abs hl" style="inset:0;border-radius:14px" ${K({ op: [[0, 0], [t - .1, 0], [t + .15, 1], [nx(i) - .1, 1], [nx(i) + .15, 0]] })}></div>`}
      <span class="no" style="position:relative">${i + 1}<span class="abs" style="inset:0;border-radius:50%;background:#0E1116;display:grid;place-items:center" ${FADE(t, 6)}>${i + 1}</span></span>
      <div style="position:relative"><div class="tx" style="font-size:40px;color:#B4BBC6">${a}</div><div class="dt" style="color:#B4BBC6">${b}</div>
        <div class="abs" style="left:0;top:0;right:-20px" ${FADE(t, 7)}><div class="tx" style="font-size:40px">${a}</div><div class="dt">${b}</div></div></div></div>`).join('')}</div>`;
  const cam = part === 1 ? camKeys([[T0, 1.0, 960, 540], [t2 - .3, 1.0, 960, 540, 'lin'], [t2 + .5, 1.02, 1000, 520], [t3 - .3, 1.03, 1000, 530, 'lin'], [t3 + .5, 1.04, 980, 540], [shotEnd(SID), 1.05, 980, 545, 'lin']])
    : part === 2 ? camKeys([[T0, 1.1, 1180, 575], [tPv - .4, 1.12, 1190, 580, 'lin'], [tPv + .4, 1.16, 1300, 600], [shotEnd(SID), 1.18, 1300, 605, 'lin']])
    : camKeys([[T0, 1.1, 1300, 560], [tOd - .4, 1.12, 1300, 560, 'lin'], [tOd + .3, 1.12, 1290, 540], [shotEnd(SID), 1.14, 1290, 540, 'lin']]);
  const term = part === 2 ? ltc('СТОП', 'цена, на которой биржа сама закроет сделку в минус; ставится до входа', tSt2, { x: 64, y: 236, w: 560, fs: 60, tOut: tPv - .3 }) : '';
  root.innerHTML = NOCARD(`${part === 1 ? ck : ''}<div class="box3" style="position:absolute;left:790px;top:150px;width:1030px;height:850px" ${part === 1 ? U(T0 + .06, 9, 30) : ''}></div>${h}
    <div class="abs" style="left:820px;top:${part === 3 ? 940 : 170}px">${ex('СХЕМА')}</div>`, { cam }) + term;
}
// урок 4: размер сделки от стопа
function buildSize(root) {
  const tR = at(35, 'размер'), tS = at(35, 'стопа'), tRo = at(35, 'ровно'), tO = at(35, 'один'), tK = at(35, 'считали');
  slide(root, { kick: 'РАЗМЕР СДЕЛКИ — ОТ СТОПА', slst: 'gap:34px', rows: [
    { eq: [['СЧЁТ 1 000 $', tR], ['·', tR + .2, 'o'], ['1 R = 10 $', tR + .45, 'r']], cls: 's' },
    { h: `<span class="pill gr" style="font-size:42px">до стопа 2 %</span>`, t: tS },
    { eq: [['10 $', tRo - .1, 'r'], ['÷', tRo + .1, 'o'], ['2', tRo + .3], ['×', tRo + .45, 'o'], ['100', tRo + .6], ['=', tO, 'o'], ['500 $', tO + .2, 'p']] },
    { h: `<span class="aux">на стопе теряете ровно <b class="r">10 $ = 1 R</b></span>`, t: tO + .5 },
    { h: `<span class="pill tl" style="font-size:38px">как считать — выпуск 4</span>`, t: tK },
  ] });
}
// урок 6: столбики — цель 1 : 2 против стопа за дырками
function buildBars(root) {
  const t6 = at(54, 'шесть'), tV = at(54, 'вместо'), t3 = at(54, 'три'), t33 = at(54, 'три', 2), tD = at(55, 'другой'), tCe = at(55, 'взяли'), tN = at(55, 'почти');
  snd(t6, 'click', -2); snd(tV, 'pik', -6); COIN(t3); snd(t33, 'click', 2); snd(tD, 'click', 0); snd(tCe, 'pik', -6); snd(tN, 'bloop', -10);
  const U1 = 170, X0 = 760;
  const bar = (y, v, col, lab, t, num, dec = 0) => `<div class="abs nw" style="left:130px;top:${y + 16}px;font:800 40px 'Mont';color:#0E1116;width:600px" ${U(t - .1, 8, 16)}>${lab}</div>
    <div class="bar" style="left:${X0}px;top:${y}px;width:${Math.max(26, v * U1)}px;background:${col}" data-a="growx ${fr(t)} 14 outCubic"></div>
    <div class="abs nw tnum" style="left:${X0 + Math.max(26, v * U1) + 24}px;top:${y + 8}px;font:900 60px 'Mont';color:${col === '#C9CED6' ? '#5B6472' : '#15924A'}" ${U(t + .2, 8, 14)}><span data-suf=" R" data-pre="+" data-a="${A('count', t, 14, 'outQuart', 0, num, dec)}">+${String(num).replace('.', ',')} R</span></div>`;
  root.innerHTML = CARD(`
    <div class="abs nw" style="left:90px;top:150px;font:900 44px 'Mont'" ${U(T0 + .05, 8, 16)}>СДЕЛКА 09–13.11 <span class="pill gr" style="font-size:30px;margin-left:16px" ${U(t6, 8, 14)}>стоп переехал 6 раз</span></div>
    ${bar(240, 2, GRN, 'ЦЕЛЬ 1 : 2', tV, 2)}${bar(350, 3.32, GRN, 'СТОП ЗА ДЫРКАМИ', t3, 3.3, 1)}
    <div class="abs" style="left:90px;right:90px;top:490px;height:2px;background:#EEF1F5"></div>
    <div class="abs nw" style="left:90px;top:530px;font:900 44px 'Mont'" ${U(tD, 8, 16)}>ДРУГАЯ СДЕЛКА, 14.11</div>
    ${bar(620, 2, GRN, 'ЦЕЛЬ 1 : 2 <span class="aux" style="font-size:32px">(через 4 ч)</span>', tCe, 2)}${bar(730, .11, '#C9CED6', 'СТОП ЗА ДЫРКАМИ', tN, .1, 1)}`,
    { kick: 'ЧЕМ ВЫШЛИ', ex: 'УЧЕБНЫЙ ПРИМЕР · BYBIT BTCUSDT, 1 Ч', cam: camKeys([[T0, 1.0, 960, 520], [tD - .3, 1.02, 960, 470, 'lin'], [tD + .5, 1.03, 960, 570], [shotEnd(SID), 1.04, 960, 575, 'lin']]) });
}
// урок 6: половина + половина
function buildHalf(root) {
  const tP = at(56, 'половину'), tV = at(56, 'вторую'), tC = at(56, 'часть'), tR = at(56, 'рынок'), tS = at(56, 'вместе');
  snd(tP, 'click', 0); snd(tV, 'click', 0); COIN(tC); snd(tR, 'click', -2);
  const pie = `<svg width="300" height="300" viewBox="0 0 300 300"><circle cx="150" cy="150" r="130" fill="#EEF1F5"/>
    <path d="M150 20 A130 130 0 0 1 150 280 Z" fill="${GRN}" data-a="${A('fade', tP, 8)}"/><path d="M150 20 A130 130 0 0 0 150 280 Z" fill="${TEAL}" data-a="${A('fade', tV, 8)}"/>
    <line x1="150" y1="14" x2="150" y2="286" stroke="#fff" stroke-width="10"/></svg>`;
  const row = (no, txt, sub, t, col) => `<div style="display:flex;gap:26px;align-items:center;padding:26px 0;border-top:1.5px solid #EEF1F5" ${U(t, 9, 24)}>
    <span class="nw" style="font:900 72px 'Mont';color:${col};width:90px">½</span><div><div style="font:900 50px/1.1 'Mont'">${txt}</div><div class="aux" style="font-size:36px;margin-top:6px">${sub}</div></div></div>`;
  root.innerHTML = CARD(`<div class="abs" style="left:110px;top:300px">${pie}</div>
    <div class="abs" style="left:520px;top:230px;width:1100px">${row(1, 'закрыть на 1 : 2', 'часть прибыли уже у вас', tP, '#15924A')}${row(2, 'стоп за каждой новой дыркой', 'рынок ушёл далеко — вы вместе с ним', tV, TEALD)}</div>
    <div class="abs nw" style="left:520px;top:690px;display:flex;gap:18px"><span class="pill gn" style="font-size:36px" ${U(tC, 9, 18)}>прибыль уже у вас</span><span class="pill tl" style="font-size:36px" ${U(tR, 9, 18)}>а если рынок уйдёт далеко…</span></div>
    <div class="abs aux nw" style="left:520px;top:800px;font-size:34px" ${U(tS, 9, 16)}>по двум сделкам выше: ≈ <b class="g">+2,7 R</b> и ≈ <b class="g">+1,1 R</b></div>`, { kick: 'ПОЛОВИНА + ПОЛОВИНА', ex: 'ПРИМЕР' });
}
// урок 7: три ошибки (строка n загорается)
const ERRS3 = [['Вход без возврата', 'сразу на большой свече'], ['Стоп внутри дырки', 'чтобы покороче'], ['Каждая дырка подряд', 'на минутках']];
function buildErr(root, o) {
  const n = o.n, t = n === 1 ? at(58, 'первая') : n === 2 ? at(60, 'вторая') : at(61, 'третья');
  const ts = n === 1 ? at(58, 'входить') : n === 2 ? at(60, 'ставить') : at(61, 'ловить');
  snd(t, 'click', 2); snd(t + .05, 'pik', -8, 0, 1.1);
  const rows = ERRS3.map(([a, b], i) => { const k = i + 1, on = k === n, done = k < n;
    return `<div class="row" style="min-height:170px;align-items:center">${on ? `<div class="abs hl" style="inset:0;border-radius:16px" ${FADE(t, 8)}></div>` : ''}
      <span class="no ${on || done ? 'on' : ''}" style="position:relative;${on ? 'background:#EF4444' : ''}" ${on ? `data-a="${A('pop', t, 9, 'outBack', .4)}"` : ''}>${k}</span>
      <div style="position:relative">${on || done ? `<div class="tx" style="font-size:56px;color:${done ? '#98A1AE' : '#0E1116'}" ${on ? U(t, 9, 18) : ''}>${a}</div>${on ? `<div class="dt" style="font-size:38px" ${U(ts, 9, 14)}>${b}</div>` : ''}` : `<div class="ph2" style="width:520px;height:34px;margin-top:0"></div>`}</div></div>`; }).join('');
  root.innerHTML = CARD(`<div class="ckb" style="padding:150px 120px 0">${rows}</div>`, { kick: '3 ОШИБКИ ВНАЧАЛЕ', z: 1.035 });
}
// урок 7: минутный график — десятки мелких дырок (схема)
function buildMinute(root) {
  const tD = at(61, 'десятки'), tK = at(61, 'крошечный'), tO = at(61, 'одна');
  const S = sch({ x0: 150, dx: 15.6, y0: 820, p0: 0, k: 22, w: 10 });
  let p = 10, h = '', gaps = [];
  for (let i = 0; i < 96; i++) {
    const r = Math.sin(i * 1.7) * .9 + Math.sin(i * .37) * 1.6 + Math.cos(i * 4.1) * .5, op = p, cl = p + r * .9 + Math.sin(i * .11) * .25;
    const hi = Math.max(op, cl) + .35 + Math.abs(Math.sin(i * 2.3)) * .5, lo = Math.min(op, cl) - .35 - Math.abs(Math.cos(i * 1.9)) * .5;
    h += S.cand(i, op, hi, lo, cl, T0 - 5); p = cl;
    gaps.push([i, hi, lo]);
  }
  const G = [];
  for (let i = 1; i < 95; i++) { const a = gaps[i - 1], c = gaps[i + 1]; if (a[1] < c[2]) G.push([i, a[1], c[2]]); else if (a[2] > c[1]) G.push([i, c[1], a[2]]); }
  G.forEach(([i, lo, hi], j) => { const t = tD - .4 + j * (1.2 / G.length); h += S.zone(S.X(i - 1), lo, hi, 64, t, { du: 5, st: 'border:none;background:rgba(0,194,168,.38)' }); if (j % 2 === 0) snd(t, 'tick', -14); });
  const g0 = G[Math.floor(G.length / 2)];
  h += S.hline(S.X(g0[0] - 1) - 20, g0[1] - .18, 140, RED, tK, { th: 4 });
  h += `<div class="abs nw" style="left:${S.X(g0[0]) + 70}px;top:${S.Y(g0[1]) - 10}px" ${U(tO, 9, 16)}><span class="pill rd" style="font-size:40px">стоп 0,1 %</span></div>`;
  h += `<div class="abs nw" style="left:90px;top:150px" ${U(tD, 9, 16)}><span class="pill tl" style="font-size:40px">дырок — десятки</span></div>`;
  snd(tK, 'pik', -6); snd(tO, 'click', 0);
  const xg = S.X(g0[0]), yg = S.Y(g0[1]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { kick: 'МИНУТНЫЙ ГРАФИК · СХЕМА', ex: 'ПРИМЕР',
    cam: camKeys([[T0, 1.0, 960, 540], [tK - .3, 1.0, 960, 540, 'lin'], [tK + .6, 1.12, 960, Math.min(620, yg + 60)], [shotEnd(SID), 1.14, 960, Math.min(620, yg + 60), 'lin']]) });
}
// урок 7: комиссия против стопа
function buildFee(root) {
  const tK = at(62, 'комиссия'), tV = at(62, 'вход'), tD = at(62, 'две'), tP = at(62, 'помните'), t2 = at(62, 'два'), tR = at(62, 'риск');
  snd(T0 + .2, 'click', 0); snd(tV, 'click', -2); snd(tD, 'pik', -6); snd(tP, 'click', -4); snd(t2, 'click', 2); snd(tR, 'pik', -9);
  const L = 520;
  root.innerHTML = CARD(`
    <div class="abs nw" style="left:90px;top:220px;font:800 44px 'Mont'" ${U(T0 + .15, 8, 16)}>СТОП <span class="r">0,1 %</span> = <span class="r">1 R</span></div>
    <div class="bar" style="left:90px;top:300px;width:${L}px;background:${RED}" data-a="growx ${fr(T0 + .25)} 12 outCubic"></div>
    <div class="abs nw" style="left:90px;top:470px;font:800 44px 'Mont'" ${U(tK, 8, 16)}>КОМИССИЯ <span class="aux" style="font-size:38px" ${U(tV, 8, 12)}>вход + выход</span> <span ${U(tD, 8, 12)}>= <span class="r">0,2 %</span> = <span class="r">2 R</span></span></div>
    <div class="bar" style="left:90px;top:550px;width:${L * 2}px;background:#B91C1C" data-a="growx ${fr(tD)} 16 outCubic"></div>
    <div class="abs" style="left:${90 + L}px;top:540px;width:4px;height:106px;background:#fff;opacity:.85" ${FADE(t2, 6)}></div>
    <div class="abs nw" style="left:${90 + L * 2 + 40}px;top:540px" ${POP(t2, 10, .5)}><span class="pill rd" style="font-size:64px;padding:12px 30px">×2</span></div>
    <div class="abs aux nw" style="left:90px;top:700px;font-size:36px" ${U(tP, 9, 16)}>Bybit, бессрочные: тейкер 0,1 % × 2 (вход и выход) · выпуск 4</div>
    <div class="abs nw" style="left:90px;top:780px" ${U(tR, 9, 16)}><span class="pill yl" style="font-size:40px">комиссия больше, чем весь риск сделки</span></div>`,
    { kick: 'МИНУТКИ: СТОП КРОШЕЧНЫЙ, КОМИССИЯ — НЕТ', ex: false });
}

// урок 7: ноябрь — рынок падал (Kraken BTC/USD, 4 ч)
function buildNovm(root) {
  const tP = at(64, 'падал'), tM = at(64, 'минус');
  const D = window.NOV4, n = D.length, x0 = 130, x1 = 1580, y0 = 240, y1 = 830;
  const hi = Math.max(...D.map(d => d[1])), lo = Math.min(...D.map(d => d[2]));
  const Y = p => y0 + (hi - p) / (hi - lo) * (y1 - y0), dx = (x1 - x0) / n, w = Math.max(4, dx * .6);
  const tA = T0 + .15, tB = tP - .4;
  let h = D.map(([o, H, L, c], i) => { const col = c >= o ? GRN : RED, t = tA + (tB - tA) * i / n;
    return `<div class="abs" style="left:${x0 + i * dx}px;top:${Y(H)}px;width:${w}px;height:${Y(L) - Y(H)}px" ${FADE(t, 3)}><div class="abs" style="left:${w / 2 - 1}px;width:2px;top:0;bottom:0;background:${col}"></div>
      <div class="abs" style="left:0;right:0;top:${Y(Math.max(o, c)) - Y(H)}px;height:${Math.max(2, Math.abs(Y(o) - Y(c)))}px;background:${col}"></div></div>`; }).join('');
  for (let i = 0; i < 10; i++) snd(tA + (tB - tA) * i / 10, 'tick', -16);
  h += `<svg class="abs" style="left:0;top:0;overflow:visible" width="1700" height="940"><path d="M${x0},${Y(D[0][0])} L${x1 - 10},${Y(D[n - 1][3])}" stroke="${RED}" stroke-width="8" stroke-dasharray="18 12" fill="none" stroke-linecap="round" data-a="${A('draw', tP, 16, 'inOutSine')}"/></svg>`;
  h += `<div class="abs nw" style="left:${x0}px;top:${Y(D[0][0]) - 80}px" ${U(T0 + .2, 8, 16)}><span class="pill gr" style="font-size:34px">77 437</span></div>`;
  h += `<div class="abs nw" style="left:${x1 - 250}px;top:${Y(D[n - 1][3]) + 30}px" ${U(tP + .3, 8, 16)}><span class="pill gr" style="font-size:34px">60 319</span></div>`;
  h += `<div class="abs nw" style="left:820px;top:330px" ${POP(tM, 10, .5)}><span class="pill rd" style="font-size:80px;padding:14px 36px">−22 %</span></div>`;
  snd(tP, 'pik', -8); snd(tM, 'thud', -10, 0, 1.1);
  root.innerHTML = CARD(h + `<div class="abs aux nw" style="right:90px;bottom:60px;font-size:30px;color:#5B6472">BTC/USD, Kraken, 4 ч · 01–29.11.2026</div>`,
    { kick: 'НОЯБРЬ: РЫНОК ПАДАЛ', ex: false, cam: camKeys([[T0, 1.0, 960, 540], [tM - .3, 1.02, 960, 540, 'lin'], [shotEnd(SID), 1.05, 1000, 520]]) });
}
// урок 7: по движению против против движения
function buildStats(root) {
  const t20 = at(65, 'двадцати'), t9 = at(65, 'девять'), t11 = at(65, 'одиннадцати'), t1 = at(65, 'одна'), tK = at(66, 'комиссией'), tPl = at(66, 'плюс'), tMi = at(66, 'больше'),
    tMe = at(66, 'месяц'), tRa = at(66, 'разница');
  snd(t20, 'click', 0, -.4); snd(t9, 'pik', -6, -.4); snd(t11, 'click', 0, .4); snd(t1, 'bloop', -8, .4); snd(tK, 'click', -2); COIN(tPl); snd(tMi, 'thud', -10, .4, 1.1); snd(tMe, 'click', -3); snd(tRa, 'pik', -8);
  const dots = (n, w, t, tw, col) => [...Array(n)].map((_, i) => `<span style="display:inline-block;width:40px;height:40px;border-radius:50%;margin:6px;background:#E4E8EF;position:relative" ${POP(t + i * .03, 5, .5)}>${i < w ? `<i class="abs" style="inset:0;border-radius:50%;background:${col}" ${FADE(tw + i * .05, 5)}></i>` : ''}</span>`).join('');
  const card = (x, head, hc, n, w, t, tw, col, wl, tot, tt, tc) => `<div class="box3" style="position:absolute;left:${x}px;top:190px;width:780px;height:640px;overflow:hidden" ${U(t, 10, 40)}>
    <div style="background:${hc};color:#fff;font:900 38px 'Mont';padding:22px 34px;letter-spacing:.02em">${head}</div>
    <div style="padding:26px 34px 0"><div class="nw" style="font:900 58px 'Mont'"><span data-a="${A('count', t, 14, 'outQuart', 0, n, 0)}">${n}</span> <span style="font-size:40px">сигналов</span></div>
      <div style="margin:14px -6px 0;width:560px">${dots(n, w, t, tw, col)}</div>
      <div class="nw" style="font:800 48px 'Mont';margin-top:14px" ${U(tw, 9, 16)}>до цели: <span style="color:${col}">${wl}</span></div>
      <div class="nw tnum" style="font:900 64px 'Mont';color:${tc};margin-top:14px" ${U(tt, 9, 20)}><span class="aux" style="font-size:36px;color:#3A3F47">с комиссией </span>${tot}</div></div>
    <div class="abs" style="inset:0;border:8px solid #FFD60A;border-radius:28px" ${FADE(tRa, 8)}></div></div>`;
  root.innerHTML = NOCARD(`${card(150, 'ДЫРКИ ВНИЗ · ПО ДВИЖЕНИЮ', '#15924A', 20, 9, t20, t9, GRN, '9', '≈ +3,6 R', tPl, '#15924A')}
    ${card(990, 'ДЫРКИ ВВЕРХ · ПРОТИВ', RED, 11, 1, t11, t1, GRN, '1', '≈ −10,5 R', tMi, RED)}
    <div class="abs" style="left:150px;top:870px;width:1640px;display:flex;gap:18px;align-items:center">${ex('УЧЕБНЫЙ ПОДСЧЁТ')}<span class="aux" style="font-size:30px;line-height:1.3">часовой BTC (Kraken), 01–29.11.2026 · правила этого видео · комиссия 0,2 % за круг · <span class="ymk" data-a="${A('mark', tMe, 12, 'inOutSine')}">1 месяц — малая выборка</span></span></div>`,
    { cam: camKeys([[T0, 1.0, 960, 540], [t11 - .3, 1.02, 760, 540, 'lin'], [t11 + .6, 1.02, 1160, 540], [tK - .2, 1.02, 1150, 540, 'lin'], [tK + .6, 1.0, 960, 560], [shotEnd(SID), 1.02, 960, 560, 'lin']]) });
}
// итог: сигнал целиком (вставка без голоса, пауза под скрин)
function buildAllRules(root) {
  const ts = RULES.map((_, i) => T0 + .25 + i * .32);
  ts.forEach(t => snd(t, 'click', -2));
  root.innerHTML = `<div class="bg"></div><div class="cam" ${drift(T0, T0 + 5.6, 1.02)}><div class="card big cs" style="padding:46px 90px" data-a="${A('pop', T0 + .01, 8, 'outCubic', .95)}">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px"><span class="nw" style="font:900 66px 'Mont'">СИГНАЛ ЦЕЛИКОМ</span><span class="kick">СДЕЛАЙТЕ СКРИН</span></div>
    ${RULES.map(([tx], i) => `<div class="it" style="padding:19px 0" ${U(ts[i], 8, 24)}><span class="no">${i + 1}</span><span class="tx" style="font-size:42px;font-weight:600">${tx.replace(/<b>/g, '<b style="font-weight:800">')}</span></div>`).join('')}
    <div class="aux" style="font-size:30px;margin-top:14px">Учебный материал, не инвестиционная рекомендация</div></div></div>`;
}
// итог: дальше — только демо
function buildDemoCard(root) {
  const tD = at(72, 'демо'), t20 = at(72, 'двадцать'), tR = at(72, 'реальный');
  snd(t20, 'click', 0); for (let i = 0; i < 20; i++) snd(t20 + .1 + i * .045, 'tick', -16); snd(tR, 'click', -2);
  const cells = [...Array(20)].map((_, i) => `<span style="display:inline-block;width:58px;height:58px;border-radius:14px;margin:7px;background:#EEF1F5;position:relative"><i class="abs" style="inset:0;border-radius:14px;background:${TEAL}" ${FADE(t20 + .1 + i * .045, 4)}></i></span>`).join('');
  root.innerHTML = CARD(`<div class="abs" style="left:640px;top:270px;width:1000px">
      <div class="nw" style="font:900 58px 'Mont'" ${U(T0 + .1, 9, 20)}>ДАЛЬШЕ — ТОЛЬКО <span class="t">ДЕМО</span></div>
      <div style="margin:34px -7px 0;width:740px" ${U(t20 - .2, 8, 16)}>${cells}</div>
      <div class="nw" style="font:800 46px 'Mont';margin-top:20px" ${U(t20 + .3, 9, 16)}>≥ <span data-a="${A('count', t20 + .1, 27, 'lin', 0, 20, 0)}">20</span> сделок по правилам</div>
      <div class="nw" style="margin-top:34px" ${U(tR, 9, 16)}><span class="pill gr" style="font-size:40px">реальный счёт — потом</span></div></div>`, { ex: false })
    + ltc('ДЕМО', 'та же биржа, только деньги игрушечные', tD, { x: 150, y: 330, w: 500, fs: 64 });
}
function buildEnd(root) {
  snd(T0 + .05, 'pik', -5);
  root.innerHTML = `<div class="bg"></div><div class="cam" ${drift(T0, END, 1.04)}>
    <div class="abs" style="left:0;right:0;top:290px;text-align:center" ${POP(T0, 8, .6)}><span class="zpill" style="position:static;display:inline-block">СЛЕДУЮЩИЙ УРОК</span></div>
    <div class="abs nw" style="left:0;right:0;top:410px;text-align:center;font:900 140px/1 'Mont'" ${U(T0 + .1, 10, 40)}>ДНЕВНИК СДЕЛОК</div>
    <div class="abs aux nw" style="left:0;right:0;top:600px;text-align:center" ${U(T0 + .3, 10, 24)}>как записывать дырки, чтобы видеть, что работает</div></div>`;
}
// заставка урока: «УРОК N» обычным текстом, без штампов; справа — карточка-рисунок по теме урока
const ZIC = {
  candle: `<svg width="300" height="300" viewBox="0 0 300 300"><rect x="146" y="30" width="8" height="240" rx="4" fill="#22C55E"/><rect x="105" y="80" width="90" height="140" rx="12" fill="#22C55E"/></svg>`,
  three: `<svg width="300" height="300" viewBox="0 0 300 300"><rect x="40" y="128" width="250" height="56" fill="#00C2A8" fill-opacity=".22"/><line x1="40" x2="290" y1="128" y2="128" stroke="#00957F" stroke-width="6" stroke-dasharray="12 9"/><line x1="40" x2="290" y1="184" y2="184" stroke="#00957F" stroke-width="6" stroke-dasharray="12 9"/>
    <rect x="57" y="184" width="6" height="70" fill="#22C55E"/><rect x="42" y="200" width="36" height="44" rx="6" fill="#22C55E"/><rect x="127" y="40" width="6" height="210" fill="#22C55E"/><rect x="112" y="56" width="36" height="180" rx="6" fill="#22C55E"/>
    <rect x="197" y="34" width="6" height="94" fill="#22C55E"/><rect x="182" y="44" width="36" height="60" rx="6" fill="#22C55E"/></svg>`,
  back: `<svg width="300" height="300" viewBox="0 0 300 300"><rect x="30" y="180" width="240" height="70" fill="#00C2A8" fill-opacity=".22" stroke="#00957F" stroke-width="5" stroke-dasharray="12 9"/><path d="M40 250 L110 60 L180 120 L230 205" fill="none" stroke="#0E1116" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/><circle cx="230" cy="205" r="18" fill="#00C2A8"/></svg>`,
  steps: `<svg width="300" height="300" viewBox="0 0 300 300">${[0, 1, 2].map(i => `<rect x="${40 + i * 80}" y="${200 - i * 70}" width="70" height="${70 + i * 70}" rx="12" fill="${['#C9CED6', '#6D5EF6', '#0E1116'][i]}"/><text x="${75 + i * 80}" y="${250 - i * 0}" text-anchor="middle" style="font:900 44px Mont" fill="#fff">${i + 1}</text>`).join('')}</svg>`,
  btc: `<svg width="300" height="300" viewBox="0 0 300 300"><circle cx="150" cy="150" r="120" fill="#F7931A"/><text x="150" y="200" text-anchor="middle" style="font:900 150px Mont" fill="#fff">₿</text></svg>`,
  ladder: `<svg width="300" height="300" viewBox="0 0 300 300"><path d="M30 60 H100 V120 H160 V170 H210 V230 H270" fill="none" stroke="#EF4444" stroke-width="14" stroke-linejoin="round"/>${[0, 1, 2].map(i => `<rect x="${100 + i * 55}" y="${120 + i * 55 - 34}" width="50" height="26" fill="#00C2A8" fill-opacity=".35"/>`).join('')}</svg>`,
  err: `<svg width="300" height="300" viewBox="0 0 300 300"><path d="M150 36 L272 254 H28 Z" fill="#FFD60A" stroke="#0E1116" stroke-width="10" stroke-linejoin="round"/><rect x="141" y="110" width="18" height="80" rx="9" fill="#0E1116"/><circle cx="150" cy="220" r="12" fill="#0E1116"/></svg>`,
};
function buildZast(root, o) {
  const t = T0 - .25; snd(T0, 'logo', 0);
  const lines = (o.t.match(/<br>/g) || []).length + 1;
  const mx = Math.max(...o.t.split('<br>').map(x => x.length)), zfs = Math.min(120, Math.floor(1060 / (mx * .8)));
  root.innerHTML = `<div class="bg"></div><div class="cam" style="transform-origin:30% 50%" data-a="zoom 0 75 lin 1 1.025">
    <div class="zn" data-a="${A('left', t + .1, 12, 'outCubic', 50)}">УРОК ${o.n} из 7</div>
    <div class="zt" style="font-size:${zfs}px" data-a="${A('up', t + .2, 14, 'outQuint', 50)}">${o.t}</div>
    <div class="zbar" style="top:${362 + lines * zfs * .98 + 30}px" data-a="${A('growx', t + .62, 12)}"></div>
    <div class="card" style="left:1260px;top:300px;width:480px;height:480px;display:grid;place-items:center" data-a="${A('pop', t + .35, 12, 'outCubic', .9)}">${ZIC[o.ic]}</div>
  </div>`;
}

/* ================= TradingView: кадр записи (Bybit BTCUSDT.P) + наш слой =================
   Координаты — пиксели исходника 3200×1800 (tv_*.png). Свечи и шкала цен — tvdata.js (prep.py). Камера [t, z, cx, cy, ease]: z=1 — график без панелей;
   камера не выходит за край кадра записи. Без сильного зума (масштаб ≤ 1:1). */
const TVK0 = 1600 / 3090;
const IMG = { sep: 'tv_sep.png', nov: 'tv_nov.png', nova: 'tv_nova.png', novb: 'tv_novb.png', now: 'tv_now.png', e4: '../e04/tv_1h.png' };
const COL = { g: '#22C55E', r: '#EF4444', w: '#FFFFFF', y: '#FFD60A', t: '#2FE6CB', k: '#0E1116', gr: '#9AA4B2', b: '#5B8CFF', n: '#8B7CFF' };
const CHIPC = { b: ['#5B8CFF', '#fff'], w: ['#fff', '#0E1116'], g: ['#22C55E', '#fff'], r: ['#EF4444', '#fff'], y: ['#FFD60A', '#0E1116'], t: ['#2FE6CB', '#0E1116'], k: ['#0E1116', '#fff'], n: ['#6D5EF6', '#fff'], gr: ['#5B6472', '#fff'] };
const TD = window.TVD;
function CN(n, k) { const c = TD[n].c[k]; if (!c) { ERR.push(`нет свечи ${n} ${k}`); return { x: 0, hi: 0, lo: 0, bt: 0, bb: 0, c: 'g' }; } return { x: c[0], hi: c[1], lo: c[2], bt: c[3], bb: c[4], c: c[5], cl: c[5] === 'g' ? c[3] : c[4] }; }
function CA(n, i) { const c = TD[n].a[i]; return { x: c[0], hi: c[1], lo: c[2], bt: c[3], bb: c[4], c: c[5], cl: c[5] === 'g' ? c[3] : c[4] }; }
const PY = (n, p) => TD[n].B[0] * p + TD[n].B[1];
const PILL = (txt, t = T0) => ({ k: 'fix', t, html: `<span class="ex" style="position:absolute;left:24px;top:22px;font-size:26px;padding:12px 20px">${txt}</span>` });
const STEPT = (txt, t = T0, sub = 'УЧЕБНЫЙ ПРИМЕР') => ({ k: 'fix', t, html: `<div style="position:absolute;left:24px;top:22px;display:flex;gap:14px;align-items:center"><span class="step" style="position:static">${txt}</span><span class="ex" style="font-size:26px;padding:12px 20px">${sub}</span></div>` });
const BL = (txt, t, tOut, c = '#fff', fg = '#0E1116') => ({ k: 'fix', t, tOut, html: `<span class="tchip" style="left:auto;right:120px;bottom:24px;top:auto;background:${c};color:${fg}">${txt}</span>` });
// счётчик внизу справа (без наложения соседних значений): ts — времена смены, txt(i)
const CNT = (ts, txt, c = '#fff', fg = '#0E1116', tOut) => ({ k: 'cnt', t: ts[0], tOut, ts, txt, c, fg });
const TVX = {};

// подписка: живой график + плашка «ПОДПИСАТЬСЯ · 👍» внизу слева
TVX.g_sub = () => {
  const tS = at(8, 'подпишитесь'), tL = at(8, 'лайк'), tOut = at(8, 'помогает') + .45;
  snd(tS - .1, 'click', 0, -.6); snd(tL + .05, 'pik', -6, -.6, 1.2);
  const THUMB = c => `<svg width="44" height="44" viewBox="0 0 24 24"><path fill="${c}" d="M2 10h4v11H2zM8 21h9.2c.9 0 1.7-.6 1.9-1.5l1.8-7A2 2 0 0 0 19 10h-5.3l.8-3.9c.1-.6-.1-1.2-.5-1.6L13 3.5 8 9.3z"/></svg>`;
  const outer = `<div class="subp" data-a="${A('left', tS - .25, 11, 'outCubic', 120)}; ${A('outdown', tOut, 9, 'inCubic', 30)}">
      <div class="sb" ${K({ s: [[0, 1], [tS + .1, 1], [tS + .18, .92], [tS + .32, 1]] })}>ПОДПИСАТЬСЯ<div class="abs" style="inset:0;background:${TEAL};mix-blend-mode:screen" ${K({ op: [[0, 0], [tS + .15, 0], [tS + .25, .55], [tS + .9, 0]] })}></div></div>
      <div class="dot"></div>
      <div class="lk" ${K({ s: [[0, 1], [tL - .02, 1], [tL + .1, .86], [tL + .3, 1.12, 'out'], [tL + .5, 1]] })}>${THUMB('#98A1AE')}<div class="abs" style="inset:0;border-radius:50%;background:${TEAL};display:grid;place-items:center" ${K({ op: [[0, 0], [tL, 0], [tL + .12, 1]] })}>${THUMB('#fff')}</div></div></div>
    ${curH([[tS - .7, 760, 760], [tS + .05, 250, 975], [tL - .25, 590, 975], [tL + .5, 640, 1010]], [tS + .12, tL], tOut)}`;
  return { lab: 'BTCUSDT · 4 ч · Bybit', img: 'now', outer, small: 1, cam: [[T0, 1.1, 1720, 960], [shotEnd(SID), 1.0, 1600, 900, 'lin']], els: [] };
};
// врезки плана: дырка на графике; стоп ступеньками
TVX.ip1 = () => { const A_ = CN('sep', '09-18 08'), C_ = CN('sep', '09-18 16');
  return { lab: 'BTCUSDT · 4 ч · Bybit', img: 'sep', cam: [[T0, 1.6, 1960, 1100], [shotEnd(SID), 1.68, 1960, 1100, 'lin']],
    els: [{ k: 'zone', x0: A_.x, x1: A_.x + 520, y0: C_.lo, y1: A_.hi, t: T0 + .2, col: 't', a: .24 }] }; };
const TRAIL = [['11-11 21', '11-11 23', 74420], ['11-12 10', '11-12 12', 73400], ['11-12 12', '11-12 14', 72740], ['11-12 13', '11-12 15', 72260], ['11-13 01', '11-13 03', 70790], ['11-13 02', '11-13 04', 69910]];
function trailEls(ts, opt = {}) {
  const E = CN('nov', '11-09 05'), out = [];
  let px = E.x, py = PY('nov', 75780);
  TRAIL.forEach(([a, c, p], i) => {
    const A_ = CN('nov', a), C_ = CN('nov', c), y = PY('nov', p), t = ts[i];
    out.push({ k: 'zone', x0: A_.x - 8, x1: C_.x + 60, y0: A_.lo, y1: C_.hi, t, col: 't', a: .3, snd: opt.snd });
    out.push({ k: 'path', pts: [[px, py], [C_.x, py], [C_.x, y]], t: t + .2, du: .35, col: 'r', w: 6, snd: false });
    px = C_.x; py = y;
  });
  out.push({ k: 'path', pts: [[px, py], [CN('nov', '11-13 13').x + 10, py]], t: ts[5] + .5, du: .4, col: 'r', w: 6, snd: false });
  return out;
}
TVX.ip2 = () => ({ lab: 'BTCUSDT · 1 ч · Bybit', img: 'nov', cam: [[T0, 1.42, 2130, 960], [shotEnd(SID), 1.48, 2140, 980, 'lin']],
  els: trailEls([0, 1, 2, 3, 4, 5].map(i => T0 + .15 + i * .26), { snd: false }) });

// урок 2: сам сигнал (сентябрь, 4 ч)
TVX.tv_sig = () => {
  const A_ = CN('sep', '09-18 08'), B_ = CN('sep', '09-18 12'), C_ = CN('sep', '09-18 16');
  const t3 = at(14, 'три'), tSr = at(14, 'средняя'), tPr = at(14, 'пролетела'), tH = at(15, 'хвостики'), tVe = at(15, 'верхнего'), tVd = at(15, 'ведем'), tNi = at(15, 'нижнего'), tTr = at(15, 'третьей'),
    tPu = at(15, 'пустое'), tKa = at(15, 'касаются'), tVot = at(16, 'вот'), tSi = at(16, 'сигнал');
  const xr = 2230, ym = (A_.hi + C_.lo) / 2;
  return { lab: 'BTCUSDT · 4 ч · Bybit', img: 'sep',
    cam: [[T0, 1.3, 1800, 1050], [tSr - .6, 1.75, 1860, 1100], [tVd - .2, 1.75, 1860, 1100, 'lin'], [tVd + .6, 1.72, 1990, 1100], [shotEnd(SID), 1.76, 2000, 1110, 'lin']],
    els: [PILL('УЧЕБНЫЙ ПРИМЕР · СЕНТЯБРЬ 2026'),
      { k: 'chip', x: A_.x - 24, y: A_.lo, dy: -10, an: 'r', txt: '1', t: t3, c: 'w' }, { k: 'chip', x: B_.x, y: B_.hi, dy: -80, txt: '2', t: t3 + .18, c: 'w', snd: false }, { k: 'chip', x: C_.x + 24, y: C_.hi, dy: -30, an: 'l', txt: '3', t: t3 + .36, c: 'w', snd: false },
      { k: 'box', x0: B_.x - 16, y0: B_.hi - 14, x1: B_.x + 16, y1: B_.lo + 14, t: tSr, tOut: tH, col: 'y' },
      { k: 'path', pts: [[B_.x + 40, B_.lo - 10], [B_.x + 40, B_.hi + 20]], t: tPr - .1, du: .5, col: 'g', w: 7, arrow: 1, tOut: tH },
      { k: 'dot', x: A_.x, y: A_.hi, t: tVe, col: 't' }, { k: 'hl', y: A_.hi, x0: A_.x, x1: xr, t: tVd, du: .6, col: 't', w: 4, dash: 1 },
      { k: 'dot', x: C_.x, y: C_.lo, t: tNi, col: 't' }, { k: 'hl', y: C_.lo, x0: C_.x, x1: xr, t: tTr + .2, du: .5, col: 't', w: 4, dash: 1 },
      { k: 'zone', x0: A_.x, x1: xr, y0: C_.lo, y1: A_.hi, t: tPu, col: 't', a: .26, line: false },
      { k: 'chip', x: 2050, y: ym, dy: -26, an: 'l', txt: 'дырка', t: tPu + .35, c: 't' },
      { k: 'path', pts: [[2190, ym], [2190, C_.lo + 8]], t: tKa - .3, du: .3, col: 'w', w: 5, arrow: 1, snd: false }, { k: 'path', pts: [[2190, ym], [2190, A_.hi - 8]], t: tKa - .3, du: .3, col: 'w', w: 5, arrow: 1, snd: false },
      { k: 'ring', x: (A_.x + xr) / 2, y: ym, rx: 260, ry: 170, t: tVot, col: 'y' },
      { k: 'chip', x: (A_.x + xr) / 2, y: C_.lo, dy: -150, txt: 'ЭТОТ СИГНАЛ', t: tSi, c: 'y', big: 1 },
      { k: 'cur', keys: [[T0 + .3, 1560, 1380], [tSr, B_.x + 24, (B_.hi + B_.lo) / 2], [tVe, A_.x + 6, A_.hi - 4], [tVd + .6, xr - 20, A_.hi - 4], [tNi, C_.x + 6, C_.lo + 4], [tTr + .7, xr - 20, C_.lo + 4], [tPu + .5, 2080, ym + 60]], clicks: [tVe + .05, tNi + .05] }] };
};
// урок 2: как найти за 5 секунд (1 ч, 23–29.10)
TVX.tv_find = () => {
  const tIs = at(19, 'ищете'), tBo = at(19, 'большую'), tZa = at(19, 'закрываете'), tSm = at(19, 'смотрите'), tXv = at(20, 'хвостики'), tNe = at(20, 'не'), tDy = at(20, 'дырка'), tEs = at(20, 'если', 2), tDa = at(20, 'дальше');
  const big = [22, 83, 130, 143].map(i => CA('nova', i)), A_ = CA('nova', 142), B_ = CA('nova', 143), C_ = CA('nova', 144), A2 = CA('nova', 82), B2 = CA('nova', 83), C2 = CA('nova', 84);
  const scan = big.map((c, i) => ({ k: 'box', x0: c.x - 16, y0: c.hi - 12, x1: c.x + 16, y1: c.lo + 12, t: tIs + .1 + i * .3, tOut: i < 3 ? tIs + .4 + i * .3 : tZa + .2, col: 'y', snd: true }));
  return { lab: 'BTCUSDT · 1 ч · Bybit', img: 'nova',
    cam: [[T0, 1.0, 1600, 880], [tBo + .2, 1.0, 1600, 880, 'lin'], [tZa - .1, 1.6, 2300, 980], [tEs - .1, 1.6, 2300, 980, 'lin'], [tEs + .55, 1.6, 1720, 1230], [shotEnd(SID), 1.62, 1720, 1240, 'lin']],
    els: [PILL('КАК НАЙТИ ЗА 5 СЕКУНД'), ...scan,
      { k: 'finger', x: B_.x, y: B_.hi, t: tZa, tOut: tEs - .2 },
      { k: 'box', x0: A_.x - 15, y0: A_.hi - 12, x1: A_.x + 15, y1: A_.lo + 12, t: tSm, col: 't', tOut: tEs - .2 }, { k: 'box', x0: C_.x - 15, y0: C_.hi - 12, x1: C_.x + 15, y1: C_.lo + 12, t: tSm + .15, col: 't', snd: false, tOut: tEs - .2 },
      { k: 'hl', y: A_.lo, x0: A_.x, x1: A_.x + 260, t: tXv, du: .4, col: 't', w: 4, dash: 1, tOut: tEs - .2 }, { k: 'hl', y: C_.hi, x0: C_.x, x1: A_.x + 260, t: tXv + .25, du: .4, col: 't', w: 4, dash: 1, tOut: tEs - .2 },
      { k: 'zone', x0: A_.x, x1: A_.x + 260, y0: A_.lo, y1: C_.hi, t: tNe, col: 't', a: .26, line: false, tOut: tEs - .2 },
      { k: 'chip', x: A_.x + 290, y: (A_.lo + C_.hi) / 2, dy: -28, an: 'l', txt: 'ДЫРКА ЕСТЬ ✓', t: tDy, c: 'g', tOut: tEs - .2 },
      { k: 'finger', x: B2.x, y: B2.hi, t: tEs + .45 },
      { k: 'box', x0: A2.x - 15, y0: A2.hi - 12, x1: A2.x + 15, y1: A2.lo + 12, t: tEs + .6, col: 'w' }, { k: 'box', x0: C2.x - 15, y0: C2.hi - 12, x1: C2.x + 15, y1: C2.lo + 12, t: tEs + .7, col: 'w', snd: false },
      { k: 'hl', y: A2.lo, x0: A2.x - 60, x1: A2.x + 240, t: tEs + .8, du: .3, col: 'gr', w: 4, dash: 1 }, { k: 'hl', y: C2.hi, x0: A2.x - 60, x1: A2.x + 240, t: tEs + .9, du: .3, col: 'gr', w: 4, dash: 1 },
      { k: 'chip', x: A2.x + 270, y: (A2.lo + C2.hi) / 2, dy: -28, an: 'l', txt: 'КАСАЮТСЯ → ДАЛЬШЕ', t: tDa - .45, c: 'gr' },
      { k: 'cur', keys: [[T0 + .2, 1200, 1300], [tIs + .1, big[0].x + 30, (big[0].hi + big[0].lo) / 2], [tIs + .4, big[1].x + 30, (big[1].hi + big[1].lo) / 2], [tIs + .7, big[2].x + 30, (big[2].hi + big[2].lo) / 2], [tIs + 1.0, B_.x + 30, (B_.hi + B_.lo) / 2], [tSm, A_.x + 6, A_.lo], [tSm + .5, C_.x + 6, C_.hi], [tEs + .6, B2.x + 30, (B2.hi + B2.lo) / 2]], tOut: tZa }] };
};
// урок 3: врезка из выпуска 4 — рывок с сеткой Фибоначчи + дырка внутри рывка
TVX.g_e4 = () => {
  const tD = at(25, 'дырка'), tPo = at(25, 'подсказывает');
  return { lab: 'BTCUSDT · 1 ч · Bybit', img: 'e4', cam: [[T0, 1.35, 1250, 700], [tD + .3, 1.38, 1240, 690, 'lin'], [tD + 1.2, 1.62, 1060, 650], [shotEnd(SID), 1.66, 1060, 650, 'lin']],
    els: [PILL('ВЫПУСК 4 → ВЫПУСК 5'), { k: 'fib', x0: 864, y0: 1024, x1: 1040, y1: 254, xr: 1640, t: T0 - 5, du: .1, labels: false, dimTo: .55 },
      { k: 'zone', x0: 964.6, x1: 1640, y0: 549, y1: 676, t: tD + .25, col: 't', a: .3 },
      { k: 'chip', x: 1180, y: 549, dy: -70, an: 'l', txt: 'дырка внутри рывка', t: tD + .5, c: 't' },
      { k: 'chip', x: 1180, y: 676, dy: 18, an: 'l', txt: 'здесь ждём откат', t: tPo, c: 'w' }] };
};
// урок 5: сентябрь — рост (4 ч)
const SEP = { A: '09-18 08', B: '09-18 12', C: '09-18 16', R: '09-20 00', I: '09-20 08', E: '09-20 12', T: '09-21 12' };
const SEPP = { gapLo: 78440, gapHi: 80530, entry: 80850, stop: 78360, target: 85830 };
TVX.tv_s1 = () => {
  const tSe = at(37, 'сентябре'), tRo = at(37, 'рос'), tV = at(37, 'включил'), t4 = at(37, 'четырехчасовой'), tCh = at(37, 'четыре'), tPr = at(37, 'просто'), tCi = at(37, 'читается');
  const P = [[1641, 1560], [1830, 1300], [1990, 1060], [2150, 560], [2223, 320]].map(p => [p[0], p[1]]);
  return { lab: 'BTCUSDT · 4 ч · Bybit', img: 'sep',
    cam: [[T0, .9656, 1600, 880], [tCh + .3, .9656, 1600, 880, 'lin'], [tCi - .3, 1.4, 1900, 940], [shotEnd(SID), 1.48, 1920, 980, 'lin']],
    els: [PILL('УЧЕБНЫЙ ПРИМЕР · СЕНТЯБРЬ 2026', T0 + .2),
      { k: 'chip', x: 1250, y: 300, an: 'l', txt: 'сентябрь 2026', t: tSe, c: 'w' },
      { k: 'path', pts: P, t: tRo - .15, du: .9, col: 'g', w: 8, arrow: 1, tOut: tCi - .4 },
      { k: 'box', x0: 192, y0: 6, x1: 242, y1: 74, t: t4 - .05, tOut: tCh + .6, col: 'y' },
      { k: 'fix', t: tCh, html: `<span class="tchip" style="left:auto;right:120px;bottom:24px;top:auto;background:#FFD60A;color:#0E1116">1 свеча = 4 часа</span>` },
      { k: 'cur', keys: [[tV - .6, 900, 600], [t4 - .15, 217, 42], [tCh + .5, 600, 400]], clicks: [t4 - .05], tOut: tCh + .8 }] };
};
TVX.tv_s2 = () => {
  const A_ = CN('sep', SEP.A), B_ = CN('sep', SEP.B), C_ = CN('sep', SEP.C), R_ = CN('sep', SEP.R);
  const tB = at(38, 'большая'), tZa = at(38, 'закрываю'), tX = at(38, 'хвостики'), tNe = at(38, 'не'), tD = at(38, 'дырка'), tZh = at(38, 'жирная'), tO = at(38, 'отмечаю'),
    tU = at(39, 'ушла'), tVe = at(39, 'вернулась'), tSu = at(39, 'сутки'), tPr = at(39, 'прямо');
  const ym = (A_.hi + C_.lo) / 2;
  return { lab: 'BTCUSDT · 4 ч · Bybit', img: 'sep',
    cam: [[T0, 1.48, 1920, 980], [tB - .3, 1.8, 1880, 1090], [tO - .1, 1.8, 1880, 1090, 'lin'], [tO + .8, 1.72, 2000, 1060], [tU + .4, 1.72, 2000, 1050, 'lin'], [tVe - .2, 1.78, 1980, 1060], [shotEnd(SID), 1.8, 1985, 1060, 'lin']],
    els: [PILL('УЧЕБНЫЙ ПРИМЕР · СЕНТЯБРЬ 2026'),
      { k: 'box', x0: B_.x - 16, y0: B_.hi - 12, x1: B_.x + 16, y1: B_.lo + 12, t: tB, tOut: tZa + .2, col: 'y' },
      { k: 'finger', x: B_.x, y: B_.hi, t: tZa, tOut: tO - .1 },
      { k: 'dot', x: A_.x, y: A_.hi, t: tX, col: 't' }, { k: 'dot', x: C_.x, y: C_.lo, t: tX + .25, col: 't', snd: false },
      { k: 'hl', y: A_.hi, x0: A_.x, x1: A_.x + 200, t: tX + .1, du: .4, col: 't', w: 4, dash: 1, tOut: tO + .3 }, { k: 'hl', y: C_.lo, x0: C_.x, x1: A_.x + 200, t: tX + .35, du: .4, col: 't', w: 4, dash: 1, tOut: tO + .3 },
      { k: 'zone', x0: A_.x, x1: A_.x + 200, y0: C_.lo, y1: A_.hi, t: tD, col: 't', a: .26, tOut: tO + .3 },
      { k: 'chip', x: A_.x - 30, y: ym, dy: -26, an: 'r', txt: 'дырка ≈ 2 090 $ · 2,7 %', t: tZh, c: 't' },
      { k: 'zone', x0: A_.x, x1: 2420, y0: C_.lo, y1: A_.hi, t: tO + .15, col: 't', a: .26 },
      { k: 'chip', x: 2440, y: C_.lo, dy: -26, an: 'l', txt: '80 530', t: tO + .5, c: 't', snd: false }, { k: 'chip', x: 2440, y: A_.hi, dy: -26, an: 'l', txt: '78 440', t: tO + .5, c: 't', snd: false },
      { k: 'dot', x: R_.x, y: R_.lo, t: tVe, col: 'y' },
      { k: 'chip', x: R_.x, y: A_.hi, dy: 24, txt: 'вернулась через ≈ 28 ч', t: tSu, c: 'w' },
      { k: 'ring', x: R_.x, y: (R_.lo + C_.lo) / 2 + 10, rx: 40, ry: 90, t: tPr, col: 'y' },
      { k: 'cur', keys: [[tB - .4, 1700, 1300], [tB, B_.x + 26, ym], [tO, A_.x + 4, C_.lo + 2], [tO + .7, 2420, A_.hi], [tVe, R_.x + 8, R_.lo + 4]], clicks: [tO, tO + .7] }] };
};
TVX.tv_s3 = () => {
  const A_ = CN('sep', SEP.A), C_ = CN('sep', SEP.C), I_ = CN('sep', SEP.I), E_ = CN('sep', SEP.E), T_ = CN('sep', SEP.T);
  const tP = at(40, 'первая'), tZ = at(40, 'закрылась'), tVn = at(40, 'внутри'), tSl = at(40, 'следующая'), tZ2 = at(40, 'закрылась', 2), tVy = at(40, 'выше'), tVh = at(40, 'вход'),
    tSt = at(41, 'стоп'), tCe = at(41, 'цель'), tDo = at(41, 'дошла');
  const yE = PY('sep', SEPP.entry), yS = PY('sep', SEPP.stop), yT = PY('sep', SEPP.target), xa = E_.x, xb = 2500;
  return { lab: 'BTCUSDT · 4 ч · Bybit', img: 'sep',
    cam: [[T0, 1.8, 1985, 1060], [tVh - .3, 1.8, 2010, 1040, 'lin'], [tVh + .6, 1.5, 2060, 920], [tCe - .2, 1.5, 2070, 920, 'lin'], [tCe + .6, 1.18, 2100, 830], [shotEnd(SID), 1.2, 2110, 820, 'lin']],
    els: [PILL('УЧЕБНЫЙ ПРИМЕР · СЕНТЯБРЬ 2026'), { k: 'zone', x0: A_.x, x1: 2420, y0: C_.lo, y1: A_.hi, t: T0 - 5, col: 't', a: .26 },
      { k: 'box', x0: I_.x - 15, y0: I_.hi - 12, x1: I_.x + 15, y1: I_.lo + 12, t: tP, tOut: tSl, col: 'w' },
      { k: 'dot', x: I_.x, y: I_.cl, t: tZ, col: 'w' }, { k: 'chip', x: I_.x - 30, y: I_.lo, dy: 30, an: 'r', txt: 'закрылась внутри — ждём', t: tVn, c: 'w', tOut: tSl + .2 },
      { k: 'box', x0: E_.x - 15, y0: E_.hi - 12, x1: E_.x + 15, y1: E_.lo + 12, t: tSl, tOut: tVh + .2, col: 'g' },
      { k: 'dot', x: E_.x, y: E_.cl, t: tZ2, col: 'g' }, { k: 'chip', x: E_.x + 30, y: E_.cl, dy: -90, an: 'l', txt: 'закрылась выше дырки', t: tVy, c: 'g', tOut: tSt - .1 },
      { k: 'hl', y: yE, x0: xa, x1: xb, t: tVh, du: .4, col: 'n', w: 5 }, { k: 'chip', x: xb + 20, y: yE, dy: -26, an: 'l', txt: 'ВХОД 80 850', t: tVh + .1, c: 'n' },
      { k: 'zone', x0: xa, x1: xb, y0: yE, y1: [[tSt, yE], [tSt + .5, yS]], t: tSt, col: 'r', a: .26 }, { k: 'chip', x: xb + 20, y: yS, dy: -26, an: 'l', txt: 'СТОП 78 360', t: tSt + .4, c: 'r' },
      { k: 'zone', x0: xa, x1: xb, y0: [[tCe, yE], [tCe + .6, yT]], y1: yE, t: tCe, col: 'g', a: .2 }, { k: 'chip', x: xb + 20, y: yT, dy: -26, an: 'l', txt: 'ЦЕЛЬ 85 830 · 2 R', t: tCe + .5, c: 'g' },
      { k: 'ring', x: T_.x, y: yT, rx: 40, ry: 60, t: tDo, col: 'y' }, { k: 'chip', x: T_.x - 40, y: yT, dy: -40, an: 'r', txt: '+2 R', t: tDo + .2, c: 'g', big: 1, coin: 1 },
      { k: 'cur', keys: [[tP - .3, 1900, 1250], [tP, I_.x + 6, I_.cl + 4], [tSl, E_.x + 6, E_.cl + 4], [tVh, xb - 40, yE + 4], [tDo - .4, T_.x + 8, yT + 6]], clicks: [tVh + .05] }] };
};
// урок 5: ноябрь — падение (1 ч)
const NV = { A: '11-08 20', B: '11-08 21', C: '11-08 22', U: '11-08 23', E: '11-09 05', D: '11-09 15', T: '11-12 14' };
const NVP = { gapLo: 74690, gapHi: 75700, mid: 75200, entry: 74420, stop: 75780, target: 71700 };
const NVZ = () => { const A_ = CN('nov', NV.A), C_ = CN('nov', NV.C); return { k: 'zone', x0: A_.x, x1: 1330, y0: A_.lo, y1: C_.hi, t: T0 - 5, col: 't', a: .26 }; };
TVX.tv_n1 = () => {
  const A_ = CN('nov', NV.A), B_ = CN('nov', NV.B), C_ = CN('nov', NV.C);
  const tPa = at(42, 'падение'), tCh = at(42, 'часовой'), tNo = at(42, 'ноябрь'), tSp = at(42, 'сползает'), tB = at(43, 'большая'), tBo = at(43, 'больше'), tN = at(43, 'нижний'), tV = at(43, 'верхний'), tS = at(43, 'сходятся'), tD = at(43, 'дырка');
  return { lab: 'BTCUSDT · 1 ч · Bybit', img: 'nov',
    cam: [[T0, .9656, 1600, 880], [tSp + .5, .9656, 1600, 880, 'lin'], [tB - .1, 1.75, 1010, 500], [shotEnd(SID), 1.78, 1030, 500, 'lin']],
    els: [PILL('УЧЕБНЫЙ ПРИМЕР · НОЯБРЬ 2026', T0 + .2),
      { k: 'box', x0: 138, y0: 6, x1: 188, y1: 74, t: tCh - .1, tOut: tCh + .9, col: 'y' },
      { k: 'chip', x: 1300, y: 200, an: 'l', txt: 'ноябрь 2026', t: tNo, c: 'w', tOut: tB - .3 },
      { k: 'path', pts: [[913, 290], [1500, 380], [2300, 560], [2620, 900], [2870, 1440]], t: tSp - .1, du: .9, col: 'r', w: 8, arrow: 1, tOut: tB - .3 },
      { k: 'box', x0: B_.x - 15, y0: B_.hi - 12, x1: B_.x + 15, y1: B_.lo + 12, t: tB, tOut: tN - .1, col: 'y' },
      { k: 'chip', x: B_.x + 30, y: B_.lo, dy: -30, an: 'l', txt: '−1 630 $ за час', t: tBo, c: 'r', tOut: tN - .1 },
      { k: 'dot', x: A_.x, y: A_.lo, t: tN, col: 't' }, { k: 'hl', y: A_.lo, x0: A_.x, x1: 1330, t: tN + .2, du: .5, col: 't', w: 4, dash: 1 },
      { k: 'dot', x: C_.x, y: C_.hi, t: tV, col: 't' }, { k: 'hl', y: C_.hi, x0: C_.x, x1: 1330, t: tV + .2, du: .5, col: 't', w: 4, dash: 1 },
      { k: 'zone', x0: A_.x, x1: 1330, y0: A_.lo, y1: C_.hi, t: tD - .15, col: 't', a: .26 },
      { k: 'chip', x: 1350, y: (A_.lo + C_.hi) / 2, dy: -26, an: 'l', txt: 'дырка 74 690 – 75 700', t: tD + .1, c: 't' },
      { k: 'cur', keys: [[tPa, 900, 700], [tCh - .2, 163, 42], [tB - .2, B_.x + 30, (B_.hi + B_.lo) / 2], [tN, A_.x + 6, A_.lo + 4], [tV, C_.x + 6, C_.hi - 4]], clicks: [tCh - .1] }] };
};
TVX.tv_n2 = () => {
  const B_ = CN('nov', NV.B), U_ = CN('nov', NV.U), C_ = CN('nov', NV.C);
  const tPr = at(44, 'продают'), tVd = at(44, 'вдогонку'), tOt = at(44, 'отскочила'), tPm = at(44, 'примерно'), tVe = at(44, 'верх'), tZh = at(45, 'ждем'), tCh = at(45, 'часов'), tNi = at(45, 'ни');
  const six = ['11-08 23', '11-09 00', '11-09 01', '11-09 02', '11-09 03', '11-09 04'].map(k => CN('nov', k)), dt = Math.min(.62, (tNi - tCh - .2) / 6);
  const els = [];
  six.forEach((c, i) => { const t = tCh + i * dt; els.push({ k: 'box', x0: c.x - 14, y0: c.hi - 10, x1: c.x + 14, y1: c.lo + 10, t, tOut: t + dt, col: 'w', snd: false }); snd(t, 'tick', -6); });
  els.push(CNT(six.map((_, i) => tCh + i * dt), i => `внутри дырки: ${i + 1} ч`));
  return { lab: 'BTCUSDT · 1 ч · Bybit', img: 'nov', cam: [[T0, 1.78, 1030, 500], [tZh, 1.78, 1050, 500, 'lin'], [tZh + .8, 1.75, 1080, 510], [shotEnd(SID), 1.77, 1090, 510, 'lin']],
    els: [PILL('УЧЕБНЫЙ ПРИМЕР · НОЯБРЬ 2026'), NVZ(),
      { k: 'dot', x: B_.x, y: B_.cl, t: tPr, col: 'r' }, { k: 'chip', x: B_.x - 30, y: B_.cl, dy: -10, an: 'r', txt: 'ПРОДАЛИ ВДОГОНКУ', t: tVd, c: 'r', tOut: tZh },
      { k: 'path', pts: [[B_.x + 14, B_.cl - 10], [U_.x - 4, U_.hi + 14]], t: tOt, du: .5, col: 'g', w: 7, arrow: 1, tOut: tZh },
      { k: 'chip', x: U_.x + 40, y: (B_.cl + U_.hi) / 2 + 60, an: 'l', txt: '+1 620 $ против за 2 ч', t: tPm, c: 'g', tOut: tZh },
      { k: 'ring', x: U_.x, y: U_.hi, rx: 30, ry: 30, t: tVe, col: 'y', tOut: tZh },
      { k: 'chip', x: 1350, y: C_.hi, dy: 20, an: 'l', txt: 'ждём', t: tZh, c: 'w' }, ...els,
      { k: 'chip', x: 1350, y: C_.hi, dy: 84, an: 'l', txt: 'ни одна не закрылась ниже', t: tNi, c: 'y' }] };
};
TVX.tv_n3 = () => {
  const E_ = CN('nov', NV.E), D_ = CN('nov', NV.D), T_ = CN('nov', NV.T), A_ = CN('nov', NV.A);
  const tK = at(46, 'красная'), tZ = at(46, 'закрывается'), tPo = at(46, 'под'), tVh = at(46, 'входим'), tSt = at(46, 'стоп'), tCe = at(46, 'цель'), tPe = at(47, 'первый'), tZl = at(47, 'залезла'), tSe = at(47, 'середины'),
    tSo = at(47, 'стопто'), tVy = at(47, 'выдержал'), tCr = at(48, 'через'), tCe2 = at(48, 'цель');
  const yE = PY('nov', NVP.entry), yS = PY('nov', NVP.stop), yT = PY('nov', NVP.target), yM = PY('nov', NVP.mid), xa = E_.x, xb = 2680;
  return { lab: 'BTCUSDT · 1 ч · Bybit', img: 'nov',
    cam: [[T0, 1.77, 1090, 510], [tVh - .2, 1.75, 1120, 500, 'lin'], [tCe - .1, 1.75, 1130, 500, 'lin'], [tCe + .7, 1.3, 1500, 640], [tZl - .5, 1.3, 1500, 640, 'lin'], [tZl + .3, 1.6, 1240, 470], [tCr - .3, 1.6, 1250, 470, 'lin'], [tCr + .6, 1.25, 1850, 660], [shotEnd(SID), 1.26, 1870, 670, 'lin']],
    els: [PILL('УЧЕБНЫЙ ПРИМЕР · НОЯБРЬ 2026'), NVZ(),
      { k: 'box', x0: E_.x - 15, y0: E_.hi - 12, x1: E_.x + 15, y1: E_.lo + 12, t: tK, tOut: tSt, col: 'r' }, { k: 'dot', x: E_.x, y: E_.cl, t: tZ, col: 'r' },
      { k: 'chip', x: E_.x + 30, y: E_.lo, dy: 10, an: 'l', txt: 'закрылась под дыркой', t: tPo, c: 'r', tOut: tSt - .1 },
      { k: 'hl', y: yE, x0: xa, x1: xb, t: tVh, du: .4, col: 'n', w: 5 }, { k: 'chip', x: xb + 16, y: yE, dy: -26, an: 'l', txt: 'ВХОД 74 420', t: tVh + .1, c: 'n' },
      { k: 'zone', x0: xa, x1: xb, y0: yE, y1: [[tSt, yE], [tSt + .5, yS]], t: tSt, col: 'r', a: .22 }, { k: 'chip', x: xb + 16, y: yS, dy: -26, an: 'l', txt: 'СТОП 75 780', t: tSt + .4, c: 'r' },
      { k: 'zone', x0: xa, x1: xb, y0: [[tCe, yE], [tCe + .6, yT]], y1: yE, t: tCe, col: 'g', a: .18 }, { k: 'chip', x: xb + 16, y: yT, dy: -26, an: 'l', txt: 'ЦЕЛЬ 71 700 · 2 R', t: tCe + .5, c: 'g' },
      { k: 'fix', t: tPe, tOut: tCr, html: `<span class="tchip" style="left:auto;right:120px;bottom:24px;top:auto;background:#fff;color:#0E1116">первый день в сделке</span>` },
      { k: 'box', x0: D_.x - 15, y0: D_.hi - 12, x1: D_.x + 15, y1: D_.lo + 12, t: tZl, tOut: tCr, col: 'y' },
      { k: 'hl', y: yM, x0: A_.x, x1: 1600, t: tSe - .1, du: .4, col: 'y', w: 4, dash: 1, tOut: tCr }, { k: 'chip', x: 1620, y: yM, dy: -26, an: 'l', txt: 'середина 75 200', t: tSe + .1, c: 'y', tOut: tCr },
      { k: 'chip', x: D_.x + 30, y: D_.hi, dy: -84, an: 'l', txt: 'до стопа не хватило ≈ 240 $', t: tVy, c: 'w', tOut: tCr },
      { k: 'ring', x: T_.x, y: yT, rx: 34, ry: 60, t: tCe2 - .1, col: 'y' }, { k: 'chip', x: T_.x - 50, y: yT, dy: 10, an: 'r', txt: '+2 R', t: tCe2 + .1, c: 'g', big: 1, coin: 1 },
      { k: 'cur', keys: [[tK - .3, 1300, 800], [tK, E_.x + 6, E_.cl + 4], [tVh, E_.x + 40, yE + 4], [tZl, D_.x + 6, D_.hi + 4], [tSo, 1500, yS + 6]], clicks: [tVh + .05], tOut: tCr }] };
};
// урок 6: стоп за дырками
TVX.tv_trail = () => {
  const E_ = CN('nov', NV.E), T_ = CN('nov', NV.T), X_ = CN('nov', '11-13 13');
  const tV = at(51, 'взяла'), tPo = at(51, 'пошла'), tD = at(51, 'дырки'), tNd = at(52, 'новая'), tPe = at(52, 'переносите'), tRo = at(52, 'росте'), tPk = at(53, 'пока'), tVe = at(53, 'вернулась', 2), tSr = at(53, 'срабатывает'), tVy = at(53, 'выходите');
  const ts = [tNd, tNd + .9, tPe + .1, tPe + .9, tPe + 2.2, tPe + 3.2];
  const yE = PY('nov', NVP.entry), yT = PY('nov', NVP.target), yX = PY('nov', 69910);
  const els = [PILL('УЧЕБНЫЙ ПРИМЕР · ТА ЖЕ СДЕЛКА'),
    { k: 'hl', y: yE, x0: E_.x, x1: 3040, t: T0 - 5, col: 'n', w: 4 }, { k: 'hl', y: yT, x0: E_.x, x1: 3040, t: T0 - 5, col: 'g', w: 4, dash: 1 },
    { k: 'path', pts: [[E_.x, PY('nov', NVP.stop)], [CN('nov', TRAIL[0][1]).x, PY('nov', NVP.stop)]], t: T0 - 5, du: .1, col: 'r', w: 6 },
    { k: 'ring', x: T_.x, y: yT, rx: 34, ry: 60, t: tV, col: 'y' }, { k: 'chip', x: T_.x - 40, y: yT, dy: -30, an: 'r', txt: 'цель +2 R', t: tV + .2, c: 'g' },
    { k: 'path', pts: [[T_.x + 20, yT + 20], [2760, 1150], [2870, 1450]], t: tPo, du: .6, col: 'g', w: 7, arrow: 1, tOut: tNd - .2 },
    { k: 'chip', x: 2200, y: 1300, an: 'l', txt: 'дырки помогают второй раз', t: tD, c: 'w', tOut: tNd - .2 },
    ...trailEls(ts)];
  ts.forEach(t => snd(t + .2, 'click', -2));
  els.push(CNT(ts.map(t => t + .2), i => `ПЕРЕНОС СТОПА ${i + 1} / 6`, '#EF4444', '#fff'));
  els.push({ k: 'chip', x: 1950, y: 1350, an: 'l', txt: 'на падении — чуть выше дырки, на росте — чуть ниже', t: tRo - .3, c: 'w', tOut: tPk + .4 });
  const L_ = CN('nov', TRAIL[5][1]);
  els.push({ k: 'ring', x: L_.x, y: (CN('nov', TRAIL[5][0]).lo + L_.hi) / 2, rx: 50, ry: 70, t: tPk + .4, col: 'y', tOut: tVe });
  els.push({ k: 'box', x0: X_.x - 14, y0: X_.hi - 12, x1: X_.x + 14, y1: X_.lo + 12, t: tVe, col: 'y' });
  els.push({ k: 'dot', x: X_.x, y: yX, t: tSr, col: 'r' }, { k: 'chip', x: X_.x - 30, y: yX, dy: -90, an: 'r', txt: 'ВЫХОД 69 910', t: tSr + .1, c: 'r' });
  els.push({ k: 'chip', x: X_.x - 30, y: yX, dy: 40, an: 'r', txt: '+3,3 R', t: tVy, c: 'g', big: 1, coin: 1 });
  return { lab: 'BTCUSDT · 1 ч · Bybit', img: 'nov',
    cam: [[T0, 1.2, 1900, 790], [tNd - .5, 1.22, 1920, 800, 'lin'], [tNd + .3, 1.45, 2130, 960], [tPk, 1.47, 2135, 970, 'lin'], [tPk + .6, 1.55, 2240, 1060], [shotEnd(SID), 1.57, 2240, 1070, 'lin']], els };
};
// урок 7: ошибки на той же сделке
TVX.tv_e1 = () => {
  const B_ = CN('nov', NV.B), U_ = CN('nov', NV.U);
  const tPr = at(58, 'продал'), tPo = at(58, 'полторы');
  return { lab: 'BTCUSDT · 1 ч · Bybit', img: 'nov', cam: [[T0, 1.7, 1010, 500], [shotEnd(SID), 1.78, 990, 495, 'lin']],
    els: [STEPT('ОШИБКА 1 · ВХОД БЕЗ ВОЗВРАТА', T0, 'НОЯБРЬ 2026'), NVZ(),
      { k: 'dot', x: B_.x, y: B_.cl, t: tPr, col: 'r' }, { k: 'chip', x: B_.x - 30, y: B_.cl, dy: -10, an: 'r', txt: 'ПРОДАЛИ ВДОГОНКУ', t: tPr + .15, c: 'r' },
      { k: 'path', pts: [[B_.x + 14, B_.cl - 10], [U_.x - 4, U_.hi + 14]], t: tPo - .2, du: .5, col: 'g', w: 7, arrow: 1 },
      { k: 'chip', x: U_.x + 40, y: (B_.cl + U_.hi) / 2 + 60, an: 'l', txt: '+1 620 $ против за 2 ч', t: tPo + .1, c: 'g' }] };
};
TVX.tv_e2 = () => {
  const E_ = CN('nov', NV.E), D_ = CN('nov', NV.D), T_ = CN('nov', NV.T);
  const tPs = at(60, 'посередине'), tVy = at(60, 'выбило'), tSd = at(60, 'сделка'), tCe = at(60, 'цели'), tSt = at(60, 'стоп', 3), tZa = at(60, 'запасом');
  const yE = PY('nov', NVP.entry), yS = PY('nov', NVP.stop), yT = PY('nov', NVP.target), yM = PY('nov', NVP.mid);
  return { lab: 'BTCUSDT · 1 ч · Bybit', img: 'nov',
    cam: [[T0, 1.6, 1150, 520], [tSd - .2, 1.6, 1160, 520, 'lin'], [tSd + .7, 1.25, 1850, 660], [tSt - .3, 1.25, 1850, 660, 'lin'], [tSt + .5, 1.55, 1250, 520], [shotEnd(SID), 1.57, 1250, 520, 'lin']],
    els: [STEPT('ОШИБКА 2 · СТОП ВНУТРИ ДЫРКИ', T0, 'НОЯБРЬ 2026'), NVZ(), { k: 'hl', y: yE, x0: E_.x, x1: 2680, t: T0 - 5, col: 'n', w: 4 },
      { k: 'hl', y: yM, x0: E_.x, x1: 2680, t: tPs - .1, du: .5, col: 'r', w: 5, dash: 1 }, { k: 'chip', x: E_.x - 20, y: yM, dy: -26, an: 'r', txt: 'СТОП ПОСЕРЕДИНЕ 75 200', t: tPs + .1, c: 'r' },
      { k: 'box', x0: D_.x - 15, y0: D_.hi - 12, x1: D_.x + 15, y1: D_.lo + 12, t: tVy, col: 'y' },
      { k: 'xmark', x: D_.x, y: yM, t: tVy + .15 }, { k: 'chip', x: D_.x + 40, y: yM, dy: -92, an: 'l', txt: 'ВЫБИЛО', t: tVy + .2, c: 'r', snd: false },
      { k: 'ring', x: T_.x, y: yT, rx: 34, ry: 60, t: tCe - .2, col: 'y' }, { k: 'chip', x: T_.x + 40, y: yT, dy: 20, an: 'l', txt: '+2 R без нас', t: tCe, c: 'g', big: 1 },
      { k: 'hl', y: yS, x0: E_.x - 150, x1: 2680, t: tSt, du: .5, col: 'r', w: 7 }, { k: 'chip', x: 1560, y: yS, dy: -80, an: 'l', txt: 'СТОП ЗА ДЫРКОЙ 75 780 ✓', t: tSt + .2, c: 'r' },
      { k: 'chip', x: 1560, y: yS, dy: -150, an: 'l', txt: '+0,1 % запас', t: tZa, c: 'w' }] };
};
// итог: задание — 10 дырок на истории (1 ч, 10–16.10)
TVX.tv_task = () => {
  const tZd = at(71, 'задание'), tOt = at(71, 'отмотайте'), tNa = at(71, 'найдите'), tZp = at(71, 'запишите'), tVe = at(71, 'вернулась'), tVh = at(71, 'вход'), tCe = at(71, 'цель');
  const idx = [44, 61, 65, 72, 75, 78, 103, 113, 115, 139], els = [STEPT('ЗАДАНИЕ', tZd, 'BTC · 1 Ч · НАЗАД ПО ИСТОРИИ')];
  idx.forEach((i, j) => { const a = CA('novb', i - 1), b = CA('novb', i), c = CA('novb', i + 1), t = tNa + .5 + j * .16;
    const up = b.c === 'g', y0 = up ? c.lo : a.lo, y1 = up ? a.hi : c.hi;
    els.push({ k: 'zone', x0: a.x, x1: a.x + 150, y0, y1, t, col: 't', a: .32, snd: false }); snd(t, 'tick', -6);
  });
  els.push(CNT(idx.map((_, j) => tNa + .5 + j * .16), j => `дырок найдено: ${j + 1} / 10`, '#FFD60A'));
  const cell = (txt, t, c) => `<td style="padding:14px 22px;border-top:1.5px solid #EEF1F5"><span ${U(t, 8, 12)} style="display:inline-block;font:800 36px Mont;color:${c}">${txt}</span></td>`;
  snd(tZp, 'click', 0); snd(tVe, 'click', -2); snd(tVh, 'click', -2); snd(tCe, 'click', -2);
  const outer = `<div class="abs" style="left:330px;top:700px;width:1260px;background:#fff;border-radius:26px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.45)" data-a="${A('up', tZp - .1, 10, 'outCubic', 60)}">
    <table style="width:100%;border-collapse:collapse;font:700 30px Inter;color:#5B6472;text-align:left"><tr style="background:#FFD60A;color:#0E1116"><th style="padding:16px 22px">дырка</th><th style="padding:16px 22px">вернулась?</th><th style="padding:16px 22px">вход по правилам?</th><th style="padding:16px 22px">что раньше?</th></tr>
    <tr>${cell('№ 1', tZp + .1, '#0E1116')}${cell('да', tVe, '#15924A')}${cell('да', tVh, '#15924A')}${cell('цель', tCe, '#15924A')}</tr></table></div>`;
  return { lab: 'BTCUSDT · 1 ч · Bybit', img: 'novb', outer,
    cam: [[T0, 1.45, 2140, 880], [tOt, 1.45, 2140, 880, 'lin'], [tOt + .9, 1.45, 1150, 880], [tNa + .1, 1.45, 1140, 880, 'lin'], [tNa + .6, 1.0, 1600, 880], [shotEnd(SID), 1.03, 1600, 870, 'lin']], els };
};

function buildTVX(root) {
  const sp = TVX[SID](); window._tvx = sp;
  for (const e of sp.els) {
    if (e.t === undefined || e.t < T0 - .05 || e.snd === false) continue;
    if (e.k === 'ring') CIRC(e.t); else if (e.k === 'chip' || e.k === 'term') { snd(e.t, 'click', -3); if (e.coin) COIN(e.t); } else if (e.k === 'zone' || e.k === 'hl' || e.k === 'box') snd(e.t, 'pik', -10);
    else if (e.k === 'dot') snd(e.t, 'tick', -8); else if (e.k === 'fix' && e.t > T0 + .05) snd(e.t, 'click', -4);
    else if (e.k === 'finger') snd(e.t, 'bloop', -12); else if (e.k === 'xmark') snd(e.t, 'thud', -12, 0, 1.2);
    if (e.k === 'cur') (e.clicks || []).forEach(t => snd(t, 'click', 2));
  }
  const enter = ['tv_sig', 'tv_s1', 'tv_n1', 'tv_find', 'tv_task', 'g_sub', 'tv_trail', 'tv_e1', 'tv_e2'].includes(SID) ? `data-a="${A('up', T0 + .01, 8, 'outCubic', 50)}"` : '';
  snd(T0 + .02, 'pik', -10);
  root.innerHTML = `<div class="bg"></div><div class="cam" ${drift(T0, shotEnd(SID), 1.012)}>
    <div style="position:absolute;inset:0;${sp.small ? 'transform:translate(0,-34px) scale(.84);transform-origin:50% 0' : ''}"><div class="tvw" ${enter}><div class="top" style="position:relative"><i></i><i></i><i></i><span>TradingView · ${sp.lab}</span></div>
      <div class="tvv" style="background:#000"><div class="tvx"><img id="im0" src="${IMG[sp.img]}"></div><svg id="ov" class="abs" style="left:0;top:0;overflow:visible" width="1600" height="858"></svg><div id="hov" class="abs" style="inset:0"></div></div></div></div></div>${sp.outer || ''}`;
}
const FIBL = [0, .5, .618, .786, 1];
const FIBC = { '0': '#9AA4B2', '0.5': '#B9C3D2', '0.618': '#2FE6CB', '0.786': '#5B8CFF', '1': '#9AA4B2' };
function postTVX(root) {
  const t = T0 + G.F / 30, sp = window._tvx;
  const ck = i => sp.cam.map(c => [c[0], c[i], c[4]]);
  const z = kv(ck(1), t), k = TVK0 * z;
  let cx = kv(ck(2), t), cy = kv(ck(3), t);
  if (sp.img === 'nov') cy -= 110 * cl01((z - 1.3) / .3);      // ноябрь лежит у верхнего края записи: при наезде опускаем кадр (сверху — чёрный фон графика)
  const hw = 800 / k, hh = 429 / k;
  cx = Math.max(hw, Math.min(3200 - hw, cx)); cy = Math.max(z > 1.05 ? hh - 260 : hh, Math.min(1800 - hh, cy));
  const X = sx => 800 + (sx - cx) * k, Y = sy => 429 + (sy - cy) * k;
  root.querySelector('#im0').style.transform = `translate(${X(0)}px,${Y(0)}px) scale(${k})`;
  const cov = cl01((z - 1.0) / .15);          // при наезде панели TradingView сверху срезаны камерой — закрываем их фоном графика целиком
  let s0 = cov > 0 ? `<rect x="0" y="0" width="1600" height="${Math.max(0, Y(150))}" fill="#000" opacity="${cov}"/>` : '';
  const E = (a, d = .3) => G.E.outCubic(cl01((t - a) / d));
  let s = '', h = '';
  for (const e of sp.els) {
    const a0 = e.t ?? -1e9;
    let al = cl01((t - a0) / .25); if (e.tOut !== undefined) al *= 1 - cl01((t - e.tOut) / .25);
    if (al <= 0) continue;
    const c = COL[e.col] || e.col || '#fff';
    const yv = v => Array.isArray(v) ? kv(v, t) : v;
    if (e.k === 'zone') {
      const g = E(a0, .4), x0 = X(e.x0), x1 = x0 + (X(e.x1) - x0) * g, y0 = Y(yv(e.y0)), y1 = Y(yv(e.y1));
      s += `<g opacity="${al}"><rect x="${x0}" y="${Math.min(y0, y1)}" width="${x1 - x0}" height="${Math.abs(y1 - y0)}" fill="${c}" fill-opacity="${e.a ?? .22}"/>${e.line === false ? '' : `<line x1="${x0}" x2="${x1}" y1="${y0}" y2="${y0}" stroke="${c}" stroke-width="3"/><line x1="${x0}" x2="${x1}" y1="${y1}" y2="${y1}" stroke="${c}" stroke-width="3"/>`}</g>`;
    } else if (e.k === 'hl') {
      const g = E(a0, e.du ?? .4), x0 = X(e.x0), x1 = x0 + (X(e.x1) - x0) * g;
      s += `<line x1="${x0}" x2="${x1}" y1="${Y(e.y)}" y2="${Y(e.y)}" stroke="${c}" stroke-width="${e.w || 4}" ${e.dash ? 'stroke-dasharray="16 10"' : ''} opacity="${al}"/>`;
    } else if (e.k === 'ring') {
      const g = E(a0, .45), rx = Math.max(e.rx * k + 12, 30), ry = Math.max(e.ry * k + 12, 30), L = Math.PI * (3 * (rx + ry) - Math.sqrt((3 * rx + ry) * (rx + 3 * ry)));
      s += `<ellipse cx="${X(e.x)}" cy="${Y(e.y)}" rx="${ry}" ry="${rx}" fill="none" stroke="${c}" stroke-width="5" stroke-dasharray="${L}" stroke-dashoffset="${L * (1 - g)}" transform="rotate(-90 ${X(e.x)} ${Y(e.y)})" opacity="${al}"/>`;
    } else if (e.k === 'dot') {
      const g = G.E.outBack(cl01((t - a0) / .3));
      s += `<circle cx="${X(e.x)}" cy="${Y(e.y)}" r="${12 * g}" fill="${c}" stroke="#0B0C0E" stroke-width="3" opacity="${al}"/>`;
    } else if (e.k === 'path' || e.k === 'box') {
      const pts = e.k === 'box' ? [[e.x0, e.y0], [e.x1, e.y0], [e.x1, e.y1], [e.x0, e.y1], [e.x0, e.y0]] : e.pts;
      const P = pts.map(p => [X(p[0]), Y(p[1])]);
      let L = 0; const seg = []; for (let i = 1; i < P.length; i++) { const d = Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]); seg.push(d); L += d; }
      let rem = L * (e.k === 'box' ? E(a0, .35) : G.E.inOutSine(cl01((t - a0) / (e.du || .8)))), d = `M${P[0][0]},${P[0][1]}`, last = P[0], ang = 0;
      for (let i = 1; i < P.length && rem > 0; i++) { const f = Math.min(1, rem / Math.max(seg[i - 1], 1e-6)); last = [P[i - 1][0] + (P[i][0] - P[i - 1][0]) * f, P[i - 1][1] + (P[i][1] - P[i - 1][1]) * f]; ang = Math.atan2(P[i][1] - P[i - 1][1], P[i][0] - P[i - 1][0]); d += ` L${last[0]},${last[1]}`; rem -= seg[i - 1]; }
      s += `<path d="${d}" fill="none" stroke="${c}" stroke-width="${e.w || 5}" stroke-linecap="round" stroke-linejoin="round" ${e.dash ? 'stroke-dasharray="14 12"' : ''} opacity="${al}"/>`;
      if (e.arrow && t > a0 + .05) { const A1 = ang + 2.6, A2 = ang - 2.6, r = 24; s += `<path d="M${last[0] + r * Math.cos(A1)},${last[1] + r * Math.sin(A1)} L${last[0]},${last[1]} L${last[0] + r * Math.cos(A2)},${last[1] + r * Math.sin(A2)}" fill="none" stroke="${c}" stroke-width="${e.w || 5}" stroke-linecap="round" stroke-linejoin="round" opacity="${al}"/>`; }
    } else if (e.k === 'fib') {
      const u = G.E.inOutCubic(cl01((t - a0) / e.du)), xs = X(e.x0), ys = Y(e.y0), xe = X(e.x0 + (e.x1 - e.x0) * u), ye = Y(e.y0 + (e.y1 - e.y0) * u), xr = Math.max(xe, X(e.xr));
      const dimf = e.dimTo ?? 1;
      s += `<line x1="${xs}" y1="${ys}" x2="${xe}" y2="${ye}" stroke="#B9C3D2" stroke-width="3" stroke-dasharray="10 8" opacity="${al * dimf}"/>`;
      for (const f of FIBL) { const y = ye + (ys - ye) * f; s += `<line x1="${xs}" x2="${xr}" y1="${y}" y2="${y}" stroke="${FIBC[String(f)]}" stroke-width="3" opacity="${al * dimf}"/>`; }
    } else if (e.k === 'finger') {
      // рисованный полупрозрачный палец закрывает свечу (стиль A): выезжает снизу; соседи видны
      const u = E(a0, .4), w = Math.max(34, TD.sep.sp * k * 1.5), x = X(e.x) - w / 2, y = Y(e.y) - 22 * k - 12 + (1 - u) * 500, H = 900 - y + 60;
      s += `<g opacity="${al * .78}"><rect x="${x}" y="${y}" width="${w}" height="${H}" rx="${w / 2}" fill="#E9C2A0"/><rect x="${x + w * .16}" y="${y + w * .14}" width="${w * .68}" height="${w * .8}" rx="${w * .3}" fill="#F6DCC6" stroke="#D9A982" stroke-width="2"/></g>`;
    } else if (e.k === 'xmark') {
      const g = G.E.outBack(cl01((t - a0) / .3)), r = 18 * g;
      s += `<g opacity="${al}" stroke="#EF4444" stroke-width="8" stroke-linecap="round"><line x1="${X(e.x) - r}" y1="${Y(e.y) - r}" x2="${X(e.x) + r}" y2="${Y(e.y) + r}"/><line x1="${X(e.x) + r}" y1="${Y(e.y) - r}" x2="${X(e.x) - r}" y2="${Y(e.y) + r}"/></g>`;
    } else if (e.k === 'chip') {
      const [bg, fg] = CHIPC[e.c || 'w'], u = E(a0, .3), tr = e.an === 'l' ? '0' : e.an === 'r' ? '-100%' : '-50%';
      h += `<div class="tchip" style="left:${X(e.x) + (e.dx || 0)}px;top:${Y(e.y) + (e.dy || 0)}px;background:${bg};color:${fg};opacity:${al};transform:translate(${tr},${(1 - u) * 14}px);${e.big ? 'font-size:60px;padding:10px 28px' : ''}">${e.txt}</div>`;
    } else if (e.k === 'cnt') {
      let i = 0; e.ts.forEach((x, j) => { if (t >= x) i = j; });
      h += `<span class="tchip" style="left:auto;right:120px;bottom:24px;top:auto;background:${e.c};color:${e.fg};opacity:${al}">${e.txt(i)}</span>`;
    } else if (e.k === 'fix') {
      h += `<div style="position:absolute;inset:0;opacity:${al};transform:translateY(${(1 - E(a0, .3)) * 12}px)">${e.html}</div>`;
    } else if (e.k === 'cur') {
      const ks = e.keys; let px = ks[0][1], py = ks[0][2];
      for (let i = 1; i < ks.length; i++) {
        const [tb, xb, yb] = ks[i], [ta] = ks[i - 1], mv = Math.min(.7, (tb - ta) * .85);
        if (t >= tb) { px = xb; py = yb; } else if (t > tb - mv) { const u = G.E.inOutCubic((t - (tb - mv)) / mv); px = ks[i - 1][1] + (xb - ks[i - 1][1]) * u; py = ks[i - 1][2] + (yb - ks[i - 1][2]) * u; break; } else break;
      }
      let ca = cl01((t - (ks[0][0] - .3)) / .25); if (e.tOut !== undefined) ca *= 1 - cl01((t - e.tOut) / .25);
      let press = 1, rip = '';
      for (const tc of (e.clicks || [])) { const d = t - tc; if (d > -0.08 && d < .12) press = .86; if (d >= 0 && d < .45) rip += `<circle cx="${X(px)}" cy="${Y(py)}" r="${10 + d * 90}" fill="none" stroke="#FFD60A" stroke-width="4" opacity="${1 - d / .45}"/>`; }
      s += rip;
      h += `<svg style="position:absolute;left:${X(px) - 4}px;top:${Y(py) - 3}px;opacity:${ca};transform:scale(${press});transform-origin:4px 3px;filter:drop-shadow(0 4px 8px rgba(0,0,0,.6))" width="44" height="58" viewBox="0 0 44 58"><path d="M4 3 L4 46 L15 36 L23 54 L31 50 L23 33 L38 33 Z" fill="#fff" stroke="#0E1116" stroke-width="3" stroke-linejoin="round"/></svg>`;
    }
  }
  root.querySelector('#ov').innerHTML = s0 + s; root.querySelector('#hov').innerHTML = h;
}

/* ================= ЗАПУСК ================= */
const B = { hook: buildHook, blur: buildBlur, month: buildMonth, candle: buildCandle, mirror: buildMirror, why: buildWhy, two: buildTwoWays, entry: buildEntry, size: buildSize,
  bars: buildBars, half: buildHalf, err: buildErr, minute: buildMinute, fee: buildFee, novm: buildNovm, stats: buildStats, allrules: buildAllRules, democard: buildDemoCard,
  endcard: buildEnd, zast: buildZast, tvx: buildTVX };
const POSTF = { tvx: postTVX };
function shotInfo(id) {
  const s = SHOTS.find(x => x[0] === id); if (s) return { kind: s[2], o: s[3] || {}, gap: null };
  const g = GAPSHOTS[id]; return { kind: g[0], o: g[1], gap: id };
}
window.BUILD = {}; window.POST = {};
const ALL = [...SHOTS.map(s => s[0]), ...Object.keys(GAPSHOTS)];
for (const id of ALL) {
  const { kind, o } = shotInfo(id);
  window.BUILD[id] = root => { if (kind === 'host') { document.body.style.background = 'transparent'; buildHost(root, id, o); } else if (kind !== 'stock') { document.body.style.background = '#F4F6FA'; B[kind](root, o); } };
  window.POST[id] = root => { KF(root); if (POSTF[kind]) POSTF[kind](root); };
  const sec = document.createElement('section'); sec.className = 'scene'; sec.id = id; document.body.appendChild(sec);
}
/* режим «сбор звуков»: ?s=none — прогнать все кадры монтажа вхолостую и собрать window.AUD */
if (SID === 'none') {
  for (const s of SHOTS) { SID = s[0]; T0 = s[1]; CURGAP = null; CUREND = shotEnd(SID); const { kind, o } = shotInfo(SID); const d = document.createElement('div'); try { if (kind === 'host') buildHost(d, SID, o); else if (kind !== 'stock') B[kind](d, o); } catch (e) { ERR.push(SID + ': ' + e); } }
  for (const [anchor, , gid] of GAPS) { if (SHOTS.find(x => x[0] === gid)) continue; SID = gid; T0 = 0; CURGAP = gid; CUREND = GAPS.find(g => g[2] === gid)[1]; const { kind, o } = shotInfo(gid); const d = document.createElement('div'); try { B[kind](d, o); } catch (e) { ERR.push(gid + ': ' + e); } }
  SID = 'none'; CURGAP = null;
} else { const { gap } = shotInfo(SID); if (gap) CURGAP = gap; }
window.ERRS = ERR;
G.run();
