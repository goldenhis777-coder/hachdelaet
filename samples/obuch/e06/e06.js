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
   SHOTS = [[id, старт (сек голоса voice_final), вид, параметры]]. Вид host — только внутри кусков HeyGen (heygen/heygen_map.json: реплики 0, 2–5,
   9, 11–15, 18, 22–24, 27, 34, 40, 44–45, 54–56, 58–59, 61–62). Остальное — рисованные схемы стиля A и график Bybit (запись tv_live, BYBIT:BTCUSDT.P).
   Решение владельца 19.12: живого примера с ценами и итогами нет — только схемы; практика — на настоящем графике Bybit без регистрации. */
const HOST = (crop, o = {}) => Object.assign({ crop }, o);
window.SHOTS = [
  // ---------- ХУК: первый кадр — Макс ----------
  ['h0', 0.0, 'host', HOST('wide')],
  ['g_stack', at(0, 'чтобы') - .12, 'stack'],
  ['h1', 14.82, 'host', HOST('close')],
  ['g_ladder', at(2, 'дневной') - .2, 'ladder'],
  ['h2', ls(3) - .1, 'host', HOST('wide', { cap: [['ПРОБОЙ', at(3, 'пробой')], ['И', at(3, 'и')], ['РЕТЕСТ', at(3, 'ретест'), 1]], capOut: at(3, 'покажу') - .1 })],
  ['h3', ls(4) - .1, 'host', HOST('close')],
  // ---------- ШАГ 1 — ДНЕВНОЙ ГРАФИК ----------
  ['h4', 41.0, 'host', HOST('wide')],
  ['g_day', ls(6) - .04, 'day'],
  ['h5', ls(9) - .05, 'host', HOST('close')],
  ['g_stops', at(9, 'обычно') - .12, 'stops'],
  ['h6', ls(11) - .03, 'host', HOST('wide')],
  ['g_three', at(11, 'цена') - .12, 'three'],
  ['h7', ls(12) - .04, 'host', HOST('wide', { cap: [['РЫНОК', at(12, 'рынок', 2)], ['САМ', at(12, 'сам')], ['ПОКАЗЫВАЕТ', at(12, 'показывает'), 1]], capOut: le(12) + .1 })],
  ['h8', ls(13) - .04, 'host', HOST('close')],
  ['h9', ls(14) - .04, 'host', HOST('wide', { sub: 1 })],
  // ---------- ШАГ 2 — 15 МИНУТ, ПРОБОЙ ----------
  ['h10', 118.47, 'host', HOST('close')],
  ['g_m15', ls(16) - .03, 'm15'],
  ['h11', ls(18) - .03, 'host', HOST('wide')],
  ['g_fake', at(18, 'цена') - .12, 'fake'],
  ['g_close', ls(19) - .04, 'close'],
  ['g_ex', ls(20) - .04, 'ex'],
  ['h12', ls(22) - .04, 'host', HOST('close')],
  ['h13', ls(23) - .03, 'host', HOST('sh1', { card: 'tg' })],
  // ---------- ШАГ 3 — 5 МИНУТ, ВХОД ----------
  ['h14', 179.6, 'host', HOST('wide')],
  ['g_retest', ls(25) - .04, 'retest'],
  ['h15', ls(27) - .03, 'host', HOST('wide', { cap: [['НЕТ', at(27, 'нет')], ['СВЕЧИ', at(27, 'свечи')], ['—', at(27, 'свечи') + .3], ['НЕТ', at(27, 'нет', 2)], ['СДЕЛКИ', at(27, 'сделки'), 1]], capOut: at(27, 'цена') - .1 })],
  ['g_four', ls(28) - .04, 'four'],
  ['g_hammer', ls(29) - .04, 'hammer'],
  ['g_star', ls(32) - .04, 'star'],
  ['h16', ls(34) - .05, 'host', HOST('close')],
  ['g_bull', ls(35) - .04, 'bull'],
  ['g_bear', ls(38) - .04, 'bear'],
  ['g_rr', ls(39) - .04, 'rr'],
  // ---------- ИТОГ НА КАРТОЧКЕ ----------
  ['h17', 329.0, 'host', HOST('wide')],
  ['g_card', ls(41) - .04, 'card'],
  ['h18', 358.26, 'host', HOST('wide', { cap: [['НЕ', at(44, 'каждый') - .15], ['КАЖДЫЙ', at(44, 'каждый')], ['ДЕНЬ', at(44, 'день')], ['—', at(44, 'день') + .25], ['И', at(44, 'и', 2)], ['ЭТО', at(44, 'это')], ['НОРМАЛЬНО', at(44, 'нормально'), 1]], capOut: le(44) + .2 })],
  ['h19', 366.2, 'host', HOST('close')],
  // ---------- ПРАКТИКА (график Bybit) ----------
  ['tv_open', 375.42, 'tvx'],
  ['tv_tf', ls(47) - .04, 'tvx'],
  ['tv_mark', ls(48) - .04, 'tvx'],
  ['tv_15a', ls(49) - .04, 'tvx'],
  ['tv_15b', at(49, 'минут') + .05, 'tvx'],
  ['tv_step', ls(50) - .04, 'tvx'],
  ['tv_check', ls(51) - .04, 'tvx'],
  ['tv_setup', ls(52) - .04, 'tvx'],
  ['tv_rec', ls(53) - .04, 'tvx'],
  ['h20', ls(54) - .02, 'host', HOST('wide')],
  ['h21', ls(55) - .03, 'host', HOST('wide', { cap: [['СТОПЫ', at(55, 'стопы')], ['БУДУТ', at(55, 'будут')], ['У', at(55, 'любой') - .12], ['ЛЮБОЙ', at(55, 'любой'), 1], ['СТРАТЕГИИ', at(55, 'стратегии'), 1]], capOut: at(55, 'когда') - .1 })],
  ['h22', ls(56) - .03, 'host', HOST('close')],
  ['g_coins', at(56, 'прогоняйте') - .12, 'coins'],
  ['tv_today', ls(57) - .04, 'tvx'],
  ['h23', ls(58) - .02, 'host', HOST('close')],
  ['h24', ls(59) - .03, 'host', HOST('wide')],
  // ---------- ФИНАЛ ----------
  ['g_final', 476.62, 'final'],
  ['h25', 487.0, 'host', HOST('close')],
  ['h26', ls(62) - .03, 'host', HOST('wide', { cap: [['СКОЛЬКО', at(62, 'сколько')], ['СЕТАПОВ', at(62, 'сетапов'), 1], ['НАШЛИ?', at(62, 'нашли')]], capOut: le(62) + .2 })],
  ['g_end', ls(63) - .08, 'endcard'],
];
// вставки без голоса: [секунда голоса, длительность (сек исходной скорости), кадр]. Заставки шагов — ровно на старт следующего куска.
window.GAPS = [[41.0, 2.4, 'z1'], [118.47, 2.4, 'z2'], [179.6, 2.4, 'z3'], [358.26, 4.6, 'g_card'], [375.42, 2.4, 'z4']];
window.GAPSHOTS = {
  z1: ['zast', { n: 'ШАГ 1 из 3', t: 'ДНЕВНОЙ<br>ГРАФИК', ic: 'day' }], z2: ['zast', { n: 'ШАГ 2 из 3', t: '15 МИНУТ:<br>ПРОБОЙ', ic: 'brk' }],
  z3: ['zast', { n: 'ШАГ 3 из 3', t: '5 МИНУТ:<br>ВХОД', ic: 'ham' }], z4: ['zast', { n: 'ПРАКТИКА', t: 'ПРОВЕРКА<br>НА ИСТОРИИ', ic: 'cur' }],
};
window.END = ls(63) - .08 + 20.0;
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
      const grow = m.grow ? `growy ${fr(t)} ${m.grow} ${m.ea || 'outCubic'}` : (t > T0 + .02 ? `up ${fr(t)} 7 outCubic 18` : '');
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
const THUMB = c => `<svg width="44" height="44" viewBox="0 0 24 24"><path fill="${c}" d="M2 10h4v11H2zM8 21h9.2c.9 0 1.7-.6 1.9-1.5l1.8-7A2 2 0 0 0 19 10h-5.3l.8-3.9c.1-.6-.1-1.2-.5-1.6L13 3.5 8 9.3z"/></svg>`;
// плашка «ПОДПИСАТЬСЯ · 👍» внизу слева (решение владельца 17.12), на словах «подпишитесь … лайк»
function subPlate() {
  const tS = at(14, 'подпишитесь'), tL = at(14, 'лайк'), tOut = at(14, 'помогает') + .45;
  snd(tS - .1, 'click', 0, -.6); snd(tL + .05, 'pik', -6, -.6, 1.2);
  return `<div class="subp" data-a="${A('left', tS - .25, 11, 'outCubic', 120)}; ${A('outdown', tOut, 9, 'inCubic', 30)}">
      <div class="sb" ${K({ s: [[0, 1], [tS + .1, 1], [tS + .18, .92], [tS + .32, 1]] })}>ПОДПИСАТЬСЯ<div class="abs" style="inset:0;background:${TEAL};mix-blend-mode:screen" ${K({ op: [[0, 0], [tS + .15, 0], [tS + .25, .55], [tS + .9, 0]] })}></div></div>
      <div class="dot"></div>
      <div class="lk" ${K({ s: [[0, 1], [tL - .02, 1], [tL + .1, .86], [tL + .3, 1.12, 'out'], [tL + .5, 1]] })}>${THUMB('#98A1AE')}<div class="abs" style="inset:0;border-radius:50%;background:${TEAL};display:grid;place-items:center" ${K({ op: [[0, 0], [tL, 0], [tL + .12, 1]] })}>${THUMB('#fff')}</div></div></div>`;
}
function buildHost(root, id, o) {
  let h = '';
  if (o.card === 'tg') h += tgCard();
  if (o.sub) h += subPlate();
  const sl = tgSlide(id);
  h += `<div class="cps" ${sl ? `data-a="${A('left', T0 + .2, 10, 'outCubic', 30)}"` : ''}><div class="cpr"><div class="t">ПОДПИСЫВАЙТЕСЬ<br>НА МОЙ TELEGRAM</div>${PLANE}</div>${TG_LINK ? '<div class="s">ССЫЛКА В ОПИСАНИИ</div>' : ''}</div>`;
  if (o.cap) {
    CAPCLK(o.cap[0][1]);
    h += `<div class="kb">` + o.cap.map(([w, t, y], i) => `<span class="${y ? 'y' : ''}" data-a="${A('up', t, 8, 'outCubic', 36)}; ${A('out', o.capOut + i * 4 / 30, 6, 'lin', 0)}">${w}</span>`).join('') + `</div>`;
  }
  root.innerHTML = h;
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

/* ================= выпуск 6: общие куски схем ================= */
const DASHL = (x, y, w, col, t, m = {}) => `<div class="abs" style="left:${x}px;top:${y - (m.th ?? 5) / 2}px;width:${w}px;height:0;border-top:${m.th ?? 5}px ${m.solid ? 'solid' : 'dashed'} ${col};transform-origin:${m.og || 'left'};${m.st || ''}" data-a="growx ${fr(t)} ${m.du ?? 12} inOutSine${m.tOut ? '; ' + OUT(m.tOut) : ''}"></div>`;
const TXT = (x, y, html, t, m = {}) => `<div class="abs nw" style="left:${x}px;top:${y}px;${m.st || ''}" ${t > T0 + .02 ? `data-a="up ${fr(t)} 8 outCubic ${m.amt ?? 16}${m.tOut ? '; ' + OUT(m.tOut) : ''}"` : (m.tOut ? `data-a="${OUT(m.tOut)}"` : '')}>${html}</div>`;
const PL = (txt, cls, fs = 34, st = '') => `<span class="pill ${cls}" style="font-size:${fs}px;${st}">${txt}</span>`;
// стрелка-линия (svg, рисуется): pts — точки в координатах контейнера
function arw(pts, col, t, du = 12, m = {}) {
  const d = pts.map((p, i) => (i ? 'L' : 'M') + p[0] + ',' + p[1]).join(' ');
  const [a, b] = [pts[pts.length - 2], pts[pts.length - 1]], ang = Math.atan2(b[1] - a[1], b[0] - a[0]), r = m.hr ?? 26;
  const h = `M${b[0] + r * Math.cos(ang + 2.55)},${b[1] + r * Math.sin(ang + 2.55)} L${b[0]},${b[1]} L${b[0] + r * Math.cos(ang - 2.55)},${b[1] + r * Math.sin(ang - 2.55)}`;
  const w = m.w ?? 8, out = m.tOut ? `; ${OUT(m.tOut)}` : '';
  return `<svg class="abs" style="left:0;top:0;overflow:visible" width="10" height="10"${m.tOut ? ` data-a="${OUT(m.tOut)}"` : ''}><path d="${d}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${m.dash ? 'stroke-dasharray="16 12"' : ''} data-a="${A('draw', t, du, 'inOutSine')}"/>
    ${m.head === false ? '' : `<path d="${h}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" data-a="${A('fade', t + du / 30 - .05, 4)}"/>`}</svg>`;
}
const DOT = (x, y, col, t, r = 15, m = {}) => `<div class="abs" style="left:${x - r}px;top:${y - r}px;width:${2 * r}px;height:${2 * r}px;border-radius:50%;background:${col};box-shadow:0 0 0 6px #fff,0 6px 18px rgba(14,17,22,.25);z-index:4" data-a="${A('pop', t, 9, 'outBack', .3)}${m.tOut ? '; ' + OUT(m.tOut) : ''}"></div>`;
const RING = (x, y, rx, ry, t, col = '#FFD60A', m = {}) => `<div class="abs" style="left:${x - rx}px;top:${y - ry}px;width:${2 * rx}px;height:${2 * ry}px;border-radius:${Math.min(rx, ry)}px;border:7px solid ${col};z-index:3" data-a="${A('pop', t, 10, 'outBack', .7)}${m.tOut ? '; ' + OUT(m.tOut) : ''}"></div>`;
const CHK2 = (c = GRN, s = 64) => `<span style="display:inline-grid;place-items:center;width:${s}px;height:${s}px;border-radius:50%;background:${c};vertical-align:middle;box-shadow:0 8px 22px ${c}55"><svg width="${s * .55}" height="${s * .55}" viewBox="0 0 54 54"><path d="M12 28l10 10 20-22" stroke="#fff" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></span>`;
const XX2 = (c = '#98A1AE', s = 64) => `<span style="display:inline-grid;place-items:center;width:${s}px;height:${s}px;border-radius:50%;background:${c};vertical-align:middle"><svg width="${s * .5}" height="${s * .5}" viewBox="0 0 54 54"><path d="M14 14l26 26M40 14L14 40" stroke="#fff" stroke-width="8" stroke-linecap="round"/></svg></span>`;
// иконка свечи (svg): [x, верх, верх тела, низ тела, низ, цвет]
const CI = (c, w = 44) => `<rect x="${c[0] - 3}" y="${c[1]}" width="6" height="${c[4] - c[1]}" rx="3" fill="${c[5]}"/><rect x="${c[0] - w / 2}" y="${c[2]}" width="${w}" height="${Math.max(6, c[3] - c[2])}" rx="7" fill="${c[5]}"/>`;
// часы-пирог формирования свечи: 12 долей заполняются от t0 до t1 (15 минут)
function clock(x, y, t0, t1, lab = '15 МИН', tOut) {
  for (let k = 0; k < 4; k++) snd(t0 + (t1 - t0) * k / 4, 'tick', -14);
  const seg = [...Array(12)].map((_, k) => { const a0 = (k / 12) * 2 * Math.PI - Math.PI / 2, a1 = ((k + 1) / 12) * 2 * Math.PI - Math.PI / 2, r = 34;
    return `<path d="M42,42 L${42 + r * Math.cos(a0)},${42 + r * Math.sin(a0)} A${r},${r} 0 0 1 ${42 + r * Math.cos(a1)},${42 + r * Math.sin(a1)} Z" fill="${TEAL}" data-a="${A('fade', t0 + (t1 - t0) * k / 12, 3)}"/>`; }).join('');
  return `<div class="abs" style="left:${x}px;top:${y}px;display:flex;gap:12px;align-items:center;z-index:5" data-a="${A('pop', t0 - .1, 8, 'outBack', .6)}${tOut ? '; ' + OUT(tOut) : ''}">
    <svg width="84" height="84" viewBox="0 0 84 84"><circle cx="42" cy="42" r="40" fill="#fff" stroke="#E4E8EF" stroke-width="3"/>${seg}</svg>
    <span style="font:800 30px Mont;color:#3A3F47">${lab}</span></div>`;
}

/* ---------- ХУК: стопка стратегий сдувается, остаётся одна ---------- */
function buildStack(root) {
  const tH = at(0, 'хватит'), tO = at(0, 'одной'), tN = at(0, 'ни'), tI = at(0, 'индикатора'), t3 = at(1, 'три'), q1 = at(1, 'какую'), q2 = at(1, 'какого') - .1, q3 = at(1, 'где');
  const names = ['RSI + MACD', 'ВОЛНЫ ЭЛЛИОТТА', 'СКОЛЬЗЯЩИЕ СРЕДНИЕ', 'УРОВНИ ФИБОНАЧЧИ', 'СКАЛЬПИНГ', 'ИЧИМОКУ'];
  const BM = `<svg width="34" height="46" viewBox="0 0 34 46"><path d="M3 3h28v40L17 33 3 43z" fill="#FFD60A" stroke="#0E1116" stroke-width="3" stroke-linejoin="round"/></svg>`;
  const rots = [-9, 7, -4, 10, -12, 4];
  let h = names.map((n, i) => {
    const tf = tH + i * .09, ta = T0 + .04 + i * .07; snd(ta, 'pik', -12, (i % 2 ? .3 : -.3)); snd(tf, 'tick', -9);
    return `<div class="abs" style="left:${700 + (i % 3) * 18 - 9}px;top:${300 + i * 10}px;width:520px;height:300px" ${K({ tx: [[tf, 0], [tf + .45, -1500 - i * 80, 'in']], ty: [[tf, 0], [tf + .45, -120 + i * 60, 'in']], rot: [[0, rots[i]], [tf, rots[i]], [tf + .45, rots[i] - 25, 'in']], op: [[0, 1], [tf + .3, 1], [tf + .45, 0]] })}>
      <div class="box3" style="position:absolute;inset:0;padding:40px 44px" ${POP(ta, 8, .8)}><div style="font:700 26px Mont;letter-spacing:.14em;color:#98A1AE">СТРАТЕГИЯ</div>
      <div style="font:900 52px/1.05 Mont;color:#0E1116;margin-top:18px;white-space:nowrap">${n}</div><div class="abs" style="right:34px;top:0">${BM}</div>
      <svg class="abs" style="left:44px;bottom:36px" width="430" height="70"><path d="M0 50 C60 10 90 60 150 30 S260 0 300 40 S380 60 430 10" fill="none" stroke="#C9CED6" stroke-width="6"/></svg></div></div>`;
  }).join('');
  // одна: «?» → потом сдвигается влево и превращается в три вопроса
  const tMv = t3 - .15;
  h += `<div class="abs" style="left:700px;top:330px;width:520px;height:380px" ${K({ tx: [[tMv, 0], [tMv + .5, -470]], ty: [[tMv, 0], [tMv + .5, -20]] })}>
    <div class="box3" style="position:absolute;inset:0;display:grid;place-items:center;border:6px solid #0E1116" ${POP(tO - .05, 10, .7)}>
      <div style="text-align:center"><div style="font:700 28px Mont;letter-spacing:.16em;color:#00957F">ОДНА СТРАТЕГИЯ</div><div style="font:900 190px/1 Mont;color:#0E1116">?</div></div></div>
    <div class="abs nw" style="left:0;right:0;top:420px;text-align:center" ${U(tN, 9, 20)}>${PL('0 ИНДИКАТОРОВ', 'yl', 44)}</div></div>`;
  snd(tO - .05, 'pik', -6, 0, 1.1); snd(tN, 'click', 0);
  const qs = [['КУДА СМОТРЕТЬ?', 'вверх или вниз сегодня', q1], ['ОТКУДА ВХОДИТЬ?', 'от какого уровня', q2], ['ГДЕ СТОП?', 'куда ставить защиту', q3]];
  const nx = i => i + 1 < qs.length ? qs[i + 1][2] : 1e9;
  h += `<div class="abs" style="left:880px;top:190px;width:880px">` + qs.map(([a, b, t], i) => { snd(t, 'click', 2, .4); snd(t + .04, 'pik', -10, .4);
    return `<div class="box3" style="margin-bottom:28px;padding:30px 40px;display:flex;gap:28px;align-items:center" ${U(t, 9, 30)}>
      <div class="abs" style="inset:0;border-radius:28px;background:#FFF6CC" ${K({ op: [[0, 0], [t - .05, 0], [t + .2, 1], [nx(i) - .05, 1], [nx(i) + .2, 0]] })}></div>
      <span style="position:relative;width:76px;height:76px;border-radius:50%;flex:none;display:grid;place-items:center;font:900 38px Mont;background:#FFD60A">${i + 1}</span>
      <div style="position:relative"><div class="nw" style="font:900 58px/1.05 Mont">${a}</div><div class="aux" style="font-size:36px;margin-top:6px">${b}</div></div></div>`; }).join('') + `</div>`;
  h += `<div class="abs nw" style="left:880px;top:110px" ${U(t3, 9, 16)}><span class="kick" style="font-size:30px">ОТВЕЧАЕТ НА 3 ВОПРОСА</span></div>`;
  root.innerHTML = NOCARD(h, { cam: camKeys([[T0, 1.04, 960, 520], [tH - .1, 1.04, 960, 520, 'lin'], [tO + .3, 1.08, 960, 540], [tMv, 1.08, 960, 540, 'lin'], [tMv + .6, 1.0, 960, 540], [shotEnd(SID), 1.02, 1000, 540, 'lin']]) });
}

/* ---------- ХУК: три графика сверху вниз ---------- */
function buildLadder(root) {
  const tD = at(2, 'дневной'), t15 = at(2, 'пятнадцать'), t5 = at(2, 'пять'), tS = at(2, 'сверху'), tV = at(2, 'вниз'), tE = at(2, 'есть'), tN = at(2, 'нет');
  const W = [[170, 120, '1 ДЕНЬ', tD, 7, 54], [680, 360, '15 МИНУТ', t15, 16, 24], [1190, 600, '5 МИНУТ', t5, 30, 12]];
  let h = W.map(([x, y, lab, t, n, cw], j) => {
    snd(t, 'pik', -6, -.4 + j * .4);
    let c = '', p = 10; const Q = [];
    for (let i = 0; i < n; i++) { const r = Math.sin(i * 1.9 + j) * 1.6 + Math.sin(i * .5 + j * 2) * 1.1 + .35, op = p, cl = p + r; const hi = Math.max(op, cl) + .5 + Math.abs(Math.sin(i * 3.1)) * .5, lo = Math.min(op, cl) - .5 - Math.abs(Math.cos(i * 2.3)) * .5; Q.push([op, hi, lo, cl]); p = cl; }
    const mn = Math.min(...Q.map(q => q[2])), mxx = Math.max(...Q.map(q => q[1]));
    const S = sch({ x0: 40 + cw * .6, dx: (480 - cw) / Math.max(1, n - 1), y0: 300, p0: mn, k: 200 / (mxx - mn), w: cw });
    Q.forEach((q, i) => { c += S.cand(i, ...q, T0 - 5); });
    return `<div class="box3" style="position:absolute;left:${x}px;top:${y}px;width:560px;height:330px;overflow:hidden" ${U(t, 10, 40)}>
      <div class="abs" style="left:24px;top:20px"><span class="pill ${j === 0 ? 'yl' : 'gr'}" style="font-size:32px">${lab}</span></div><div class="abs" style="inset:0">${c}</div></div>`;
  }).join('');
  h += arw([[450, 452], [450, 520], [650, 520]], INK, tS - .1, 10, { w: 9 }) + arw([[960, 692], [960, 760], [1160, 760]], INK, tS + .25, 10, { w: 9 });
  snd(tS, 'click', 0); snd(tV, 'click', 0);
  h += TXT(1190, 950, `${PL('СДЕЛКА ЕСТЬ', 'gn', 40)} <span class="aux" style="margin:0 10px">или</span> <span style="opacity:0" ${K({ op: [[0, 0], [tN - .05, 0], [tN + .15, 1]] })}>${PL('НЕТ', 'gr', 40)}</span>`, tE);
  snd(tE, 'pik', -6); snd(tN, 'click', -2);
  root.innerHTML = NOCARD(h, { cam: camKeys([[T0, 1.06, 700, 380], [t15 - .2, 1.06, 720, 400, 'lin'], [t5 + .3, 1.0, 960, 540], [tE - .3, 1.0, 960, 560, 'lin'], [tE + .4, 1.0, 960, 560], [shotEnd(SID), 1.0, 960, 560, 'lin']]) });
}

/* ---------- ШАГ 1: дневной график, вчерашние максимум и минимум ---------- */
const DAYC = [[9, 11.5, 6, 7], [7, 9.6, 4.5, 8.8], [8.8, 13, 8, 12.2], [12.2, 12.9, 9, 10], [10, 14.6, 9.4, 13.8], [13.8, 16, 12.6, 12.9], [12.9, 15.2, 11.2, 14.6],
  [14.6, 17.8, 13.9, 16.9], [16.9, 18.2, 13.2, 14.1], [14.1, 15.4, 11.6, 14.0], [14.0, 21.0, 9.6, 17.2], [17.2, 19.2, 15.8, 18.6]];
function buildDay(root) {
  const tTV = at(6, 'трейдинг'), tB = at(6, 'биткоин'), tD = at(6, 'дневной'), tO = at(6, 'одна'), tKr = at(6, 'криптобиржах'), tNd = at(6, 'новый'), tTr = at(6, 'три');
  const tG = at(7, 'горизонтальную'), tP = at(7, 'проводите'), tV = at(7, 'верхней'), tVc = at(7, 'вчерашней'), tN = at(7, 'нижней'), tVs = at(7, 'вторую');
  const tVse = at(8, 'все'), tM = at(8, 'между'), tDi = at(8, 'диапазон'), tVg = at(8, 'верхняя'), tNg = at(8, 'нижняя');
  const S = sch({ x0: 150, dx: 90, y0: 860, p0: 3, k: 34, w: 56 });
  let h = DAYC.map((c, i) => S.cand(i, ...c, tD + .05 + i * .05)).join('');
  DAYC.forEach((_, i) => { if (i % 3 === 0) snd(tD + .05 + i * .05, 'tick', -14); });
  // хлебные крошки: TradingView → BTC → 1Д
  const bc = [['TradingView', tTV], ['BTCUSDT', tB], ['1 ДЕНЬ', tD]];
  h += `<div class="abs nw" style="left:90px;top:60px;display:flex;gap:14px;align-items:center">` + bc.map(([x, t], i) => `${i ? `<span style="font:800 34px Mont;color:#C9CED6" ${FADE(t, 6)}>›</span>` : ''}<span class="pill ${i === 2 ? 'yl' : 'gr'}" style="font-size:34px" ${U(t, 8, 16)}>${x}</span>`).join('') + `</div>`;
  bc.forEach(([, t]) => snd(t, 'click', -2));
  // одна свеча = один день
  const c6 = S.X(6);
  h += `<div class="abs" style="left:${c6 - 46}px;top:${S.Y(15.6)}px;width:92px;height:${S.Y(10.8) - S.Y(15.6)}px;border:6px solid #FFD60A;border-radius:16px" data-a="${A('pop', tO, 9, 'outBack', .8)}; ${OUT(tNd - .2)}"></div>`;
  h += TXT(c6 - 120, S.Y(15.6) - 80, PL('1 СВЕЧА = 1 ДЕНЬ', 'yl', 36), at(6, 'день'), { tOut: tNd - .2 });
  snd(tO, 'pik', -6);
  // границы дней и время
  h += DAYC.map((_, i) => i ? `<div class="abs" style="left:${S.X(i) - 52}px;top:200px;width:0;height:700px;border-left:3px dashed #C9CED6" ${K({ op: [[0, 0], [tNd + i * .03, 0], [tNd + .2 + i * .03, 1], [tG - .3, 1], [tG, 0]] })}></div>` : '').join('');
  h += TXT(860, 150, `<div style="display:flex;gap:16px;align-items:center;background:#fff;border-radius:20px;padding:14px 24px;box-shadow:0 12px 30px rgba(14,17,22,.15)">
    <svg width="60" height="60" viewBox="0 0 60 60"><circle cx="30" cy="30" r="26" fill="none" stroke="#0E1116" stroke-width="5"/><path d="M30 14v16l10 8" stroke="#0E1116" stroke-width="5" fill="none" stroke-linecap="round"/></svg>
    <div><div style="font:900 42px Mont">НОВЫЙ ДЕНЬ — 03:00 МСК</div><div class="aux" style="font-size:30px">= 00:00 UTC на криптобиржах</div></div></div>`, tTr - .1, { tOut: tG - .3 });
  snd(tKr, 'click', -2); snd(tTr, 'pik', -6);
  // вчера / сегодня
  const xY = S.X(10), xT = S.X(11);
  h += TXT(xY - 130, S.Y(9.6) + 10, `<span style="font:800 32px Mont;color:#3A3F47">ВЧЕРА →</span>`, tVc) + TXT(xT + 40, S.Y(15.8) + 6, `<span style="font:800 32px Mont;color:#98A1AE">← СЕГОДНЯ</span>`, tVc + .15, { tOut: tM });
  h += `<div class="abs" style="left:${xY - 50}px;top:${S.Y(21.6)}px;width:100px;height:${S.Y(9) - S.Y(21.6)}px;border-radius:18px;background:rgba(255,214,10,.22)" ${K({ op: [[0, 0], [tVc - .1, 0], [tVc + .2, 1], [tM, 1], [tM + .3, 0]] })}></div>`;
  // линии
  const xe = 1640;
  h += DOT(xY, S.Y(21.0), INK, tV, 13) + DASHL(xY, S.Y(21.0), xe - xY, INK, at(7, 'точке'), { th: 5, du: 14 });
  h += DOT(xY, S.Y(9.6), INK, tN, 13) + DASHL(xY, S.Y(9.6), xe - xY, INK, tN + .15, { th: 5, du: 14 });
  snd(at(7, 'точке'), 'click', 2); snd(tN + .15, 'click', 2);
  h += curH([[tG - .2, 1300, 700], [tV - .1, xY + 8, S.Y(21.0) + 4], [at(7, 'точке') + .5, xe - 40, S.Y(21.0) + 4], [tN - .1, xY + 8, S.Y(9.6) + 4], [tN + .6, xe - 40, S.Y(9.6) + 4]], [tV, at(7, 'точке') + .45, tN, tN + .55], tVse - .1);
  // зона и подписи
  h += `<div class="abs" style="left:${xY}px;top:${S.Y(21.0)}px;width:${xe - xY}px;height:${S.Y(9.6) - S.Y(21.0)}px;background:rgba(152,161,174,.22);transform-origin:left" data-a="growx ${fr(tM)} 14 inOutSine"></div>`;
  h += TXT(xY + 110, S.Y(15.6) - 24, PL('ВЧЕРАШНИЙ ДИАПАЗОН', 'gr', 32, 'background:#fff'), tDi);
  h += TXT(xY + 130, S.Y(21.0) - 70, `<span style="font:900 38px Mont;color:#0E1116">ВЕРХНЯЯ ГРАНИЦА</span>`, tVg);
  h += TXT(xY + 130, S.Y(9.6) + 16, `<span style="font:900 38px Mont;color:#0E1116">НИЖНЯЯ ГРАНИЦА</span>`, tNg);
  snd(tM, 'pik', -8); snd(tDi, 'click', -2); snd(tVg, 'click', -2); snd(tNg, 'click', -2);
  const cam = camKeys([[T0, 1.0, 960, 540], [tO - .3, 1.0, 960, 540, 'lin'], [tO + .4, 1.06, 900, 520], [tG - .4, 1.05, 940, 520, 'lin'], [tG + .4, 1.22, 1180, 600], [tVse - .2, 1.24, 1190, 610, 'lin'], [tVse + .6, 1.08, 1100, 560], [shotEnd(SID), 1.1, 1110, 560, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'СХЕМА' });
}

/* ---------- ШАГ 1: почему линии — стопы и заявки за ними ---------- */
function buildStops(root) {
  const tNi = at(9, 'ниже'), tMi = at(9, 'минимума'), tVy = at(9, 'выше'), tMa = at(9, 'максимума'), tZa = at(9, 'заявки'), tPr = at(9, 'пробоя');
  const tDo = at(10, 'доходит'), tSr = at(10, 'срабатывает'), tRa = at(10, 'разом'), tUs = at(10, 'ускоряется');
  const yT = 380, yB = 680, x0 = 90, x1 = 1610;
  let h = `<div class="abs" style="left:${x0}px;top:${yT}px;width:${x1 - x0}px;height:${yB - yT}px;background:rgba(152,161,174,.16)"></div>`;
  h += DASHL(x0, yT, x1 - x0, INK, T0 - 5) + DASHL(x0, yB, x1 - x0, INK, T0 - 5);
  h += TXT(x0 + 10, yT + 14, `<span style="font:800 28px Mont;color:#5B6472">вчерашний максимум</span>`, T0 - 5) + TXT(x0 + 10, yB - 50, `<span style="font:800 28px Mont;color:#5B6472">вчерашний минимум</span>`, T0 - 5);
  const P = [[90, 560], [180, 500], [260, 590], [350, 470], [430, 520], [520, 430], [610, 610], [700, 560], [790, 640], [880, 500], [960, 560], [1050, 450], [1130, 520]];
  h += `<svg class="abs" style="left:0;top:0;overflow:visible" width="10" height="10"><path d="${P.map((p, i) => (i ? 'L' : 'M') + p[0] + ',' + p[1]).join(' ')}" fill="none" stroke="${INK}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round" data-a="${A('draw', T0 + .05, 16, 'inOutSine')}"/></svg>`;
  const tag = (x, y, txt, bg, fg, t, i, fl) => `<div class="abs nw" style="left:${x}px;top:${y}px" ${POP(t, 8, .5)}><div style="font:800 32px Mont;padding:7px 16px 6px;border-radius:10px;background:${bg};color:${fg};position:relative" ${fl ? K({ s: [[0, 1], [fl - .02, 1], [fl + .12, 1.25], [fl + .35, 1]] }) : ''}>${txt}${fl ? `<div class="abs" style="inset:0;border-radius:10px;background:#FFD60A" ${K({ op: [[0, 0], [fl, 0], [fl + .1, .85], [fl + .6, 0]] })}></div>` : ''}</div></div>`;
  for (let i = 0; i < 6; i++) { const t = tNi + .1 + i * .1; h += tag(220 + i * 220, yB + 30 + (i % 2) * 16, 'стоп', '#FDEEEE', RED, t, i); if (i % 2 === 0) snd(t, 'tick', -10); }
  h += TXT(x0 + 10, yB + 120, PL('СТОПЫ ПОКУПАТЕЛЕЙ', 'rd', 36), tMi);
  for (let i = 0; i < 6; i++) { const t = tVy + .1 + i * .1, fl = tSr + i * .05; h += tag(560 + i * 170, yT - 70 - (i % 2) * 16, 'стоп', '#FDEEEE', RED, t, i, fl); if (i % 2 === 0) snd(t, 'tick', -10); }
  h += TXT(x0 + 10, yT - 82, PL('СТОПЫ ПРОДАВЦОВ', 'rd', 36), tMa);
  for (let i = 0; i < 5; i++) { const t = tZa + .1 + i * .1, fl = tSr + .1 + i * .05; h += tag(640 + i * 190, yT - 150 - (i % 2) * 14, 'заявка', '#EEEBFE', NEU, t, i, fl); if (i % 2 === 0) snd(t, 'tick', -10); }
  h += TXT(x0 + 10, yT - 166, `<span class="pill" style="font-size:36px;background:#EEEBFE;color:${NEU}">ЗАЯВКИ НА ПРОБОЙ</span>`, tPr);
  snd(tMi, 'click', -2); snd(tMa, 'click', -2); snd(tPr, 'click', -2);
  // цена доходит — срабатывает — рывок
  h += `<svg class="abs" style="left:0;top:0;overflow:visible" width="10" height="10"><path d="M1130,520 L1210,470 L1270,500 L1340,${yT + 6}" fill="none" stroke="${INK}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round" data-a="${A('draw', tDo - .1, (tSr - tDo + .1) * 30, 'inOutSine')}"/>
    <path d="M1340,${yT + 6} L1400,250 L1450,170 L1530,70" fill="none" stroke="${GRN}" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" data-a="${A('draw', tRa, 10, 'inCubic')}"/></svg>`;
  h += RING(1340, yT, 40, 40, tSr - .05);
  h += TXT(1180, 90, PL('РЫВОК ↑', 'gn', 46), tUs - .25);
  snd(tSr, 'pik', -4, .3); snd(tRa, 'whoosh', -6, .4); snd(tUs - .25, 'click', 0);
  const cam = camKeys([[T0, 1.0, 960, 540], [tNi - .2, 1.0, 960, 560, 'lin'], [tNi + .5, 1.06, 900, 640], [tVy - .3, 1.06, 900, 630, 'lin'], [tVy + .5, 1.06, 1000, 430], [tDo - .3, 1.06, 1010, 420, 'lin'], [tDo + .5, 1.12, 1180, 420], [shotEnd(SID), 1.14, 1200, 400, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'СХЕМА' });
}

/* ---------- ШАГ 1: три варианта ---------- */
function buildThree(root) {
  const ts = [[at(11, 'цена'), at(11, 'выше'), at(11, 'покупки')], [at(11, 'ушла', 2), at(11, 'ниже'), at(11, 'продажи')], [at(11, 'осталась'), at(11, 'внутри'), at(11, 'нет')]];
  const V = [['ВЫШЕ ВЕРХНЕЙ', 'ТОЛЬКО ПОКУПКИ', 'gn', GRN, [[30, 300], [110, 250], [190, 330], [270, 230], [340, 170], [420, 70]]],
    ['НИЖЕ НИЖНЕЙ', 'ТОЛЬКО ПРОДАЖИ', 'rd', RED, [[30, 300], [110, 340], [190, 250], [270, 360], [340, 430], [420, 520]]],
    ['ОСТАЛАСЬ ВНУТРИ', 'СДЕЛКИ НЕТ', 'gr', '#98A1AE', [[30, 300], [110, 250], [190, 340], [270, 260], [340, 330], [420, 280]]]];
  const nx = i => i < 2 ? ts[i + 1][0] : 1e9;
  let h = V.map(([hd, res, cls, col, P], i) => { const [t0, t1, t2] = ts[i]; snd(t0, 'pik', -8, -.5 + i * .5); snd(t2, 'click', 2, -.5 + i * .5);
    const inner = `<div class="abs" style="left:20px;right:20px;top:200px;height:200px;background:rgba(152,161,174,.16)"></div>${DASHL(20, 200, 460, INK, T0 - 5, { th: 4 })}${DASHL(20, 400, 460, INK, T0 - 5, { th: 4 })}
      <svg class="abs" style="left:20px;top:0;overflow:visible" width="10" height="10"><path d="${P.map((p, j) => (j ? 'L' : 'M') + p[0] + ',' + p[1]).join(' ')}" fill="none" stroke="${col}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round" data-a="${A('draw', t0 + .05, Math.max(8, (t1 - t0) * 30), 'inOutSine')}"/></svg>`;
    return `<div class="box3" style="position:absolute;left:${150 + i * 560}px;top:200px;width:500px;height:720px;overflow:hidden" ${U(t0 - .05, 10, 40)}>
      <div class="abs" style="inset:0;background:#fff;z-index:9;pointer-events:none" ${K({ op: [[0, 0], [nx(i), 0], [nx(i) + .3, .45]] })}></div>
      <div class="abs nw" style="left:0;right:0;top:30px;text-align:center;font:900 40px Mont" ${U(t1, 8, 14)}>${hd}</div>
      <div class="abs" style="left:0;top:40px;width:500px;height:560px">${inner}</div>
      <div class="abs nw" style="left:0;right:0;bottom:36px;text-align:center" ${POP(t2, 10, .6)}>${PL(res, cls, 40)}</div></div>`; }).join('');
  h += `<div class="abs nw" style="left:150px;top:100px" ${U(T0 + .05, 8, 14)}><span class="kick" style="font-size:30px">ПРАВИЛО НА ДЕНЬ</span></div>`;
  root.innerHTML = NOCARD(h, { cam: camKeys([[T0, 1.05, 560, 560], [ts[1][0] - .3, 1.05, 580, 560, 'lin'], [ts[1][0] + .4, 1.05, 960, 560], [ts[2][0] - .3, 1.05, 980, 560, 'lin'], [ts[2][0] + .4, 1.05, 1360, 560], [ts[2][2] + .3, 1.0, 960, 540], [shotEnd(SID), 1.0, 960, 540]]) });
}

/* ---------- ШАГ 2: переключаем на 15 минут — дневная свеча рассыпается на 15-минутные ---------- */
function m15Path(n, p0, p1, lo, hi, seed) {
  const out = []; let p = p0;
  for (let i = 0; i < n; i++) {
    const tgt = p0 + (p1 - p0) * (i + 1) / n, r = Math.sin(i * 1.3 + seed) * 1.1 + Math.sin(i * .41 + seed * 2) * .9;
    let cl = Math.max(lo + .4, Math.min(hi - .4, tgt + r)); if (i === n - 1) cl = p1;
    const h = Math.min(hi, Math.max(p, cl) + .3 + Math.abs(Math.sin(i * 2.7 + seed)) * .5), l = Math.max(lo, Math.min(p, cl) - .3 - Math.abs(Math.cos(i * 1.9 + seed)) * .5);
    out.push([p, h, l, cl]); p = cl;
  }
  return out;
}
function buildM15(root) {
  const tP = at(16, 'переключаете'), t15 = at(16, 'пятнадцать'), tL = at(16, 'линии'), tO = at(16, 'остались'), tSv = at(16, 'свечи'), tZh = at(17, 'ждете'), tVy = at(17, 'выйдет'), tG = at(17, 'границ');
  const S = sch({ x0: 300, dx: 30, y0: 860, p0: 3, k: 34, w: 18 }), B = sch({ x0: 300, dx: 30, y0: 860, p0: 3, k: 34, w: 70 });
  const yHi = S.Y(21.0), yLo = S.Y(9.6), xs = 160, xe = 1640;
  let h = `<div class="abs" style="left:${xs}px;top:${yHi}px;width:${xe - xs}px;height:${yLo - yHi}px;background:rgba(152,161,174,.16)"></div>`;
  h += `<div class="abs" style="left:${xs}px;top:${yHi - 3}px;width:${xe - xs}px;border-top:5px dashed ${INK}" ${K({ s: [[0, 1], [tL - .05, 1], [tL + .15, 1.0], [tL + .5, 1]] })}></div><div class="abs" style="left:${xs}px;top:${yLo - 3}px;width:${xe - xs}px;border-top:5px dashed ${INK}"></div>`;
  h += `<div class="abs" style="left:${xs}px;top:${yHi - 8}px;width:${xe - xs}px;height:16px;background:rgba(255,214,10,.55);border-radius:8px" ${K({ op: [[0, 0], [tL - .05, 0], [tL + .15, 1], [tO + .6, 1], [tO + .9, 0]] })}></div>`;
  h += `<div class="abs" style="left:${xs}px;top:${yLo - 8}px;width:${xe - xs}px;height:16px;background:rgba(255,214,10,.55);border-radius:8px" ${K({ op: [[0, 0], [tL + .05, 0], [tL + .25, 1], [tO + .6, 1], [tO + .9, 0]] })}></div>`;
  // большая дневная свеча (вчера) — тает, на её месте 15-минутные
  h += `<div class="abs" style="left:0;top:0" ${K({ op: [[0, 1], [t15 - .1, 1], [t15 + .3, 0]] })}>${B.cand(6, 14.0, 21.0, 9.6, 17.2, T0 - 5)}</div>`;
  const Y = m15Path(24, 14.0, 17.2, 9.6, 21.0, 1.3);
  const fix = (i, op, hi, lo, cl) => { Y[i] = [op, hi, lo, cl]; const n = Y[i + 1]; n[0] = cl; n[1] = Math.max(n[1], cl + .2); n[2] = Math.min(n[2], cl - .2); };
  fix(6, Y[5][3], 21.0, Math.min(Y[5][3], 19.8) - .3, 19.8); fix(15, Y[14][3], Math.max(Y[14][3], 10.7) + .3, 9.6, 10.7);   // максимум и минимум дня — ровно по линиям
  h += Y.map((c, i) => S.cand(i - 6, ...c, t15 + .05 + i * .035)).join('');
  for (let i = 0; i < 24; i += 4) snd(t15 + .05 + i * .035, 'tick', -12);
  const T = m15Path(16, 17.2, 20.4, 15.5, 20.9, 4.2);
  T.forEach((c, i) => { const t = tZh + i * .18; h += S.cand(18 + i, ...c, t, { grow: 6 }); if (i % 3 === 0) snd(t, 'tick', -14); });
  h += `<div class="abs" style="left:${S.X(18) - 22}px;top:180px;height:700px;border-left:3px dashed #C9CED6" ${FADE(tZh - .2, 6)}></div>`;
  h += TXT(S.X(18), 190, `<span style="font:800 28px Mont;color:#5B6472">сегодня →</span>`, tZh - .1);
  // переключатель 1Д → 15М
  h += `<div class="abs nw" style="left:90px;top:60px;display:flex;background:#EEF1F5;border-radius:18px;padding:6px;font:800 34px Mont" ${U(T0 + .05, 8, 14)}>
    <div style="position:relative;padding:10px 26px;border-radius:14px"><div class="abs" style="inset:0;border-radius:14px;background:#0E1116" ${K({ op: [[0, 1], [tP + .3, 1], [tP + .5, 0]] })}></div><span style="position:relative;color:#5B6472">1Д<span class="abs" style="left:0;color:#fff" ${K({ op: [[0, 1], [tP + .3, 1], [tP + .5, 0]] })}>1Д</span></span></div>
    <div style="position:relative;padding:10px 26px;border-radius:14px"><div class="abs" style="inset:0;border-radius:14px;background:#FFD60A" ${K({ op: [[0, 0], [tP + .3, 0], [tP + .5, 1]] })}></div><span style="position:relative">15М</span></div></div>`;
  snd(tP + .3, 'click', 2);
  h += TXT(760, yHi - 72, PL('ЛИНИИ С ДНЕВНОГО — НА МЕСТЕ', 'yl', 34), tO, { tOut: tZh - .2 });
  h += TXT(480, 60, PL('1 СВЕЧА = 15 МИНУТ', 'gr', 34), tSv);
  h += TXT(S.X(33) + 20, yHi - 120, `<span style="font:900 60px Mont;color:${GRN}">↑ ?</span>`, tVy) + TXT(S.X(33) + 20, yLo + 30, `<span style="font:900 60px Mont;color:${RED}">↓ ?</span>`, tVy + .2);
  h += TXT(S.X(25), 120, PL('ЖДЁМ ВЫХОДА ЗА ГРАНИЦУ', 'tl', 36), tG - .2);
  snd(tO, 'click', -2); snd(tSv, 'click', -2); snd(tVy, 'pik', -8); snd(tG - .2, 'click', 0);
  const cam = camKeys([[T0, 1.0, 960, 540], [t15 - .2, 1.0, 960, 540, 'lin'], [t15 + .6, 1.08, 760, 560], [tZh - .3, 1.08, 760, 560, 'lin'], [tZh + 1.2, 1.08, 1150, 540], [shotEnd(SID), 1.1, 1180, 540, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'СХЕМА' });
}

/* ---------- ШАГ 2: ложный прокол ---------- */
function buildFake(root) {
  const tV = at(18, 'высунуться'), tZa = at(18, 'за'), tVe = at(18, 'вернуться'), tL = at(18, 'ложный'), tN = at(18, 'новички'), tCh = at(18, 'чаще');
  const S = sch({ x0: 360, dx: 96, y0: 900, p0: 8, k: 46, w: 58 });
  const pts = [[15, 16.6, 14.4, 16.2], [16.2, 17.2, 15.6, 15.9], [15.9, 18.0, 15.5, 17.6], [17.6, 18.4, 16.8, 17.1], [17.1, 19.2, 16.9, 18.8], [18.8, 19.6, 18.1, 18.5]];
  let h = pts.map((c, i) => S.cand(i, ...c, T0 - 5)).join('');
  const L = 20, xl0 = 200, xl1 = 1600;
  h += `<div class="abs" style="left:${xl0}px;top:${S.Y(L) - 3}px;width:${xl1 - xl0}px;border-top:5px dashed ${INK}"></div>`;
  h += TXT(xl0, S.Y(L) - 58, `<span style="font:800 30px Mont;color:#5B6472">верхняя граница</span>`, T0 - 5);
  // свеча 6: сначала тянется выше линии, потом закрывается обратно
  h += `<div class="abs" style="left:0;top:0" ${K({ op: [[0, 0], [tV - .05, 0], [tV + .05, 1], [tVe, 1], [tVe + .25, 0]] })}>${S.cand(6, 18.5, 21.6, 18.2, 21.4, tV, { grow: 14, ea: 'outCubic' })}</div>`;
  h += `<div class="abs" style="left:0;top:0" ${K({ op: [[0, 0], [tVe, 0], [tVe + .25, 1]] })}>${S.cand(6, 18.5, 21.6, 18.2, 19.1, T0 - 5)}</div>`;
  const x6 = S.X(6);
  h += RING(x6, (S.Y(21.6) + S.Y(L)) / 2, 50, 60, tZa, '#FFD60A', { tOut: tL - .1 });
  h += TXT(x6 + 70, S.Y(21.6) - 40, PL('высунулась за линию', 'yl', 34), tZa + .2, { tOut: tL - .1 });
  h += arw([[x6 + 70, S.Y(21.4)], [x6 + 70, S.Y(19.4)]], INK, tVe + .05, 10, { w: 7, hr: 20 });
  h += TXT(x6 + 100, S.Y(20.6) - 4, `<span style="font:800 32px Mont;color:#3A3F47">вернулась обратно</span>`, tVe + .3, { tOut: tL - .1 });
  h += TXT(x6 + 100, S.Y(21.6) - 110, `<div style="display:flex;gap:18px;align-items:center">${XX2('#98A1AE', 60)}${PL('ЛОЖНЫЙ ПРОКОЛ', 'gr', 44)}</div>`, tL);
  // новички входят на верхушке — и цена уходит вниз
  h += DOT(x6, S.Y(21.4), NEU, tN, 14);
  h += TXT(x6 - 420, S.Y(21.4) - 30, `<span class="pill" style="font-size:32px;background:#EEEBFE;color:${NEU}">ВХОД НОВИЧКОВ →</span>`, tN + .1);
  h += S.cand(7, 19.1, 19.4, 16.6, 17.0, tCh - .1, { grow: 9 }) + S.cand(8, 17.0, 17.6, 15.2, 15.6, tCh + .2, { grow: 9 });
  snd(tV, 'pik', -8); snd(tZa, 'click', 0); snd(tVe, 'tick', -6); snd(tL, 'thud', -12, 0, 1.2); snd(tN, 'click', -2); snd(tCh, 'tick', -8); snd(tCh + .3, 'tick', -8);
  const cam = camKeys([[T0, 1.08, 820, 560], [tV - .2, 1.08, 820, 560, 'lin'], [tV + .5, 1.18, 960, 500], [tL - .3, 1.18, 970, 500, 'lin'], [tL + .4, 1.08, 940, 520], [shotEnd(SID), 1.1, 940, 540, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'СХЕМА', kick: '15 МИН' });
}

/* ---------- ШАГ 2: не касание — закрытие ---------- */
function buildClose(root) {
  const tK = at(19, 'касание'), tNe = at(19, 'не'), tP = at(19, 'пробой'), tSv = at(19, 'свеча'), tZ = at(19, 'закрылась'), tL = at(19, 'линией');
  const box = (x, inner, t, hd, col) => `<div class="box3" style="position:absolute;left:${x}px;top:300px;width:760px;height:650px;overflow:hidden" ${t > T0 + .02 ? U(t, 10, 40) : ''}>
    <div class="abs nw" style="left:40px;top:30px;font:900 44px Mont;color:${col}">${hd}</div><div class="abs" style="inset:0">${inner}</div></div>`;
  const A1 = sch({ x0: 250, dx: 120, y0: 620, p0: 0, k: 40, w: 84 });
  const line = S => `<div class="abs" style="left:40px;top:${S.Y(8) - 3}px;width:680px;border-top:5px dashed ${INK}"></div>`;
  let l = line(A1) + A1.cand(0, 3.5, 6.5, 3, 6, T0 - 5) + A1.cand(1, 6, 10.6, 5.6, 7.2, tK + .1, { grow: 10 });
  l += `<div class="abs" style="left:${A1.X(1) - 60}px;top:${A1.Y(7.2) - 12}px;width:120px;height:24px;border-radius:12px;background:rgba(255,214,10,.0);border:5px solid #FFD60A" ${POP(tNe - .1, 8, .6)}></div>`;
  l += TXT(A1.X(1) + 80, A1.Y(7.2) - 22, `<span style="font:800 30px Mont;color:#3A3F47">закрылась внутри</span>`, tNe);
  l += `<div class="abs nw" style="left:40px;bottom:36px;display:flex;gap:16px;align-items:center" ${U(tNe + .3, 9, 16)}>${XX2('#98A1AE', 56)}${PL('НЕ ПРОБОЙ', 'gr', 38)}</div>`;
  const A2 = sch({ x0: 250, dx: 120, y0: 620, p0: 0, k: 40, w: 84 });
  let r = line(A2) + A2.cand(0, 3.5, 6.5, 3, 6, T0 - 5) + A2.cand(1, 6, 11, 5.6, 10.4, tSv, { grow: Math.round((tZ - tSv) * 30), ea: 'lin' });
  r += DOT(A2.X(1), A2.Y(10.4), TEALD, tZ, 16);
  r += TXT(A2.X(1) + 80, A2.Y(10.4) - 24, `<span style="font:800 30px Mont;color:${TEALD}">закрытие</span>`, tZ + .1);
  r += `<div class="abs nw" style="left:40px;bottom:36px;display:flex;gap:16px;align-items:center" ${U(tL, 9, 16)}>${CHK2(GRN, 56)}${PL('ПРОБОЙ', 'gn', 38)}</div>`;
  const hd = `<div class="abs nw" style="left:0;right:0;top:110px;text-align:center;font:900 92px Mont;letter-spacing:-.01em">
    <span style="display:inline-block" ${U(tK, 9, 30)}>НЕ КАСАНИЕ</span> <span style="display:inline-block;color:#C9CED6" ${U(tP, 9, 30)}>—</span> <span style="display:inline-block;color:${TEALD}" ${U(tZ, 9, 30)}>ЗАКРЫТИЕ</span></div>`;
  snd(tK, 'click', 0); snd(tNe + .3, 'thud', -14, -.4, 1.2); snd(tP, 'click', 0); snd(tZ, 'pik', -4); snd(tL, 'pik', -6, .4, 1.15);
  root.innerHTML = NOCARD(`${hd}${box(150, l, tK, 'КАСАНИЕ', '#5B6472')}${box(1010, r, tP, 'ЗАКРЫТИЕ ЗА ЛИНИЕЙ', TEALD)}`, { cam: camKeys([[T0, 1.0, 960, 540], [tP - .3, 1.0, 960, 540, 'lin'], [tP + .5, 1.02, 1060, 550], [shotEnd(SID), 1.03, 1070, 550, 'lin']]) });
}

/* ---------- ШАГ 2: пример — первая закрылась внутри, вторая выше ---------- */
function buildEx(root) {
  const tVl = at(20, 'вылезает'), tZ = at(20, 'закрывается'), tVn = at(20, 'внутри'), tPn = at(20, 'пробоя'), tZh = at(20, 'ждем');
  const tSl = at(21, 'следующая'), tZ2 = at(21, 'закрывается'), tVy = at(21, 'выше'), tPo = at(21, 'подтвержден');
  const S = sch({ x0: 300, dx: 100, y0: 900, p0: 10, k: 48, w: 60 });
  const pts = [[13, 14.2, 12.4, 13.8], [13.8, 15.4, 13.4, 15.0], [15.0, 15.6, 14.0, 14.4], [14.4, 16.6, 14.2, 16.2], [16.2, 17.4, 15.8, 17.0], [17.0, 17.8, 16.2, 16.6], [16.6, 18.6, 16.4, 18.2]];
  let h = pts.map((c, i) => S.cand(i, ...c, T0 - 5)).join('');
  const L = 19.5;
  h += `<div class="abs" style="left:150px;top:${S.Y(L) - 3}px;width:1450px;border-top:5px dashed ${INK}"></div>`;
  h += TXT(150, S.Y(L) - 58, `<span style="font:800 30px Mont;color:#5B6472">верхняя граница</span>`, T0 - 5);
  // свеча А: тянется выше, закрывается внутри
  const dA = Math.max(10, (tZ - tVl) * 30);
  h += `<div class="abs" style="left:0;top:0" ${K({ op: [[0, 0], [tVl - .05, 0], [tVl + .05, 1], [tZ, 1], [tZ + .25, 0]] })}>${S.cand(7, 18.2, 20.8, 18.0, 20.6, tVl, { grow: Math.round(dA * .7) })}</div>`;
  h += `<div class="abs" style="left:0;top:0" ${K({ op: [[0, 0], [tZ, 0], [tZ + .25, 1]] })}>${S.cand(7, 18.2, 20.8, 18.0, 18.9, T0 - 5)}</div>`;
  h += clock(S.X(7) - 40, 150, tVl, tZ, '15 МИН', tZh + .3);
  h += DOT(S.X(7), S.Y(18.9), '#98A1AE', tVn - .1, 14);
  h += TXT(S.X(7) - 330, S.Y(18.9) + 160, PL('закрылась внутри ↗', 'gr', 32), tVn);
  h += TXT(S.X(7) - 330, S.Y(18.9) + 230, PL('ПРОБОЯ НЕТ — ЖДЁМ', 'gr', 36), tPn);
  // свеча Б: закрылась выше линии
  const dB = Math.round(Math.max(10, (tZ2 - tSl) * 30));
  h += S.cand(8, 18.9, 21.6, 18.6, 21.2, tSl, { grow: dB, ea: 'lin' });
  h += clock(S.X(8) - 40, 150, tSl, tZ2, '15 МИН');
  h += DOT(S.X(8), S.Y(21.2), GRN, tVy - .1, 15);
  h += TXT(S.X(8) + 60, S.Y(21.2) - 26, PL('закрылась выше линии', 'gn', 32), tVy);
  h += TXT(S.X(8) - 420, S.Y(23.0) - 10, `<div style="display:flex;gap:16px;align-items:center">${CHK2(GRN, 66)}<span style="font:900 52px Mont;color:#15924A">ПРОБОЙ ВВЕРХ ПОДТВЕРЖДЁН</span></div>`, tPo - .1);
  snd(tVn, 'click', 0); snd(tPn, 'bloop', -12); snd(tVy, 'click', 2); snd(tPo - .1, 'pik', -4, 0, 1.15);
  const cam = camKeys([[T0, 1.06, 900, 520], [tVl - .2, 1.06, 900, 520, 'lin'], [tVl + .5, 1.14, 1040, 470], [tSl - .3, 1.14, 1050, 470, 'lin'], [tSl + .5, 1.12, 1100, 460], [tPo - .4, 1.12, 1110, 460, 'lin'], [tPo + .3, 1.06, 1000, 470], [shotEnd(SID), 1.07, 1000, 470, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'СХЕМА', kick: 'ПРИМЕР · 15 МИН' });
}

/* ---------- ШАГ 3: ретест ---------- */
function buildRetest(root) {
  const tPb = at(25, 'пробоя'), tUl = at(25, 'улетает'), tVz = at(25, 'возвращается'), tLi = at(25, 'линии'), tPr = at(25, 'проверяет'), tId = at(25, 'идет'), tVoz = at(25, 'возврат'), tRt = at(25, 'ретест');
  const t5 = at(26, 'пять'), tOb = at(26, 'обратно');
  const S = sch({ x0: 230, dx: 92, y0: 900, p0: 8, k: 34, w: 56 });
  const L = 20;
  const pre = [[13, 14.4, 12.4, 14.0], [14.0, 15.2, 13.6, 14.6], [14.6, 16.8, 14.2, 16.4], [16.4, 17.6, 15.6, 16.0], [16.0, 18.6, 15.8, 18.2], [18.2, 19.4, 17.4, 18.9]];
  let h = pre.map((c, i) => S.cand(i, ...c, T0 - 5)).join('');
  h += `<div class="abs" style="left:150px;top:${S.Y(L) - 3}px;width:1450px;border-top:5px dashed ${INK}"></div>`;
  h += TXT(150, S.Y(L) - 58, `<span style="font:800 30px Mont;color:#5B6472">пробитая линия</span>`, T0 - 5);
  h += S.cand(6, 18.9, 23.4, 18.7, 23.0, tPb, { grow: 10 });
  h += S.cand(7, 23.0, 25.0, 22.6, 24.6, tPb + .4, { grow: 8 });
  // «сразу улетает» — редко
  h += arw([[S.X(7) + 40, S.Y(25)], [S.X(9), S.Y(30)]], '#C9CED6', tUl - .1, 9, { w: 7, dash: 1, tOut: tVz });
  h += TXT(S.X(9) + 20, S.Y(30.4), PL('сразу улетает — редко', 'gr', 30), tUl, { tOut: tVz });
  const back = [[24.6, 24.9, 22.8, 23.1], [23.1, 23.4, 21.2, 21.5], [21.5, 21.8, 19.8, 20.6]];
  back.forEach((c, i) => { const t = tVz + i * ((tLi - tVz) / 3); h += S.cand(8 + i, ...c, t, { grow: 8 }); snd(t, 'tick', -10); });
  const xt = S.X(10), yt = S.Y(19.8);
  h += `<div class="abs" style="left:${xt - 70}px;top:${yt - 70}px;width:140px;height:140px" ${POP(tPr, 10, .6)}><svg width="140" height="140" viewBox="0 0 140 140"><circle cx="60" cy="60" r="46" fill="rgba(255,214,10,.18)" stroke="#FFD60A" stroke-width="9"/><path d="M94 94 L130 130" stroke="#FFD60A" stroke-width="14" stroke-linecap="round"/></svg></div>`;
  const up = [[20.6, 23.8, 20.4, 23.4], [23.4, 26.2, 23.0, 25.8], [25.8, 28.4, 25.4, 28.0]];
  up.forEach((c, i) => { const t = tId + i * .3; h += S.cand(11 + i, ...c, t, { grow: 8 }); snd(t, 'tick', -10); });
  h += `<div class="abs" style="left:${S.X(8) - 50}px;top:${S.Y(25.2)}px;width:${S.X(10) - S.X(8) + 100}px;height:${S.Y(19.5) - S.Y(25.2)}px;border-radius:22px;background:rgba(0,194,168,.16);border:4px solid ${TEAL}" ${POP(tVoz, 9, .9)}></div>`;
  h += TXT(S.X(9) - 110, S.Y(19.5) + 40, `<span class="pill tl" style="font-size:56px;padding:12px 32px">РЕТЕСТ</span>`, tRt - .1);
  snd(tPb, 'pik', -6); snd(tUl, 'click', -4); snd(tPr, 'bloop', -10); snd(tVoz, 'click', 0); snd(tRt - .1, 'pik', -4, 0, 1.1);
  // 5 минут: врезка — касание крупнее
  const M = sch({ x0: 70, dx: 44, y0: 330, p0: 18.5, k: 70, w: 26 });
  const m5 = [[22.0, 22.3, 21.4, 21.6], [21.6, 21.9, 20.8, 21.0], [21.0, 21.3, 20.3, 20.5], [20.5, 20.8, 19.85, 20.1], [20.1, 20.9, 19.9, 20.7], [20.7, 21.6, 20.5, 21.4]];
  const ins = `<div class="abs" style="left:0;right:0;top:${M.Y(L) - 2}px;border-top:4px dashed ${INK}"></div>` + m5.map((c, i) => M.cand(i, ...c, t5 + .2 + i * .14, { grow: 5 })).join('');
  h += `<div class="box3" style="position:absolute;left:1210px;top:540px;width:380px;height:400px;overflow:hidden;box-shadow:0 2px 6px rgba(14,17,22,.08),0 24px 60px rgba(14,17,22,.2)" data-a="${A('pop', t5 - .1, 9, 'outCubic', .9)}">
    <div class="abs" style="left:20px;top:16px">${PL('5 МИН', 'yl', 30)}</div><div class="abs" style="left:0;top:20px;width:380px;height:380px">${ins}</div></div>`;
  h += arw([[1200, 700], [S.X(10) + 60, S.Y(19.6)]], '#C9CED6', tOb - .2, 10, { w: 6, dash: 1, hr: 18 });
  snd(t5 - .1, 'pik', -6);
  const cam = camKeys([[T0, 1.06, 820, 560], [tVz - .2, 1.06, 840, 560, 'lin'], [tVz + .6, 1.1, 1060, 520], [tRt - .3, 1.1, 1060, 520, 'lin'], [tRt + .4, 1.04, 1000, 520], [t5 - .3, 1.04, 1000, 520, 'lin'], [t5 + .5, 1.08, 1160, 600], [shotEnd(SID), 1.1, 1170, 610, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'СХЕМА', kick: 'ПОСЛЕ ПРОБОЯ' });
}

/* ---------- ШАГ 3: четыре разворотные свечи ---------- */
const ICON4 = [
  ['МОЛОТ', 'ПОКУПКА', 'gn', [[150, 120, 120, 175, 330, GRN]]],
  ['ПАДАЮЩАЯ ЗВЕЗДА', 'ПРОДАЖА', 'rd', [[150, 60, 255, 300, 320, RED]]],
  ['БЫЧЬЕ ПОГЛОЩЕНИЕ', 'ПОКУПКА', 'gn', [[110, 150, 165, 245, 260, RED], [190, 95, 110, 285, 300, GRN]]],
  ['МЕДВЕЖЬЕ ПОГЛОЩЕНИЕ', 'ПРОДАЖА', 'rd', [[110, 140, 155, 235, 250, GRN], [190, 95, 110, 285, 300, RED]]]];
function buildFour(root) {
  const ts = [at(28, 'молот'), at(28, 'падающая'), at(28, 'бычье'), at(28, 'медвежье')], tR = at(28, 'разберу'), tV = at(28, 'вход'), tS = at(28, 'стоп');
  const nx = i => i < 3 ? ts[i + 1] : tR;
  let h = ICON4.map(([nm, dir, cls, cs], i) => { const t = ts[i]; snd(t, 'pik', -6, -.6 + i * .4);
    return `<div class="box3" style="position:absolute;left:${130 + i * 425}px;top:220px;width:385px;height:640px" ${POP(t - .05, 9, .85)}>
      <div class="abs" style="inset:-6px;border-radius:32px;border:7px solid #FFD60A" ${K({ op: [[0, 0], [t, 0], [t + .15, 1], [nx(i), 1], [nx(i) + .2, 0]] })}></div>
      <svg class="abs" style="left:42px;top:40px" width="300" height="360" viewBox="0 0 300 360">${cs.map(c => CI(c, cs.length > 1 ? 56 : 66)).join('')}</svg>
      <div class="abs" style="left:24px;right:24px;top:400px;text-align:center;font:900 ${nm.length > 12 ? 36 : 46}px/1.1 Mont">${nm.replace(' ', '<br>')}</div>
      <div class="abs nw" style="left:0;right:0;top:520px;text-align:center">${PL(dir, cls, 32)}</div>
      <div class="abs nw" style="left:0;right:0;top:580px;text-align:center;display:flex;gap:10px;justify-content:center">
        <span class="mk" style="position:static;background:${NEU};font-size:24px" ${POP(tV + i * .06, 7, .6)}>ВХОД</span><span class="mk" style="position:static;background:${RED};font-size:24px" ${POP(tS + i * .06, 7, .6)}>СТОП</span></div></div>`; }).join('');
  h += `<div class="abs nw" style="left:130px;top:100px;font:900 64px Mont" ${U(T0 + .05, 9, 20)}>4 РАЗВОРОТНЫЕ СВЕЧИ <span class="pill yl" style="font-size:34px;vertical-align:middle">на самой линии</span></div>`;
  snd(tV, 'click', -2); snd(tS, 'click', -2);
  root.innerHTML = NOCARD(h, { cam: camKeys([[T0, 1.0, 960, 540], [ts[0] - .2, 1.0, 960, 540, 'lin'], [ts[0] + .3, 1.06, 560, 560], [ts[1] + .3, 1.06, 820, 560], [ts[2] + .3, 1.06, 1100, 560], [ts[3] + .3, 1.06, 1360, 560], [tR, 1.06, 1340, 560, 'lin'], [tR + .6, 1.0, 960, 540], [shotEnd(SID), 1.0, 960, 540]]) });
}

/* ---------- молот: схема ---------- */
function buildHammer(root) {
  const tM = at(29, 'молот'), tT = at(29, 'тело'), tX = at(29, 'хвостик'), tPd = at(29, 'падения'), tKr = at(29, 'красных');
  const tPv = at(30, 'продавили'), tVk = at(30, 'выкупили'), tPk = at(30, 'покупатели');
  const tV = at(31, 'вход'), tPr = at(31, 'пробьет'), tS = at(31, 'стоп'), tKo = at(31, 'кончик');
  const S = sch({ x0: 330, dx: 112, y0: 960, p0: 2, k: 34, w: 68 });
  const dn = [[24, 24.6, 21.6, 22.0], [22.0, 22.4, 18.6, 19.0], [19.0, 19.5, 16.0, 16.4], [16.4, 16.8, 13.4, 13.8], [13.8, 14.2, 11.8, 12.2]];
  let h = dn.map((c, i) => S.cand(i, ...c, T0 + .05 + i * .08)).join('');
  const L = 11, hm = [12.0, 13.4, 6.8, 13.1], xh = S.X(5);
  h += `<div class="abs" style="left:130px;top:${S.Y(L) - 2}px;width:1460px;border-top:5px dashed ${TEALD}"></div>`;
  h += TXT(140, S.Y(L) + 10, `<span style="font:800 28px Mont;color:${TEALD}">линия (ретест)</span>`, T0 - 5);
  h += S.cand(5, ...hm, tM + .1, { grow: 10 });
  // подписи
  const hw = 34 + 10;
  h += `<div class="abs" style="left:${xh - hw}px;top:${S.Y(13.4) - 10}px;width:${2 * hw}px;height:${S.Y(12.0) - S.Y(13.4) + 20}px;border:6px solid #FFD60A;border-radius:14px" data-a="${A('pop', tT, 9, 'outBack', .8)}; ${OUT(tV - .3)}"></div>`;
  h += TXT(xh + 70, S.Y(13.4) - 26, `<span class="lbl" style="position:static;color:#3A3F47">← маленькое тело сверху</span>`, tT + .1, { tOut: tV - .3 });
  h += `<div class="abs" style="left:${xh - 16}px;top:${S.Y(12.0)}px;width:32px;height:${S.Y(6.8) - S.Y(12.0) + 10}px;border-radius:16px;border:6px solid #FFD60A" data-a="${A('pop', tX, 9, 'outBack', .8)}; ${OUT(tPv - .2)}"></div>`;
  h += TXT(xh + 70, S.Y(8.6), `<span class="lbl" style="position:static;color:#3A3F47">← длинный хвостик снизу</span>`, tX + .1, { tOut: tV - .3 });
  h += arw([[S.X(0) - 10, S.Y(25.8)], [S.X(4) + 30, S.Y(15.2)]], RED, tPd - .1, 12, { w: 7, dash: 1, tOut: tPv - .2 });
  h += TXT(S.X(1) + 50, S.Y(26.4) - 40, PL('после падения', 'rd', 34), tPd, { tOut: tPv - .2 });
  // продавили — выкупили
  h += arw([[xh - 70, S.Y(12.4)], [xh - 70, S.Y(7.2)]], RED, tPv - .05, 10, { w: 8, tOut: tV - .3 });
  h += arw([[xh - 110, S.Y(7.2)], [xh - 110, S.Y(12.6)]], GRN, tVk - .05, 10, { w: 8, tOut: tV - .3 });
  h += TXT(xh - 470, S.Y(9.6), PL('продавили · выкупили', 'gr', 32), tVk + .2, { tOut: tV - .3 });
  h += TXT(xh - 300, S.Y(5.4), PL('ПОКУПАТЕЛИ СИЛЬНЕЕ', 'gn', 40), tPk, { tOut: tV - .3 });
  // вход и стоп
  h += DASHL(xh - 60, S.Y(13.4), 1590 - xh + 60, NEU, tV, { th: 6 });
  h += TXT(xh + 210, S.Y(13.4) - 66, pillH('ВХОД — пробой верха молота', NEU, '#fff', 32), tV + .1);
  h += S.cand(6, 13.1, 15.6, 12.9, 15.2, tPr, { grow: 12 });
  h += DOT(S.X(6), S.Y(13.4), NEU, tPr + .25, 12);
  h += DASHL(xh - 60, S.Y(6.5), 1590 - xh + 60, RED, tS, { th: 6 });
  h += TXT(xh + 210, S.Y(6.5) + 14, pillH('СТОП — под кончиком хвостика', RED, '#fff', 32), tKo);
  snd(tM, 'pik', -6); snd(tT, 'click', 0); snd(tX, 'click', 0); snd(tPd, 'click', -4); snd(tPv, 'tick', -6); snd(tVk, 'tick', -6); snd(tPk, 'pik', -8);
  snd(tV, 'click', 2); snd(tPr + .25, 'pik', -6, 0, 1.15); snd(tS, 'click', 2);
  const cam = camKeys([[T0, 1.0, 960, 540], [tT - .3, 1.0, 960, 540, 'lin'], [tT + .4, 1.14, 1000, 640], [tPd - .3, 1.14, 1000, 640, 'lin'], [tPd + .3, 1.04, 900, 540], [tPv - .3, 1.04, 900, 560, 'lin'], [tPv + .4, 1.14, 900, 700], [tV - .4, 1.14, 920, 700, 'lin'], [tV + .4, 1.0, 960, 560], [shotEnd(SID), 1.02, 960, 560, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'СХЕМА', kick: 'МОЛОТ · ПОКУПКА' });
}

/* ---------- падающая звезда: схема + чек-лист справа ---------- */
function buildStar(root) {
  const tNa = at(32, 'наоборот'), tPr = at(32, 'продажа'), tPo = at(32, 'после'), tT = at(32, 'тело'), tX = at(32, 'длинный');
  const tTy = at(33, 'тянули'), tSb = at(33, 'сбили'), tV = at(33, 'вход'), tPb = at(33, 'пробьет'), tS = at(33, 'стоп');
  const S = sch({ x0: 120, dx: 100, y0: 880, p0: 6, k: 32, w: 60 });
  const up = [[10, 12.6, 9.6, 12.2], [12.2, 15.0, 11.8, 14.6], [14.6, 17.0, 14.2, 16.6], [16.6, 18.4, 16.2, 18.0]];
  let h = up.map((c, i) => S.cand(i, ...c, T0 + .05 + i * .08)).join('');
  const L = 19, st = [18.9, 24.2, 18.4, 18.3], xs = S.X(4);
  h += `<div class="abs" style="left:40px;top:${S.Y(L) - 2}px;width:800px;border-top:5px dashed ${TEALD}"></div>`;
  h += S.cand(4, ...st, T0 + .4, { grow: 10 });
  h += arw([[xs + 60, S.Y(19.2)], [xs + 60, S.Y(23.8)]], GRN, tTy - .05, 9, { w: 7, tOut: tV - .2 });
  h += arw([[xs + 100, S.Y(23.8)], [xs + 100, S.Y(19.2)]], RED, tSb - .05, 9, { w: 7, tOut: tV - .2 });
  h += DASHL(40, S.Y(18.3), 800, NEU, tV, { th: 6 }) + TXT(40, S.Y(18.3) + 12, pillH('ВХОД', NEU, '#fff', 30), tV + .1);
  h += S.cand(5, 18.3, 18.5, 15.8, 16.2, tPb, { grow: 10 }) + DOT(S.X(5), S.Y(18.3), NEU, tPb + .25, 12);
  h += DASHL(40, S.Y(24.6), 800, RED, tS, { th: 6 }) + TXT(40, S.Y(24.6) - 60, pillH('СТОП', RED, '#fff', 30), tS + .1);
  const scheme = `<div class="box3" style="position:absolute;left:120px;top:150px;width:880px;height:830px;overflow:hidden" ${U(T0 + .02, 9, 30)}><div class="abs" style="left:0;top:-120px;width:880px;height:950px">${h}</div>
    <div class="abs" style="left:30px;bottom:26px">${ex('СХЕМА')}</div></div>`;
  const rows = [['ПОСЛЕ РОСТА', tPo], ['ТЕЛО МАЛЕНЬКОЕ — СНИЗУ', tT], ['ДЛИННЫЙ ХВОСТИК — СВЕРХУ', tX], ['ПОКУПАТЕЛЕЙ СБИЛИ', tSb], ['ВХОД — ПРОБОЙ НИЗА', tV], ['СТОП — ЧУТЬ ВЫШЕ ХВОСТИКА', tS]];
  rows.forEach(([, t]) => snd(t, 'click', 0, .5));
  const list = `<div class="box3" style="position:absolute;left:1060px;top:150px;width:740px;height:830px;padding:34px 40px" ${U(T0 + .06, 9, 30)}>
    <div class="nw" style="font:900 46px Mont">ПАДАЮЩАЯ ЗВЕЗДА</div><div style="margin:12px 0 18px;display:flex;gap:12px">${PL('ПРОДАЖА', 'rd', 30)}<span ${U(tNa, 8, 12)}>${PL('молот наоборот', 'gr', 30)}</span></div>
    ${rows.map(([tx, t], i) => `<div style="display:flex;gap:18px;align-items:center;padding:16px 0;border-top:1.5px solid #EEF1F5" ${U(t, 8, 18)}><span style="width:46px;height:46px;border-radius:50%;flex:none;display:grid;place-items:center;font:800 24px Mont;background:${i >= 4 ? (i === 4 ? NEU : RED) : '#FFD60A'};color:${i >= 4 ? '#fff' : INK}">${i + 1}</span><span class="nw" style="font:800 34px Mont">${tx}</span></div>`).join('')}</div>`;
  snd(tPr, 'pik', -8); snd(tPb + .25, 'pik', -6, -.3, 1.15);
  root.innerHTML = NOCARD(scheme + list, { cam: camKeys([[T0, 1.0, 960, 560], [tTy - .3, 1.0, 960, 560, 'lin'], [tTy + .4, 1.03, 900, 540], [shotEnd(SID), 1.03, 920, 540, 'lin']]) });
}

/* ---------- бычье поглощение: что это (слева) и вход заявкой (справа) ---------- */
function buildBull(root) {
  const tPa = at(35, 'падала'), tBo = at(35, 'большая'), tNa = at(35, 'накрывает'), tVe = at(35, 'верх'), tNz = at(35, 'низ');
  const tOt = at(36, 'отыграли'), tPro = at(36, 'продавцы');
  const tDr = at(37, 'другой'), tNe = at(37, 'не'), tZa = at(37, 'заявку'), tVr = at(37, 'верх'), tPb = at(37, 'пробила'), tVs = at(37, 'сделке'), tS = at(37, 'стоп'), tNi = at(37, 'низа');
  const S = sch({ x0: 90, dx: 95, y0: 700, p0: 12.2, k: 56, w: 62 });
  const dn = [[19, 19.4, 17.2, 17.6], [17.6, 18.0, 15.6, 16.0], [16.0, 16.4, 14.4, 14.8]];
  const red = [14.8, 15.1, 13.4, 13.8], grn = [13.6, 16.4, 13.0, 16.0];
  let l = dn.map((c, i) => S.cand(i, ...c, tPa + i * .12, { grow: 7 })).join('') + S.cand(3, ...red, tPa + .4, { grow: 7 });
  l += S.cand(4, ...grn, tBo, { grow: 14 });
  l += `<div class="abs" style="left:${S.X(4) - 60}px;top:${S.Y(16.4) - 12}px;width:${S.X(4) - S.X(3) + 120}px;height:${S.Y(13.0) - S.Y(16.4) + 24}px;border:6px solid #FFD60A;border-radius:16px" ${POP(tNa, 10, .8)}></div>`;
  l += TXT(S.X(4) + 50, S.Y(16.6) - 30, PL('верх выше ↑', 'gn', 30), tVe) + TXT(S.X(4) + 50, S.Y(12.8) + 4, PL('низ ниже ↓', 'gn', 30), tNz);
  l += `<div class="abs" style="left:${S.X(3) - 50}px;top:${S.Y(15.1)}px;width:100px;height:${S.Y(13.4) - S.Y(15.1)}px;border-radius:10px;background:repeating-linear-gradient(45deg,rgba(34,197,94,.35) 0 10px,transparent 10px 20px)" ${FADE(tOt, 8)}></div>`;
  l += TXT(40, 740, `<div style="font:800 32px/1.25 Mont;color:#15924A;white-space:normal;width:690px">покупатели за одну свечу отыграли всё, что сделали продавцы</div>`, tOt + .1);
  const left = `<div class="box3" style="position:absolute;left:110px;top:150px;width:780px;height:860px;overflow:hidden" ${U(T0 + .02, 9, 30)}>
    <div class="abs nw" style="left:40px;top:30px;font:900 44px Mont">БЫЧЬЕ ПОГЛОЩЕНИЕ</div><div class="abs" style="left:40px;top:94px">${PL('ПОКУПКА', 'gn', 30)}</div><div class="abs" style="left:0;top:0;width:780px;height:860px">${l}</div></div>`;
  // справа: вход заявкой
  const R = sch({ x0: 230, dx: 170, y0: 780, p0: 11.6, k: 110, w: 96 });
  const D = Math.round(((tPb - tZa - .3) / .6) * 30);
  let r = R.cand(0, ...red, T0 - 5) + R.cand(1, ...grn, tZa + .3, { grow: Math.max(20, D), ea: 'lin' });
  r += DASHL(60, R.Y(15.1), 660, NEU, tZa, { th: 6 }) + TXT(480, R.Y(15.1) - 64, pillH('ЗАЯВКА', NEU, '#fff', 32), tVr);
  r += DOT(R.X(1), R.Y(15.1), NEU, tPb, 15) + TXT(R.X(1) + 70, R.Y(15.1) + 14, PL('вы в сделке', 'tl', 32), tVs - .1);
  r += DASHL(60, R.Y(12.8), 660, RED, tS, { th: 6 }) + TXT(300, R.Y(12.8) + 14, pillH('СТОП — ниже зелёной', RED, '#fff', 32), tNi);
  r += `<div class="abs nw" style="left:40px;top:96px;display:flex;gap:12px;align-items:center" ${U(tNe, 8, 14)}><svg width="44" height="44" viewBox="0 0 44 44"><circle cx="22" cy="22" r="18" fill="none" stroke="#98A1AE" stroke-width="4"/><path d="M22 10v12l8 6" stroke="#98A1AE" stroke-width="4" fill="none" stroke-linecap="round"/><path d="M6 6 L38 38" stroke="${RED}" stroke-width="5" stroke-linecap="round"/></svg><span style="font:800 30px Mont;color:#5B6472">закрытия не ждём</span></div>`;
  const right = `<div class="box3" style="position:absolute;left:1010px;top:150px;width:780px;height:860px;overflow:hidden" ${U(tDr - .1, 10, 40)}>
    <div class="abs nw" style="left:40px;top:30px;font:900 44px Mont">ВХОД — <span class="t">ЗАЯВКОЙ ЗАРАНЕЕ</span></div><div class="abs" style="left:0;top:0;width:780px;height:860px">${r}</div></div>`;
  snd(tPa, 'tick', -10); snd(tBo, 'pik', -6); snd(tNa, 'click', 0); snd(tVe, 'click', -3); snd(tNz, 'click', -3); snd(tOt, 'pik', -8); snd(tDr - .1, 'pik', -8, .4);
  snd(tZa, 'click', 2, .4); snd(tPb, 'pik', -4, .4, 1.15); snd(tS, 'click', 2, .4);
  root.innerHTML = NOCARD(left + right + `<div class="abs" style="left:110px;top:1025px">${ex('СХЕМА')}</div>`,
    { cam: camKeys([[T0, 1.08, 560, 560], [tDr - .4, 1.08, 560, 570, 'lin'], [tDr + .3, 1.08, 1360, 570], [shotEnd(SID), 1.1, 1370, 570, 'lin']]) });
}

/* ---------- медвежье поглощение: зеркально ---------- */
function buildBear(root) {
  const tZe = at(38, 'зеркально'), tPo = at(38, 'после'), tBo = at(38, 'большая'), tNa = at(38, 'накрывает'), tV = at(38, 'вход'), tNz = at(38, 'низ'), tS = at(38, 'стоп'), tVr = at(38, 'верха');
  const S = sch({ x0: 520, dx: 130, y0: 900, p0: 4, k: 36, w: 76 });
  const up = [[6, 8.6, 5.6, 8.2], [8.2, 10.8, 7.8, 10.4], [10.4, 12.8, 10.0, 12.4]];
  const g = [12.4, 13.6, 12.2, 13.3], r = [13.5, 14.2, 11.4, 11.8];
  let h = up.map((c, i) => S.cand(i, ...c, T0 + .05 + i * .08)).join('') + S.cand(3, ...g, T0 + .3);
  h += arw([[S.X(0) - 40, S.Y(6.8)], [S.X(2) + 40, S.Y(13.6)]], GRN, tPo - .05, 10, { w: 7, dash: 1, tOut: tV });
  h += S.cand(4, ...r, tBo, { grow: 14 });
  h += `<div class="abs" style="left:${S.X(4) - 64}px;top:${S.Y(14.2) - 12}px;width:${S.X(4) - S.X(3) + 128}px;height:${S.Y(11.4) - S.Y(14.2) + 24}px;border:6px solid #FFD60A;border-radius:16px" data-a="${A('pop', tNa, 10, 'outBack', .8)}; ${OUT(tV - .2)}"></div>`;
  h += DASHL(S.X(3) - 60, S.Y(12.2), 1600 - S.X(3), NEU, tV, { th: 6 }) + TXT(S.X(5) + 40, S.Y(12.2) + 14, pillH('ВХОД — низ зелёной', NEU, '#fff', 32), tNz);
  h += S.cand(5, 11.8, 12.0, 10.0, 10.3, tNz + .3, { grow: 10 }) + DOT(S.X(5), S.Y(12.2), NEU, tNz + .55, 12);
  h += DASHL(S.X(3) - 60, S.Y(14.5), 1600 - S.X(3), RED, tS, { th: 6 }) + TXT(S.X(5) + 40, S.Y(14.5) - 64, pillH('СТОП — чуть выше красной', RED, '#fff', 32), tVr);
  // мини-зеркало
  h += `<div class="abs" style="left:90px;top:170px" ${POP(tZe, 10, .7)}><div class="box3" style="width:300px;height:240px;display:flex;align-items:center;justify-content:center;gap:12px">
    <svg width="120" height="180" viewBox="0 0 120 180">${CI([35, 70, 80, 130, 140, RED], 34) + CI([85, 30, 40, 160, 170, GRN], 34)}</svg><span style="font:900 40px Mont;color:#98A1AE">⇄</span>
    <svg width="120" height="180" viewBox="0 0 120 180">${CI([35, 60, 70, 120, 130, GRN], 34) + CI([85, 30, 40, 160, 170, RED], 34)}</svg></div><div class="aux nw" style="text-align:center;font-size:32px;margin-top:10px">зеркально</div></div>`;
  snd(tZe, 'pik', -8); snd(tBo, 'pik', -6); snd(tNa, 'click', 0); snd(tV, 'click', 2); snd(tNz + .55, 'pik', -6, 0, 1.15); snd(tS, 'click', 2);
  const cam = camKeys([[T0, 1.0, 960, 540], [tBo - .3, 1.0, 960, 540, 'lin'], [tBo + .4, 1.1, 1100, 560], [tV - .3, 1.1, 1100, 560, 'lin'], [tV + .4, 1.04, 1060, 560], [shotEnd(SID), 1.05, 1070, 560, 'lin']]);
  root.innerHTML = CARD(`<div class="abs" style="inset:0;overflow:hidden;border-radius:28px">${h}</div>`, { cam, ex: 'СХЕМА', kick: 'МЕДВЕЖЬЕ ПОГЛОЩЕНИЕ · ПРОДАЖА' });
}

/* ---------- стоп по свече, цель 2–3R, размер от стопа ---------- */
function buildRR(root) {
  const tS = at(39, 'стоп'), tSv = at(39, 'свече'), tC = at(39, 'цель'), t2 = at(39, 'два'), t3 = at(39, 'три'), tR = at(39, 'размер'), tOt = at(39, 'от'), tPo = at(39, 'потерять'),
    t1 = at(39, 'один'), tDo = at(39, 'долю'), tPr = at(39, 'процент');
  const S = sch({ x0: 120, dx: 96, y0: 860, p0: 2, k: 30, w: 56 });
  const dn = [[18, 18.4, 15.6, 16.0], [16.0, 16.4, 13.6, 14.0], [14.0, 14.4, 12.2, 12.6]];
  let h = dn.map((c, i) => S.cand(i, ...c, T0 - 5)).join('') + S.cand(3, 12.4, 13.4, 8.6, 13.1, T0 - 5);
  const yE = S.Y(13.4), yS = S.Y(8.4), d = yS - yE, x0 = S.X(3) + 50, w = 250;
  h += `<div class="abs" style="left:${x0}px;top:${yE}px;width:${w}px;height:${d}px;background:rgba(239,68,68,.16);border-top:5px solid ${NEU};border-bottom:5px solid ${RED};transform-origin:top" data-a="growy ${fr(tS)} 10 outCubic"></div>`;
  h += TXT(x0 + w + 18, yS - 30, pillH('СТОП · 1R', RED, '#fff', 30), tSv);
  h += `<div class="abs" style="left:${x0}px;top:${yE - 2 * d}px;width:${w}px;height:${2 * d}px;background:rgba(34,197,94,.16);border-top:5px solid ${GRN};transform-origin:bottom" data-a="growy ${fr(tC)} 12 outCubic"></div>`;
  h += TXT(x0 + w + 18, yE - 2 * d - 30, pillH('ЦЕЛЬ · 2R', GRN, '#fff', 30), t2);
  h += `<div class="abs" style="left:${x0}px;top:${yE - 3 * d}px;width:${w}px;height:${d}px;border-top:5px dashed ${GRN};background:rgba(34,197,94,.07)" ${FADE(t3, 8)}></div>`;
  h += TXT(x0 + w + 18, yE - 3 * d - 30, PL('можно 3R', 'gn', 30), t3 + .1);
  h += TXT(x0 + w + 18, yE - 30, pillH('ВХОД', NEU, '#fff', 30), T0 + .2);
  const scheme = `<div class="box3" style="position:absolute;left:110px;top:150px;width:1000px;height:860px;overflow:hidden" ${U(T0 + .02, 9, 30)}><div class="abs" style="left:0;top:0;width:1000px;height:860px">${h}</div>
    <div class="abs" style="left:30px;bottom:26px">${ex('СХЕМА')}</div></div>`;
  const rows = [[`считаете <b>от стопа</b>`, tOt], [`выбило стоп → минус ровно <b class="r">1R</b>`, tPo], [`<b>1R</b> — заранее выбранная доля счёта`, tDo]];
  const card = `<div class="box3" style="position:absolute;left:1160px;top:150px;width:640px;height:860px;padding:40px 44px;opacity:0" ${K({ op: [[0, 0], [tR - .1, 0], [tR + .2, 1]] })}>
    <div class="nw" style="font:900 46px Mont">РАЗМЕР СДЕЛКИ</div>
    ${rows.map(([tx, t]) => `<div style="padding:24px 0;border-top:1.5px solid #EEF1F5;margin-top:14px;font:600 36px/1.3 Inter;color:#0E1116" ${U(t, 8, 18)}>${tx.replace(/<b/g, '<b style="font-weight:800"')}</div>`).join('')}
    <div style="margin-top:30px;text-align:center" ${POP(t1, 10, .5)}><span class="pill rd" style="font-size:84px;padding:14px 44px">1R</span></div>
    <div style="margin-top:30px;text-align:center" ${U(tPr - .1, 9, 16)}>${PL('обычно 1 % счёта', 'yl', 42)}</div></div>`;
  snd(tS, 'pik', -8); snd(tSv, 'click', -2); snd(tC, 'pik', -6); snd(t2, 'click', 0); snd(t3, 'click', -2); snd(tR, 'pik', -8, .4); rows.forEach(([, t]) => snd(t, 'click', 0, .4)); snd(t1, 'pik', -4, .4); snd(tPr - .1, 'click', 0, .4);
  root.innerHTML = NOCARD(scheme + card, { cam: camKeys([[T0, 1.06, 640, 560], [tR - .4, 1.06, 660, 560, 'lin'], [tR + .4, 1.0, 960, 540], [shotEnd(SID), 1.02, 960, 540, 'lin']]) });
}

/* ---------- итог: одна карточка (плюс пауза под скрин — вставка без голоса) ---------- */
const CARD3 = [['1 ДЕНЬ', 'Отметьте <b>вчерашний максимум</b> и <b>минимум</b>'], ['15 МИН', 'Свеча <b>закрылась за линией</b>: выше — покупки, ниже — продажи'],
  ['5 МИН', '<b>Ретест</b> линии + разворотная свеча → <b>вход</b>, стоп по свече, <b>цель 2–3R</b>']];
function buildCard(root) {
  const ts = [at(41, 'первое'), at(42, 'второе'), at(43, 'третье')], hl = [[at(41, 'вчерашний'), at(41, 'минимум')], [at(42, 'закроется'), at(42, 'продажи')], [at(43, 'возврата'), at(43, 'цель')]];
  ts.forEach(t => { snd(t, 'click', 2); snd(t + .04, 'pik', -10); });
  const nx = i => i < 2 ? ts[i + 1] : le(43) + .6;
  const mini = `<svg width="300" height="70" viewBox="0 0 300 70">${CI([22, 14, 14, 26, 62, GRN], 18) + CI([82, 6, 44, 54, 58, RED], 18) + CI([140, 24, 28, 46, 50, RED], 16) + CI([168, 8, 12, 58, 62, GRN], 18) + CI([232, 22, 26, 44, 48, GRN], 16) + CI([260, 8, 12, 58, 62, RED], 18)}</svg>`;
  root.innerHTML = `<div class="bg"></div><div class="cam" ${drift(T0, le(43) + 4.6, 1.02)}><div class="card big" style="padding:50px 90px" data-a="${A('pop', T0 + .01, 8, 'outCubic', .95)}">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px"><span class="nw" style="font:900 72px Mont">ПРОБОЙ И РЕТЕСТ</span><span class="kick">СДЕЛАЙТЕ СКРИН</span></div>
    ${CARD3.map(([tf, tx], i) => `<div style="position:relative;display:flex;gap:30px;align-items:center;padding:34px 26px;border-top:1.5px solid #EEF1F5;min-height:200px" ${U(ts[i], 9, 26)}>
      <div class="abs" style="inset:0;border-radius:18px;background:#FFF6CC" ${K({ op: [[0, 0], [ts[i] - .05, 0], [ts[i] + .2, 1], [nx(i) - .05, 1], [nx(i) + .2, 0]] })}></div>
      <span style="position:relative;width:72px;height:72px;border-radius:50%;flex:none;display:grid;place-items:center;font:900 36px Mont;background:#FFD60A">${i + 1}</span>
      <span class="pill gr" style="position:relative;font-size:38px;width:200px;text-align:center;background:#0E1116;color:#fff">${tf}</span>
      <div style="position:relative;font:600 44px/1.25 Inter;color:#0E1116">${tx.replace(/<b>/g, '<b style="font-weight:800">')}${i === 2 ? `<div style="margin-top:10px" ${U(hl[2][0] + 1.6, 8, 12)}>${mini}</div>` : ''}</div></div>`).join('')}
    <div class="aux" style="font-size:30px;margin-top:6px">Ни одного индикатора · учебный материал, не инвестиционная рекомендация</div></div></div>`;
}

/* ---------- больше монет — больше сетапов ---------- */
function buildCoins(root) {
  const tP = at(56, 'прогоняйте'), tN = at(56, 'несколько'), tE = at(56, 'эфир'), tB = at(56, 'биткоин');
  const C = [['BTC', '₿', '#F7931A', tB, 1], ['ETH', 'Ξ', '#627EEA', tE, 2], ['SOL', 'S', '#14B88F', tN + .3, 0], ['XRP', 'X', '#23292F', tN + .45, 0]];
  let h = C.map(([n, s, c, t, on], i) => { snd(T0 + .1 + i * .08, 'pik', -12);
    let ch = '', p = 50; for (let j = 0; j < 16; j++) { const q = p + Math.sin(j * 1.3 + i * 2) * 10 + Math.sin(j * .4 + i) * 6; ch += (j ? 'L' : 'M') + (20 + j * 20) + ',' + q.toFixed(1); p = 50 + (q - 50) * .5; }
    const marks = [3, 9, 13].map((j, k) => `<circle cx="${20 + j * 20}" cy="18" r="9" fill="#FFD60A" stroke="#0E1116" stroke-width="3" data-a="${A('pop', tN + .1 + i * .15 + k * .12, 6, 'outBack', .3)}"/>`).join('');
    return `<div class="box3" style="position:absolute;left:${130 + i * 425}px;top:330px;width:385px;height:470px" ${POP(T0 + .1 + i * .08, 9, .85)}>
      ${on ? `<div class="abs" style="inset:-6px;border-radius:32px;border:7px solid #FFD60A" ${K({ op: [[0, 0], [t, 0], [t + .15, 1]] })}></div>` : ''}
      <div style="display:flex;gap:18px;align-items:center;padding:34px 34px 0"><span style="width:84px;height:84px;border-radius:50%;background:${c};display:grid;place-items:center;font:900 48px Mont;color:#fff">${s}</span><span style="font:900 54px Mont">${n}</span></div>
      <svg class="abs" style="left:22px;top:200px" width="340" height="120" viewBox="0 0 340 120"><path d="${ch}" transform="translate(0,30)" fill="none" stroke="#98A1AE" stroke-width="5"/>${marks}</svg>
      <div class="abs nw aux" style="left:34px;bottom:34px;font-size:32px">сетапы <span style="display:inline-block;width:22px;height:22px;border-radius:50%;background:#FFD60A;border:3px solid #0E1116;vertical-align:middle"></span></div></div>`; }).join('');
  h += `<div class="abs nw" style="left:130px;top:150px;font:900 66px Mont" ${U(tN, 9, 20)}>БОЛЬШЕ МОНЕТ → <span class="t">БОЛЬШЕ СЕТАПОВ</span></div>`;
  snd(tN, 'click', 2); snd(tE, 'pik', -6); snd(tB, 'pik', -6);
  root.innerHTML = NOCARD(h, { cam: camKeys([[T0, 1.0, 960, 560], [tE - .3, 1.0, 960, 560, 'lin'], [tE + .4, 1.06, 700, 560], [shotEnd(SID), 1.07, 640, 560, 'lin']]) });
}

/* ---------- финал: всё правило целиком ---------- */
function buildFinal(root) {
  const tP = at(60, 'правило'), tD = at(60, 'дневной'), t15 = at(60, 'пятнадцать'), t5 = at(60, 'пять'), tNi = at(60, 'ни'), tI = at(60, 'индикатора');
  const ic = {
    d: `<svg width="200" height="150" viewBox="0 0 200 150"><line x1="10" x2="190" y1="30" y2="30" stroke="#0E1116" stroke-width="5" stroke-dasharray="12 9"/><line x1="10" x2="190" y1="120" y2="120" stroke="#0E1116" stroke-width="5" stroke-dasharray="12 9"/>${CI([100, 30, 50, 100, 120, GRN], 50)}</svg>`,
    m: `<svg width="200" height="150" viewBox="0 0 200 150"><line x1="10" x2="190" y1="70" y2="70" stroke="#0E1116" stroke-width="5" stroke-dasharray="12 9"/>${CI([60, 80, 90, 120, 130, RED], 34) + CI([120, 30, 40, 110, 120, GRN], 34)}<circle cx="120" cy="40" r="11" fill="${TEALD}"/></svg>`,
    v: `<svg width="200" height="150" viewBox="0 0 200 150"><line x1="10" x2="190" y1="90" y2="90" stroke="${TEALD}" stroke-width="5" stroke-dasharray="12 9"/>${CI([100, 30, 30, 55, 140, GRN], 44)}<line x1="10" x2="190" y1="26" y2="26" stroke="${NEU}" stroke-width="5"/></svg>`,
  };
  const C = [['1 ДЕНЬ', 'ГРАНИЦЫ', ic.d, tD], ['15 МИН', 'ПРОБОЙ', ic.m, t15], ['5 МИН', 'ВХОД', ic.v, t5]];
  let h = C.map(([tf, w, svg, t], i) => { snd(t, 'pik', -6, -.5 + i * .5);
    return `<div class="box3" style="position:absolute;left:${150 + i * 570}px;top:250px;width:480px;height:470px;text-align:center" ${U(t - .05, 10, 40)}>
      <div style="padding-top:34px"><span class="pill" style="font-size:38px;background:#0E1116;color:#fff">${tf}</span></div><div style="margin-top:34px">${svg}</div>
      <div style="font:900 64px Mont;margin-top:24px">${w}</div></div>${i < 2 ? `<div class="abs nw" style="left:${650 + i * 570}px;top:440px;font:900 70px Mont;color:#C9CED6" ${FADE(C[i + 1][3] - .2, 6)}>→</div>` : ''}`; }).join('');
  h += `<div class="abs nw" style="left:150px;top:110px" ${U(tP, 9, 16)}><span class="kick" style="font-size:32px">ВСЁ ПРАВИЛО ЦЕЛИКОМ</span></div>`;
  const ind = ['RSI', 'MACD', 'EMA', 'Боллинджер'];
  h += `<div class="abs nw" style="left:150px;top:800px;display:flex;gap:18px;align-items:center" ${U(tNi - .1, 9, 20)}>` + ind.map((x, i) => `<span style="position:relative;font:800 36px Mont;color:#98A1AE;background:#EEF1F5;border-radius:14px;padding:12px 22px">${x}<span class="abs" style="left:8px;right:8px;top:50%;height:6px;margin-top:-3px;background:${RED};border-radius:3px;transform-origin:left" data-a="growx ${fr(tNi + .1 + i * .1)} 6 outCubic"></span></span>`).join('') +
    `<span style="font:900 64px Mont;margin-left:30px">ИНДИКАТОРОВ: <span class="t" data-a="${A('count', tNi + .1, 16, 'outQuart', 4, 0, 0)}">0</span></span></div>`;
  snd(tNi, 'click', 0); for (let i = 0; i < 4; i++) snd(tNi + .1 + i * .1, 'tick', -8); snd(tI, 'pik', -4);
  root.innerHTML = NOCARD(h, { cam: camKeys([[T0, 1.04, 620, 520], [t15 - .3, 1.04, 640, 520, 'lin'], [t15 + .3, 1.04, 960, 520], [t5 - .2, 1.04, 980, 520, 'lin'], [t5 + .3, 1.04, 1280, 520], [tNi - .3, 1.04, 1290, 520, 'lin'], [tNi + .3, 1.0, 960, 560], [shotEnd(SID), 1.02, 960, 560, 'lin']]) });
}

/* ---------- конечная заставка: место под два ролика YouTube ---------- */
function buildEnd(root) {
  snd(T0 + .05, 'pik', -5);
  const slot = (x, t) => `<div class="abs" style="left:${x}px;top:430px;width:720px;height:405px;border-radius:28px;background:#fff;box-shadow:0 1px 2px rgba(14,17,22,.05),0 10px 30px rgba(14,17,22,.07),0 40px 90px -30px rgba(14,17,22,.18);display:grid;place-items:center" ${U(t, 10, 40)}>
    <svg width="110" height="110" viewBox="0 0 110 110"><circle cx="55" cy="55" r="52" fill="#EEF1F5"/><path d="M44 34 L78 55 L44 76 Z" fill="#C9CED6"/></svg></div>`;
  root.innerHTML = `<div class="bg"></div><div class="cam" ${drift(T0, END, 1.03)}>
    <div class="abs" style="left:0;right:0;top:150px;text-align:center" ${POP(T0, 8, .6)}><span class="zpill" style="position:static;display:inline-block">СЛЕДУЮЩИЙ РАЗБОР</span></div>
    <div class="abs nw" style="left:0;right:0;top:250px;text-align:center;font:900 92px/1 Mont" ${U(T0 + .1, 10, 40)}>СМОТРИТЕ ДАЛЬШЕ</div>
    ${slot(200, T0 + .3)}${slot(1000, T0 + .4)}</div>`;
}

/* ---------- заставка шага ---------- */
const ZIC = {
  day: `<svg width="300" height="300" viewBox="0 0 300 300"><line x1="20" x2="280" y1="70" y2="70" stroke="#0E1116" stroke-width="7" stroke-dasharray="16 11"/><line x1="20" x2="280" y1="230" y2="230" stroke="#0E1116" stroke-width="7" stroke-dasharray="16 11"/>${CI([150, 70, 100, 200, 230, '#22C55E'], 80)}</svg>`,
  brk: `<svg width="300" height="300" viewBox="0 0 300 300"><line x1="20" x2="280" y1="140" y2="140" stroke="#0E1116" stroke-width="7" stroke-dasharray="16 11"/>${CI([95, 160, 175, 235, 250, '#EF4444'], 56) + CI([195, 60, 75, 220, 235, '#22C55E'], 56)}<circle cx="195" cy="75" r="16" fill="#00957F"/></svg>`,
  ham: `<svg width="300" height="300" viewBox="0 0 300 300"><line x1="20" x2="280" y1="190" y2="190" stroke="#00957F" stroke-width="7" stroke-dasharray="16 11"/>${CI([150, 60, 60, 110, 260, '#22C55E'], 80)}</svg>`,
  cur: `<svg width="300" height="300" viewBox="0 0 300 300"><rect x="0" y="0" width="300" height="300" rx="20" fill="#0B0C0E"/>${[[40, 150, 200], [70, 130, 190], [100, 110, 170], [130, 120, 180]].map(([x, a, b], i) => `<rect x="${x - 3}" y="${a - 20}" width="6" height="${b - a + 40}" fill="${i % 2 ? '#EF4444' : '#22C55E'}"/><rect x="${x - 11}" y="${a}" width="22" height="${b - a}" rx="4" fill="${i % 2 ? '#EF4444' : '#22C55E'}"/>`).join('')}<rect x="160" y="0" width="140" height="300" fill="#2A2F38"/><line x1="160" x2="160" y1="0" y2="300" stroke="#FFD60A" stroke-width="6" stroke-dasharray="14 10"/><path d="M200 150 h60 M245 135 l15 15 l-15 15" stroke="#FFD60A" stroke-width="7" fill="none" stroke-linecap="round"/></svg>`,
};
function buildZast(root, o) {
  const t = T0 - .25; snd(T0, 'logo', 0);
  const lines = (o.t.match(/<br>/g) || []).length + 1;
  const mx = Math.max(...o.t.split('<br>').map(x => x.length)), zfs = Math.min(120, Math.floor(1060 / (mx * .8)));
  root.innerHTML = `<div class="bg"></div><div class="cam" style="transform-origin:30% 50%" data-a="zoom 0 75 lin 1 1.025">
    <div class="zn" data-a="${A('left', t + .1, 12, 'outCubic', 50)}">${o.n}</div>
    <div class="zt" style="font-size:${zfs}px" data-a="${A('up', t + .2, 14, 'outQuint', 50)}">${o.t}</div>
    <div class="zbar" style="top:${362 + lines * zfs * .98 + 30}px" data-a="${A('growx', t + .62, 12)}"></div>
    <div class="card" style="left:1260px;top:300px;width:480px;height:480px;display:grid;place-items:center" data-a="${A('pop', t + .35, 12, 'outCubic', .9)}">${ZIC[o.ic]}</div>
  </div>`;
}

/* ================= ПРАКТИКА: график Bybit (запись tv_live, BYBIT:BTCUSDT.P, тёмная тема, время UTC) + наш слой =================
   Координаты — пиксели кадра 3200×1800 (tv_*.png). Свечи — tvdata.js (prep.py): a[i] = [x, hi, lo, верх тела, низ тела, цвет], последняя — t_last.
   Камера [t, z, cx, cy, ease]: z=1 — график без панелей; z ≤ 1.93 (не крупнее 1:1). Живых цен и итогов сделок не подписываем (решение владельца 19.12). */
const TVK0 = 1600 / 3090;
const IMG = { d1: 'tv_d1.png', m15: 'tv_m15.png', m5: 'tv_m5.png' };
const COL = { g: '#22C55E', r: '#EF4444', w: '#FFFFFF', y: '#FFD60A', t: '#2FE6CB', k: '#0E1116', gr: '#9AA4B2', b: '#5B8CFF', n: '#8B7CFF' };
const CHIPC = { b: ['#5B8CFF', '#fff'], w: ['#fff', '#0E1116'], g: ['#22C55E', '#fff'], r: ['#EF4444', '#fff'], y: ['#FFD60A', '#0E1116'], t: ['#2FE6CB', '#0E1116'], k: ['#0E1116', '#fff'], n: ['#6D5EF6', '#fff'], gr: ['#5B6472', '#fff'] };
const TD = window.TVD;
function CA(n, i) { const c = TD[n].a[i]; if (!c) { ERR.push(`нет свечи ${n} ${i}`); return { x: 0, hi: 0, lo: 0, bt: 0, bb: 0, c: 'g', cl: 0 }; } return { x: c[0], hi: c[1], lo: c[2], bt: c[3], bb: c[4], c: c[5], cl: c[5] === 'g' ? c[3] : c[4] }; }
const LAB = 'Bybit · BTCUSDT бессрочный · график TradingView · без регистрации';
const BL = (txt, t, tOut, c = '#fff', fg = '#0E1116') => ({ k: 'fix', t, tOut, html: `<span class="tchip" style="left:auto;right:120px;bottom:24px;top:auto;background:${c};color:${fg}">${txt}</span>` });
const BC = (txt, t, tOut, c = '#fff', fg = '#0E1116') => ({ k: 'fix', t, tOut, html: `<div style="position:absolute;left:0;right:0;bottom:24px;text-align:center"><span class="tchip" style="position:static;display:inline-block;background:${c};color:${fg}">${txt}</span></div>` });
const TVX = {};
// дневной график: последняя свеча — сегодня; пары линий «вчерашний максимум/минимум» над каждым днём
const N1 = TD.d1.a.length - 1, SP1 = TD.d1.sp;
const pairEls = (i, t, du = .25, o = {}) => { const y = CA('d1', i - 1), x0 = y.x - SP1 * .45, x1 = CA('d1', i).x + SP1 * .55;
  return [{ k: 'hl', y: y.hi, x0, x1, t, du, col: o.col || 'w', w: 3, snd: false }, { k: 'hl', y: y.lo, x0, x1, t: t + du * .5, du, col: o.col || 'w', w: 3, snd: false }]; };
// 15 минут: граница сегодняшнего дня (00:00 UTC = 03:00 МСК), вчерашний диапазон, первая свеча, закрывшаяся за линией
const M = TD.m15, NM = M.a.length - 1, SPM = M.sp, NB = NM - Math.round((M.t_last % 86400) / 900);
const YD = (() => { let hi = 1e9, lo = 0; for (let i = Math.max(0, NB - 96); i < NB; i++) { const c = CA('m15', i); hi = Math.min(hi, c.hi); lo = Math.max(lo, c.lo); } return { hi, lo }; })();
const IBR = (() => { for (let i = NB; i <= NM; i++) { const c = CA('m15', i); if (c.cl < YD.hi - 2) return { i, up: 1 }; if (c.cl > YD.lo + 2) return { i, up: 0 }; } return { i: NB + 4, up: 1 }; })();
const XB = CA('m15', NB).x - SPM / 2, XEND = 3045;
const DAYL = (t = T0 - 5, du = .5) => [{ k: 'hl', y: YD.hi, x0: XB - 96 * SPM, x1: XEND, t, du, col: 'w', w: 4, dash: 1, snd: false }, { k: 'hl', y: YD.lo, x0: XB - 96 * SPM, x1: XEND, t: t + .15, du, col: 'w', w: 4, dash: 1, snd: false }];
const CAMM = (t0, t1) => [[t0, 1.25, 1964, 960], [t1, 1.27, 1964, 960, 'lin']];
const curt = (keys, o = {}) => Object.assign({ k: 'curtain', x: keys, t: o.t ?? T0 - 5 }, o);
const stepKeys = (i0, t0, n, dt) => { const k = [[0, CA('m15', i0).x - SPM / 2]]; for (let j = 0; j < n; j++) { const t = t0 + j * dt; k.push([t, CA('m15', i0 + j).x - SPM / 2], [t + Math.min(.16, dt * .5), CA('m15', i0 + j + 1).x - SPM / 2]); } return k; };
const STEPN = () => Math.floor((at(50, 'покажет') + .2 - at(50, 'одной')) / .42);      // сколько свечей открывает шторка в tv_step

TVX.tv_open = () => {
  const tB = at(46, 'без'), tTV = at(46, 'трейдинг'), tIn = at(46, 'инструментами');
  return { lab: LAB, img: 'd1', cam: [[T0, .9656, 1600, 880], [shotEnd(SID), 1.0, 1600, 880, 'lin']],
    els: [{ k: 'fix', t: tB, html: `<span class="tchip" style="left:330px;top:560px;background:#FFD60A;color:#0E1116;font-size:44px;padding:14px 30px">БЕСПЛАТНО · БЕЗ РЕГИСТРАЦИИ</span>` },
      { k: 'ring', x: 174, y: 1678, rx: 60, ry: 60, t: tTV, col: 'y' }, { k: 'chip', x: 270, y: 1678, dy: -28, an: 'l', txt: 'тот же график, что в TradingView', t: tTV + .2, c: 'w' },
      { k: 'box', x0: 14, y0: 96, x1: 96, y1: 980, t: tIn, col: 'y' }, { k: 'chip', x: 130, y: 300, dy: -26, an: 'l', txt: 'инструменты для разметки', t: tIn + .15, c: 'y' },
      { k: 'cur', keys: [[T0 + .4, 1500, 900], [tTV - .1, 230, 1660], [tIn - .1, 120, 420], [tIn + .6, 60, 220]] }] };
};
TVX.tv_tf = () => {
  const tBe = at(47, 'бессрочный'), tK = at(47, 'контракт'), tD = at(47, 'дневной');
  return { lab: LAB, img: 'd1', cam: [[T0, 1.0, 1600, 880], [shotEnd(SID), .98, 1600, 880, 'lin']],
    els: [{ k: 'box', x0: 166, y0: 94, x1: 610, y1: 140, t: tBe, col: 'y', tOut: tD - .2 }, { k: 'chip', x: 170, y: 160, an: 'l', txt: 'Perpetual Contract = бессрочный контракт', t: tK, c: 'y', tOut: tD - .15 },
      { k: 'box', x0: 194, y0: 18, x1: 228, y1: 62, t: tD + .05, col: 'y' }, { k: 'chip', x: 170, y: 160, an: 'l', txt: 'Д — дневной таймфрейм', t: tD + .1, c: 'w' },
      { k: 'cur', keys: [[T0 + .1, 60, 220], [tBe - .1, 400, 122], [tD - .15, 212, 44], [tD + .8, 420, 260]], clicks: [tBe, tD] }] };
};
TVX.tv_mark = () => {
  const tR = at(48, 'размечаете'), t60 = at(48, 'шестьдесят'), tDn = at(48, 'дней'), tK = at(48, 'каждому'), tVm = at(48, 'вчерашний'), tVn = at(48, 'вчерашний', 2), tMn = at(48, 'минимум');
  const els = [], slow = [N1, N1 - 1, N1 - 2], i0 = N1 - 87;
  slow.forEach((i, j) => { const t = tR + .25 + j * .75; els.push(...pairEls(i, t, .3)); snd(t + .05, 'click', 0); snd(t + .2, 'click', -2); });
  for (let i = N1 - 3, j = 0; i >= i0; i--, j++) { const t = t60 - .2 + j * .033; els.push(...pairEls(i, t, .12)); if (j % 6 === 0) snd(t, 'tick', -14); }
  const top = Math.min(...TD.d1.a.slice(i0 - 1).map(c => c[1])) - 70, xa = CA('d1', i0 - 1).x, xb = CA('d1', N1).x;
  els.push({ k: 'path', pts: [[xa, top + 40], [xa, top], [xb, top], [xb, top + 40]], t: tDn - .2, du: .5, col: 'y', w: 6, tOut: tK + .2 },
    { k: 'chip', x: (xa + xb) / 2, y: top, dy: 20, txt: '60–90 ДНЕЙ', t: tDn, c: 'y', big: 1, tOut: tK + .2 });
  const Y1 = CA('d1', N1 - 1), xT = CA('d1', N1).x;
  els.push({ k: 'box', x0: Y1.x - 14, y0: Y1.hi - 12, x1: Y1.x + 14, y1: Y1.lo + 12, t: tVm - .1, col: 'y' },
    { k: 'chip', x: Y1.x - 40, y: Y1.hi, dy: -30, an: 'r', txt: 'вчерашний максимум', t: tVm, c: 'w' }, { k: 'chip', x: Y1.x - 40, y: Y1.lo, dy: -26, an: 'r', txt: 'вчерашний минимум', t: tMn, c: 'w' });
  const a = CA('d1', N1), b = CA('d1', N1 - 1);
  els.push({ k: 'cur', keys: [[tR - .2, 2200, 900], [tR + .15, 54, 210], [tR + .25, b.x - 8, b.hi], [tR + .55, a.x + 10, b.hi], [tR + .7, b.x - 8, b.lo], [tR + 1.0, a.x + 10, b.lo], [tR + 1.9, a.x - 30, b.hi - 40]],
    clicks: [tR + .15, tR + .25, tR + .55, tR + .7, tR + 1.0], tOut: t60 - .3 });
  snd(tR + .15, 'click', 2);
  const yc = (Math.min(Y1.hi, a.hi) + Math.max(Y1.lo, a.lo)) / 2;
  return { lab: LAB, img: 'd1', cam: [[T0, 1.0, 1600, 880], [tR, 1.0, 1600, 880, 'lin'], [tR + .6, 1.9, xT - 200, yc], [t60 - .4, 1.9, xT - 210, yc, 'lin'], [t60 + .4, 1.0, 2000, 900], [tK + .1, 1.0, 2000, 900, 'lin'], [tK + .8, 1.9, xT - 300, yc], [shotEnd(SID), 1.92, xT - 300, yc, 'lin']], els };
};
TVX.tv_15a = () => {
  const tP = at(49, 'переключаетесь'), t15 = at(49, 'пятнадцать'), tM = at(49, 'минут');
  const els = [];
  for (let i = N1; i >= N1 - 87; i--) els.push(...pairEls(i, T0 - 5));
  const items = ['1 минута', '5 минут', '15 минут', '30 минут', '1 час', '4 часа', '1 день'];
  els.push({ k: 'fix', t: tP + .3, html: `<div style="position:absolute;left:112px;top:30px;width:280px;background:#1E222D;border-radius:10px;padding:8px 0;box-shadow:0 18px 40px rgba(0,0,0,.6);font:500 26px Inter;color:#D1D4DC">
    ${items.map((x, i) => `<div style="padding:9px 22px;position:relative">${i === 2 ? `<div style="position:absolute;inset:0;background:#2962FF;opacity:${t15 > T0 ? 0 : 1}" class="hl15"></div>` : ''}<span style="position:relative">${x}</span></div>`).join('')}</div>` });
  els.push({ k: 'box', x0: 236, y0: 18, x1: 276, y1: 62, t: tP + .1, col: 'y', tOut: t15 });
  els.push({ k: 'cur', keys: [[T0 + .1, 1500, 800], [tP + .1, 258, 44], [t15 - .05, 330, 354]], clicks: [tP + .2, tM - .05] });
  snd(tP + .3, 'pik', -10);
  return { lab: LAB, img: 'd1', cam: [[T0, .9656, 1600, 880], [shotEnd(SID), .9656, 1600, 880]], els, post: (root, t) => { const e = root.querySelector('.hl15'); if (e) e.style.opacity = t >= t15 - .05 ? 1 : 0; } };
};
TVX.tv_15b = () => {
  const tL = at(49, 'листаете'), tN = at(49, 'началу'), tD = at(49, 'дня');
  const cx0 = 1964;
  return { lab: LAB, img: 'm15', cam: [[T0, .9656, 1600, 880], [tL, .9656, 1600, 880, 'lin'], [tL + .4, 1.7, 2300, 880], [tN - .1, 1.7, 1700, 960, 'inOutCubic'], [tD + .3, 1.25, cx0, 960], [shotEnd(SID), 1.25, cx0, 960]],
    els: [...DAYL(T0 - 5), { k: 'box', x0: 212, y0: 18, x1: 262, y1: 62, t: T0 + .05, col: 'y', tOut: tL },
      { k: 'chip', x: 770, y: YD.hi, dy: -66, an: 'l', txt: 'линии с дневного остались', t: T0 + .3, c: 'w', tOut: tN },
      { k: 'vl', x: XB, t: tN, du: .4, col: 'y', w: 5, dash: 1 }, { k: 'chip', x: XB + 16, y: 250, an: 'l', txt: 'начало дня · 03:00 МСК', t: tN + .2, c: 'y', y: 420 },
      { k: 'cur', keys: [[T0, 330, 354], [tL - .1, 1200, 1100], [tN - .1, 2000, 1100], [tD, XB + 40, 400]], drag: [[tL + .4, tN - .1]] }] };
};
TVX.tv_step = () => {
  const tV = at(50, 'вправо'), tO = at(50, 'одной'), tNe = at(50, 'заглядывать'), tP = at(50, 'покажет');
  const n = STEPN();
  for (let j = 0; j < n; j++) snd(tO + j * .42, 'tick', -10);
  const keys = stepKeys(NB, tO, n, .42), xe = j => CA('m15', NB + j).x - SPM / 2;
  return { lab: LAB, img: 'm15', cam: CAMM(T0, shotEnd(SID)),
    els: [curt(keys, { t: tV - .2, pulse: tNe }), ...DAYL(T0 - 5), { k: 'vl', x: XB, t: T0 - 5, col: 'y', w: 5, dash: 1 },
      { k: 'chip', x: XB + 16, y: 250, an: 'l', txt: 'начало дня · 03:00 МСК', t: T0 - 5, c: 'y', tOut: tO, y: 420 },
      BL('15 мин · по одной свече →', tO, undefined, '#fff'),
      { k: 'cur', keys: [[tV - .3, XB + 200, 1400], [tO - .1, xe(0) + 6, 1300], ...[...Array(n)].map((_, j) => [tO + j * .42 + .16, xe(j + 1) + 6, 1300])], drag: [[tO - .05, tP + .2]] }] };
};
TVX.tv_check = () => {
  const tP = at(51, 'пробой'), tVz = at(51, 'возврат'), tRz = at(51, 'разворотную');
  const n0 = STEPN(), i0 = NB + n0, n = 6, dt = 1.1;
  const keys = [[0, CA('m15', i0).x - SPM / 2], ...stepKeys(i0, T0 + .5, n, dt).slice(1)];
  for (let j = 0; j < n; j++) snd(T0 + .5 + j * dt, 'tick', -14);
  const B = CA('m15', IBR.i), xc = CA('m15', i0 + n).x, C = CA('m15', i0 + n - 1);
  const row = (txt, t, ok) => `<div style="display:flex;gap:16px;align-items:center;padding:12px 0;border-top:1.5px solid #EEF1F5" data-a="${A('up', t, 8, 'outCubic', 14)}">
    ${ok ? `<span style="width:44px;height:44px;border-radius:50%;background:#22C55E;display:grid;place-items:center">${CHK.replace('width="46" height="46"', 'width="30" height="30"')}</span>` : `<span style="width:44px;height:44px;border-radius:50%;border:4px dashed #98A1AE;display:grid;place-items:center;font:800 18px Mont;color:#98A1AE">…</span>`}
    <span style="font:800 32px Mont;color:#0E1116">${txt}</span>${ok ? '' : '<span style="font:700 26px Inter;color:#5B6472;margin-left:auto">ждём</span>'}</div>`;
  const card = { k: 'fix', t: tP - .2, html: `<div style="position:absolute;left:28px;top:22px;width:700px;background:#fff;border-radius:22px;padding:14px 26px 8px;box-shadow:0 14px 40px rgba(0,0,0,.5)">
    <div style="font:800 22px Inter;letter-spacing:.2em;color:#5B6472;padding:6px 0 10px">ТРИ ШАГА</div>${row('ПРОБОЙ · 15 МИН', tP, 1)}${row('ВОЗВРАТ К ЛИНИИ · 5 МИН', tVz, 0)}${row('РАЗВОРОТНАЯ СВЕЧА', tRz, 0)}</div>` };
  snd(tP, 'pik', -4, 0, 1.15); snd(tVz, 'click', 0); snd(tRz, 'click', 0);
  return { lab: LAB, img: 'm15', cam: CAMM(T0, shotEnd(SID)),
    els: [curt(keys, { t: T0 - 5 }), ...DAYL(T0 - 5), { k: 'vl', x: XB, t: T0 - 5, col: 'y', w: 5, dash: 1 }, card,
      { k: 'box', x0: B.x - 15, y0: B.hi - 12, x1: B.x + 15, y1: B.lo + 12, t: tP, col: 'g' }, { k: 'chip', x: B.x + 30, y: B.cl, dy: 30, an: 'l', txt: 'закрылась за линией', t: tP + .2, c: 'g' },
      { k: 'path', pts: [[xc - 60, C.cl], [xc - 60, IBR.up ? YD.hi - 10 : YD.lo + 10]], t: tVz + .1, du: .6, col: 'y', w: 6, arrow: 1, dash: 1 },
      { k: 'chip', x: xc - 40, y: (C.cl + (IBR.up ? YD.hi : YD.lo)) / 2, dy: -26, an: 'l', txt: 'ждём возврат к линии', t: tVz + .3, c: 'y' }] };
};
TVX.tv_setup = () => {
  const tO = at(52, 'отмечаете'), tV = at(52, 'вход'), tS = at(52, 'стоп'), tC = at(52, 'цель'), t2 = at(52, 'дватри');
  const iE = NB + STEPN() + 6, xc = CA('m15', iE).x - SPM / 2, x0 = xc - 4 * SPM, x1 = xc + 16 * SPM;
  const yE = IBR.up ? YD.hi : YD.lo, d = IBR.up ? 110 : -110, yS = yE + d, yT = yE - 2 * d, yT3 = yE - 3 * d;
  snd(tO, 'click', 2); snd(tV, 'click', 0); snd(tS, 'click', 0); snd(tC, 'click', 0);
  return { lab: LAB, img: 'm15', cam: CAMM(T0, shotEnd(SID)),
    els: [curt([[0, xc]], { t: T0 - 5 }), ...DAYL(T0 - 5), { k: 'vl', x: XB, t: T0 - 5, col: 'y', w: 5, dash: 1 },
      BC('пример разметки: вход у линии, стоп по свече, цель 2R', tO, undefined, '#fff'),
      { k: 'box', x0: 14, y0: 418, x1: 96, y1: 462, t: tO, col: 'y', tOut: tV + .3 },
      { k: 'hl', y: yE, x0, x1, t: tV, du: .4, col: 'n', w: 6 }, { k: 'chip', x: x0 - 14, y: yE, dy: -26, an: 'r', txt: 'ВХОД', t: tV + .1, c: 'n' },
      { k: 'zone', x0, x1, y0: yE, y1: [[tS, yE], [tS + .5, yS]], t: tS, col: 'r', a: .3 }, { k: 'chip', x: x1 + 14, y: yS, dy: -26, an: 'l', txt: 'СТОП', t: tS + .3, c: 'r' },
      { k: 'zone', x0, x1, y0: [[tC, yE], [tC + .6, yT]], y1: yE, t: tC, col: 'g', a: .25 }, { k: 'chip', x: x1 + 14, y: yT, dy: -26, an: 'l', txt: 'ЦЕЛЬ 2R', t: tC + .4, c: 'g' },
      { k: 'hl', y: yT3, x0, x1, t: t2, du: .4, col: 'g', w: 4, dash: 1 }, { k: 'chip', x: x1 + 14, y: yT3, dy: -26, an: 'l', txt: '3R', t: t2 + .2, c: 'w' },
      { k: 'cur', keys: [[T0 + .1, 900, 900], [tO - .1, 54, 440], [tV - .1, x0 + 6, yE], [tS, x0 + 6, yS], [tC, x1 - 6, yT], [t2 + .6, x1 + 160, yT + 200]], clicks: [tO, tV], drag: [[tS - .1, tC + .5]] }] };
};
TVX.tv_rec = () => {
  const tL = at(53, 'листаете'), tPk = at(53, 'пока'), tR = at(53, 'результат'), tZ = at(53, 'записываете');
  const iE = NB + STEPN() + 6, xc = CA('m15', iE).x - SPM / 2, x0 = xc - 4 * SPM, x1 = xc + 16 * SPM, n = 5, dt = .35;
  const yE = IBR.up ? YD.hi : YD.lo, d = IBR.up ? 110 : -110, yS = yE + d, yT = yE - 2 * d;
  for (let j = 0; j < n; j++) snd(tL + j * dt, 'tick', -10);
  const cell = (txt, t, c = '#0E1116') => `<td style="padding:14px 20px;border-top:1.5px solid #EEF1F5"><span data-a="${A('up', t, 8, 'outCubic', 12)}" style="display:inline-block;font:800 32px Mont;color:${c}">${txt}</span></td>`;
  [0, .15, .3, .45, .6, .8].forEach(x => KEY(tZ + x));
  const outer = `<div class="abs" style="left:190px;top:760px;width:1100px;background:#fff;border-radius:24px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.45)" data-a="${A('up', tR - .1, 10, 'outCubic', 60)}">
    <table style="width:100%;border-collapse:collapse;font:700 26px Inter;color:#5B6472;text-align:left"><tr style="background:#FFD60A;color:#0E1116">${['ДЕНЬ', 'СТОРОНА', 'ВХОД', 'СТОП', 'ЦЕЛЬ', 'ИТОГ'].map(x => `<th style="padding:14px 20px">${x}</th>`).join('')}</tr>
    <tr>${cell('№ 1', tZ)}${cell(IBR.up ? 'покупка' : 'продажа', tZ + .15)}${cell('✓', tZ + .3, '#15924A')}${cell('✓', tZ + .45, '#15924A')}${cell('2R', tZ + .6)}${cell('+2R или −1R', tZ + .8, '#5B6472')}</tr></table></div>`;
  snd(tR - .1, 'pik', -8);
  return { lab: LAB, img: 'm15', cam: CAMM(T0, shotEnd(SID)), outer,
    els: [curt(stepKeys(iE, tL, n, dt), { t: T0 - 5 }), ...DAYL(T0 - 5), { k: 'vl', x: XB, t: T0 - 5, col: 'y', w: 5, dash: 1 },
      { k: 'hl', y: yE, x0, x1, t: T0 - 5, col: 'n', w: 6 }, { k: 'zone', x0, x1, y0: yE, y1: yS, t: T0 - 5, col: 'r', a: .3 }, { k: 'zone', x0, x1, y0: yT, y1: yE, t: T0 - 5, col: 'g', a: .25 },
      { k: 'chip', x: x1 + 14, y: yT, dy: -26, an: 'l', txt: 'ЦЕЛЬ?', t: tPk, c: 'g' }, { k: 'chip', x: x1 + 14, y: yS, dy: -26, an: 'l', txt: 'СТОП?', t: tPk + .25, c: 'r' },
      { k: 'cur', keys: [[T0 + .1, xc + 6, 1300], ...[...Array(n)].map((_, j) => [tL + j * dt + .16, CA('m15', iE + j + 1).x - SPM / 2 + 6, 1300]), [tR, 1500, 1500]], drag: [[tL - .05, tL + n * dt]] }] };
};
TVX.tv_today = () => {
  const tK = at(57, 'каждый'), tG = at(57, 'графике'), tO = at(57, 'отмечаете'), tNa = at(57, 'настоящие'), tZ = at(57, 'записываете'), tZk = at(57, 'закончилось');
  const B = CA('m15', IBR.i), L = CA('m15', NM);
  const cell = (txt, t, c = '#0E1116', hl) => `<td style="padding:12px 18px;border-top:1.5px solid #EEF1F5;position:relative">${hl ? `<div class="abs" style="inset:0;background:#FFF6CC" ${K({ op: [[0, 0], [tZk - .05, 0], [tZk + .2, 1]] })}></div>` : ''}<span data-a="${A('up', t, 8, 'outCubic', 12)}" style="position:relative;display:inline-block;font:800 30px Mont;color:${c}">${txt}</span></td>`;
  const rows = [['19.12', `${IBR.up ? 'вверх' : 'вниз'} ✓`, 'ждём', '—', '—'], ['20.12', '', '', '', ''], ['21.12', '', '', '', '']];
  const outer = `<div class="abs" style="left:300px;top:690px;width:1320px;background:#fff;border-radius:24px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.45)" data-a="${A('up', tZ - .1, 10, 'outCubic', 60)}">
    <table style="width:100%;border-collapse:collapse;font:700 26px Inter;color:#5B6472;text-align:left"><tr style="background:#FFD60A;color:#0E1116">${['ДЕНЬ', 'ПРОБОЙ 15М', 'РЕТЕСТ 5М', 'СВЕЧА', 'ЧЕМ ЗАКОНЧИЛОСЬ'].map(x => `<th style="padding:12px 18px">${x}</th>`).join('')}</tr>
    ${rows.map((r, i) => `<tr>${r.map((x, j) => cell(x || '&nbsp;', tZ + .1 + i * .12 + j * .08, j === 1 && i === 0 ? '#15924A' : '#0E1116', j === 4)).join('')}</tr>`).join('')}</table></div>`;
  [0, .2, .4, .6].forEach(x => KEY(tZ + .1 + x)); snd(tZk, 'click', 0);
  return { lab: LAB, img: 'm15', cam: [[T0, 1.25, 1964, 960], [tZ - .2, 1.27, 1964, 960, 'lin'], [tZ + .4, 1.25, 1964, 1060], [shotEnd(SID), 1.26, 1964, 1060, 'lin']], outer,
    els: [{ k: 'vl', x: XB, t: T0 + .1, col: 'y', w: 5, dash: 1 }, { k: 'chip', x: XB + 16, y: 420, an: 'l', txt: 'СЕГОДНЯ', t: tK, c: 'y' },
      ...DAYL(tG - .1, .5), { k: 'chip', x: 770, y: YD.hi, dy: -66, an: 'l', txt: 'вчерашний диапазон', t: tG + .2, c: 'w' },
      BL('каждый день — по этому графику', tK, tZ - .2, '#fff'),
      { k: 'box', x0: B.x - 15, y0: B.hi - 12, x1: B.x + 15, y1: B.lo + 12, t: tNa, col: 'g' }, { k: 'chip', x: B.x + 30, y: B.cl, dy: 30, an: 'l', txt: 'пробой ✓ — дальше ждём ретест', t: tNa + .2, c: 'g' },
      { k: 'cur', keys: [[tO - .4, 2600, 1300], [tNa - .05, B.x + 20, B.cl], [tZ - .2, 1800, 1500]], clicks: [tNa] }] };
};

function buildTVX(root) {
  const sp = TVX[SID](); window._tvx = sp;
  for (const e of sp.els) {
    if (e.t === undefined || e.t < T0 - .05 || e.snd === false) continue;
    if (e.k === 'ring') CIRC(e.t); else if (e.k === 'chip') { snd(e.t, 'click', -3); if (e.coin) COIN(e.t); } else if (e.k === 'zone' || e.k === 'hl' || e.k === 'box' || e.k === 'vl') snd(e.t, 'pik', -10);
    else if (e.k === 'fix' && e.t > T0 + .05) snd(e.t, 'click', -4);
    if (e.k === 'cur') (e.clicks || []).forEach(t => snd(t, 'click', 2));
  }
  const enter = ['tv_open'].includes(SID) ? `data-a="${A('up', T0 + .01, 8, 'outCubic', 50)}"` : '';
  if (SID === 'tv_open') snd(T0 + .02, 'pik', -10);
  root.innerHTML = `<div class="bg"></div><div class="cam" ${drift(T0, shotEnd(SID), 1.008)}>
    <div style="position:absolute;inset:0"><div class="tvw" ${enter}><div class="top" style="position:relative"><i></i><i></i><i></i><span>${sp.lab}</span></div>
      <div class="tvv" style="background:#000"><div class="tvx"><img id="im0" src="${IMG[sp.img]}"></div><svg id="ov" class="abs" style="left:0;top:0;overflow:visible" width="1600" height="858"></svg><div id="hov" class="abs" style="inset:0"></div></div></div></div></div>${sp.outer || ''}`;
}
const FIBL = [0, .5, .618, .786, 1];
const FIBC = { '0': '#9AA4B2', '0.5': '#B9C3D2', '0.618': '#2FE6CB', '0.786': '#5B8CFF', '1': '#9AA4B2' };
function postTVX(root) {
  const t = T0 + G.F / 30, sp = window._tvx;
  const ck = i => sp.cam.map(c => [c[0], c[i], c[4]]);
  const z = kv(ck(1), t), k = TVK0 * z;
  let cx = kv(ck(2), t), cy = kv(ck(3), t);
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
    } else if (e.k === 'curtain') {
      // «шторка»: правая часть графика закрыта — дальше не смотрим (стиль A поверх записи)
      const xc = X(yv(e.x)), w = Math.max(0, 1600 - xc);
      s += `<g opacity="${al}"><rect x="${xc}" y="0" width="${w}" height="858" fill="#0B0C0E" fill-opacity=".95"/><rect x="${xc}" y="0" width="${w}" height="858" fill="url(#hatch)" opacity=".5"/>
        <line x1="${xc}" x2="${xc}" y1="0" y2="858" stroke="#FFD60A" stroke-width="5" stroke-dasharray="16 10"/></g>`;
      const pu = e.pulse ? 1 + .1 * Math.sin(cl01((t - e.pulse) / .6) * Math.PI) : 1, ly = e.ly ?? 560;
      if (w > 380) h += `<div style="position:absolute;left:${xc}px;width:${w}px;top:${ly}px;text-align:center;opacity:${al}"><div style="display:inline-flex;flex-direction:column;align-items:center;gap:12px;transform:scale(${pu})">
        <svg width="76" height="56" viewBox="0 0 76 56"><path d="M4 28 C16 8 60 8 72 28 C60 48 16 48 4 28 Z" fill="none" stroke="#FFD60A" stroke-width="5"/><circle cx="38" cy="28" r="10" fill="#FFD60A"/><path d="M10 50 L66 6" stroke="#FFD60A" stroke-width="6" stroke-linecap="round"/></svg>
        <span style="font:900 32px Mont;color:#FFD60A;letter-spacing:.04em;white-space:nowrap">ДАЛЬШЕ НЕ СМОТРИМ</span></div></div>`;
    } else if (e.k === 'vl') {
      const g = E(a0, e.du ?? .4), y0 = Y(e.y0 ?? 150), y1 = y0 + (Y(e.y1 ?? 1720) - y0) * g;
      s += `<line x1="${X(e.x)}" x2="${X(e.x)}" y1="${y0}" y2="${y1}" stroke="${c}" stroke-width="${e.w || 4}" ${e.dash ? 'stroke-dasharray="14 10"' : ''} opacity="${al}"/>`;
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
      for (const [d0, d1] of (e.drag || [])) if (t >= d0 && t <= d1) press = .86;
      for (const tc of (e.clicks || [])) { const d = t - tc; if (d > -0.08 && d < .12) press = .86; if (d >= 0 && d < .45) rip += `<circle cx="${X(px)}" cy="${Y(py)}" r="${10 + d * 90}" fill="none" stroke="#FFD60A" stroke-width="4" opacity="${1 - d / .45}"/>`; }
      s += rip;
      h += `<svg style="position:absolute;left:${X(px) - 4}px;top:${Y(py) - 3}px;opacity:${ca};transform:scale(${press});transform-origin:4px 3px;filter:drop-shadow(0 4px 8px rgba(0,0,0,.6))" width="44" height="58" viewBox="0 0 44 58"><path d="M4 3 L4 46 L15 36 L23 54 L31 50 L23 33 L38 33 Z" fill="#fff" stroke="#0E1116" stroke-width="3" stroke-linejoin="round"/></svg>`;
    }
  }
  root.querySelector('#ov').innerHTML = `<defs><pattern id="hatch" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="9" height="22" fill="#1A1E25"/></pattern></defs>` + s0 + s; root.querySelector('#hov').innerHTML = h;
  if (sp.post) sp.post(root, t);
}

/* ================= ЗАПУСК ================= */
const B = { stack: buildStack, ladder: buildLadder, day: buildDay, stops: buildStops, three: buildThree, m15: buildM15, fake: buildFake, close: buildClose, ex: buildEx,
  retest: buildRetest, four: buildFour, hammer: buildHammer, star: buildStar, bull: buildBull, bear: buildBear, rr: buildRR, card: buildCard, coins: buildCoins,
  final: buildFinal, endcard: buildEnd, zast: buildZast, tvx: buildTVX };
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
