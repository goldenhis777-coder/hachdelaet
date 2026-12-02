"""Живой TradingView ПО СЦЕНАРИЮ: курсор работает с настоящим графиком в точках «дата + цена» (рекорд, дно, уровень),
а не наугад. Как у КриптоБоша: двигает график, ставит уровни, замеряет % линейкой, рисует путь цены в пустое место справа.

    python3 pipeline/tv_scene.py            # все jobs/tv_scene/*.json, у которых ещё нет <id>.json (в GitHub Actions: tv_scene.yml)

job: {"out_dir": "samples/tv_scene/<ep>", "items": [{
   "id": "l02_ath", "symbol": "KRAKEN:XBTUSD", "interval": "D", "range": "12M", "log": false,
   "view": {"from": "2025-09-15", "to": "last", "left": 0.05, "right": 0.90, "lo": null, "hi": null},   # подгонка до записи
   "steps": [{"do": "hold", "sec": 0.6},
             {"do": "drift", "dx": 60},                                   # лёгкое «живое» движение графика рукой
             {"do": "point", "at": ["2025-10-06", "high"], "sec": 0.7},   # курсор к свече/цене (крестик TradingView)
             {"do": "measure", "a": ["2025-10-06", "high"], "b": ["2026-11-21", "low"]},   # линейка: %, бары, дни
             {"do": "hline", "price": 55000}, {"do": "vline", "at": "2026-10-29"},
             {"do": "trend", "a": ["last", "close"], "b": ["+10", 64500]},  # "+N" — N баров вправо от последнего
             {"do": "pan", "to": "2025-10-06", "x": 0.45, "sec": 1.6},     # протащить график, чтобы дата встала в x
             {"do": "zoom", "ticks": -3}]}]}
Цена: число, или "high"/"low"/"open"/"close" свечи этой даты. Дата: "YYYY-MM-DD[ HH:MM]" (UTC), "last", "+N".
Связь дата/цена ↔ пиксель: свечи на снимке сопоставляются с данными Kraken (API) — тот же инструмент KRAKEN:XBTUSD.
На выходе: <id>.mp4 (30 к/с) и <id>.json (курсор по кадрам; шаги с кадрами начала/конца — для подгонки под голос)."""
import datetime as D, glob, http.server, json, math, os, shutil, subprocess, sys, threading, time, urllib.request
from functools import partial
import numpy as np
from PIL import Image

FPS = 30; S = 2; VIEW = {"width": 1600, "height": 932}
WIDGET = """<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;height:100%;background:#000}</style></head><body>
<div class="tradingview-widget-container" style="height:100%;width:100%">
 <div class="tradingview-widget-container__widget" style="height:calc(100% - 32px);width:100%"></div>
 <div class="tradingview-widget-copyright"><a href="https://www.tradingview.com/" rel="noopener nofollow" target="_blank"><span class="blue-text">Track all markets on TradingView</span></a></div>
 <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>CFG</script>
</div></body></html>"""
TF = {"1": 60, "5": 300, "15": 900, "60": 3600, "240": 14400, "D": 86400, "M": None}
KR = {"1": 1, "5": 5, "15": 15, "60": 60, "240": 240, "D": 1440, "M": 10080}   # минутки Kraken: 720 последних свечей (5m ≈ 60 ч)
PAIR = {"XBTUSD": "XBTUSD", "BTCUSD": "XBTUSD", "DOGEUSD": "XDGUSD"}          # символ TradingView → пара Kraken (иначе как есть)


def pair_of(it): return it.get("pair") or PAIR.get(it.get("symbol", "KRAKEN:XBTUSD").split(":")[-1], it.get("symbol", "KRAKEN:XBTUSD").split(":")[-1])      # недели Kraken (с четверга) ≠ недели TradingView — берём D или M


# ---------------- данные Kraken ----------------
def kraken(interval, pair="XBTUSD"):
    url = f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval={KR[interval]}"
    for k in range(4):
        try:
            d = json.load(urllib.request.urlopen(url, timeout=30))
            rows = list(d["result"].values())[0]; break
        except Exception as e:
            print("kraken retry", e); time.sleep(3 + 3 * k)
    rows = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in rows]
    if interval == "M":                                   # месяцы из недель (границы — по дате начала недели)
        m = {}
        for t, o, h, l, c in rows:
            dt = D.datetime.fromtimestamp(t, D.UTC); k = (dt.year, dt.month)
            if k not in m: m[k] = [int(D.datetime(dt.year, dt.month, 1, tzinfo=D.UTC).timestamp()), o, h, l, c]
            else: m[k][2] = max(m[k][2], h); m[k][3] = min(m[k][3], l); m[k][4] = c
        rows = [tuple(v) for _, v in sorted(m.items())]
    return rows


def ts_of(s):
    s = s.strip(); fmt = "%Y-%m-%d %H:%M" if " " in s else "%Y-%m-%d"
    return int(D.datetime.strptime(s, fmt).replace(tzinfo=D.UTC).timestamp())


# ---------------- запись кадров ----------------
def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


class Rec:
    def __init__(self, page, clip, d):
        self.p, self.clip, self.d = page, clip, d; self.n = 0; self.cur = []; self.down = False; self.log = []
        self.pos = (clip["x"] + clip["width"] * 0.7, clip["y"] + clip["height"] * 0.45)
        os.makedirs(d, exist_ok=True); self.p.mouse.move(*self.pos)

    def shot(self, path):
        if path.endswith(".png"): self.p.screenshot(path=path, clip=self.clip, type="png")      # для анализа — без артефактов JPEG
        else: self.p.screenshot(path=path, clip=self.clip, type="jpeg", quality=92)

    def snap(self, wait=0):
        if wait: self.p.wait_for_timeout(wait)
        f = os.path.join(self.d, f"f_{self.n:05d}.jpg"); self.shot(f)
        self.cur.append([round(self.pos[0] - self.clip["x"], 1), round(self.pos[1] - self.clip["y"], 1), int(self.down)]); self.n += 1; return f

    def hold(self, sec):
        f = self.snap(80)
        for _ in range(max(0, int(sec * FPS) - 1)):
            shutil.copy(f, os.path.join(self.d, f"f_{self.n:05d}.jpg")); self.cur.append(self.cur[-1]); self.n += 1

    def move(self, to, sec, wait=0):
        x0, y0 = self.pos; k = max(1, int(sec * FPS))
        for i in range(1, k + 1):
            u = ease(i / k); self.pos = (x0 + (to[0] - x0) * u, y0 + (to[1] - y0) * u); self.p.mouse.move(*self.pos); self.snap(wait)

    def drag(self, to, sec):
        self.p.mouse.down(); self.down = True; self.move(to, sec, wait=12); self.p.mouse.up(); self.down = False

    def click(self, mods=None):
        if mods: self.p.keyboard.down(mods)
        self.p.mouse.down(); self.down = True; self.snap(30); self.p.mouse.up(); self.down = False
        if mods: self.p.keyboard.up(mods)
        self.snap(40)


# ---------------- снимок → свечи → связь с данными ----------------
def candles(png):
    a = np.asarray(Image.open(png).convert("RGB")).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    col = ((g > r + 40) & (g > 100) & (b > 60) & (b < g)) | ((r > g + 120) & (r > 150) & (b < 140) & (b > g - 40))
    H, W = col.shape
    col[: 70 * S] = False; col[H - 40 * S:] = False; col[:, W - 105 * S:] = False; col[:, : 60 * S] = False   # шкала цены (с копейками) и панель слева
    cov = col.mean(1)                                      # пунктир текущей цены — тонкая полоса через весь график (тела свечей — толстые)
    near = np.maximum(np.roll(cov, 4), np.roll(cov, -4))
    for y in np.where((cov > 0.25) & (cov > 3 * near + 0.05))[0]: col[max(0, y - 1): y + 2] = False
    on = col.any(0); xs = np.where(on)[0]
    if len(xs) < 10: return None
    runs, s0 = [], xs[0]
    for p, q in zip(xs[:-1], xs[1:]):
        if q != p + 1: runs.append((s0, p)); s0 = q
    runs.append((s0, xs[-1]))
    wid = np.median([b - a + 1 for a, b in runs]); out = []
    for a_, b_ in runs:                                    # слипшиеся свечи — поделить поровну
        k = max(1, int(round((b_ - a_ + 1) / max(wid, 1))))
        for j in range(k):
            x0 = a_ + (b_ - a_ + 1) * j / k; x1 = a_ + (b_ - a_ + 1) * (j + 1) / k - 1
            sub = col[:, int(x0): int(x1) + 1]; ys = np.where(sub.any(1))[0]
            out.append(((x0 + x1) / 2, ys.min(), ys.max()))
    if len(out) > 3:                                       # свеча, разрезанная линией курсора/сетки, — склеить обратно
        sp = np.median(np.diff([c[0] for c in out])); merged = [out[0]]
        for c in out[1:]:
            p = merged[-1]
            if c[0] - p[0] < 0.5 * sp: merged[-1] = ((p[0] + c[0]) / 2, min(p[1], c[1]), max(p[2], c[2]))
            else: merged.append(c)
        out = merged
    return {"c": out, "W": W, "H": H}


def fit_map(an, rows, log=False):
    """Сопоставить видимые свечи с рядами данных: сдвиг o, где верх/низ свечей ложатся на high/low линейно."""
    C = an["c"]; cx = np.array([c[0] for c in C]); dd = np.diff(cx); sp = np.median(dd)
    idx = np.concatenate([[0], np.cumsum(np.maximum(1, np.round(dd / sp)))]).astype(int)   # шаг по соседям (без накопления ошибки)
    yt = np.array([c[1] for c in C], float); yb = np.array([c[2] for c in C], float)
    hi = np.array([r[2] for r in rows]); lo = np.array([r[3] for r in rows])
    f = np.log if log else (lambda v: v)
    best = None; n = idx[-1] + 1
    for o in range(-n // 4, len(rows) - n + n // 4 + 1):  # допускаем свечи левее/правее наших данных (частичное перекрытие)
        ok = (o + idx >= 0) & (o + idx < len(rows))
        if ok.mean() < 0.75: continue
        ii = (o + idx)[ok]; Y = np.concatenate([yt[ok], yb[ok]])
        P = np.concatenate([f(hi[ii]), f(lo[ii])])
        A = np.vstack([P, np.ones_like(P)]).T; (a, b), *_ = np.linalg.lstsq(A, Y, rcond=None)
        if a >= 0: continue                                # цена вверх — y вниз
        med = float(np.median(np.abs(A @ [a, b] - Y)))   # устойчиво к выбросам (фитили, подписи, крестик)
        if best is None or med < best[0]: best = (med, o, a, b, A, Y)
    if best is None: return None
    med, o, a, b, A, Y = best
    for _ in range(2):                                     # уточнить по «хорошим» свечам
        e = np.abs(A @ [a, b] - Y); keep = e < max(4.0, 2.5 * np.median(e))
        (a, b), *_ = np.linalg.lstsq(A[keep], Y[keep], rcond=None)
    e = np.abs(A @ [a, b] - Y); res = float(np.median(e)); inl = float((e < 6).mean())
    if inl < 0.6: res = max(res, 99.0)
    A = np.vstack([idx, np.ones_like(idx)]).T; (k, x0), *_ = np.linalg.lstsq(A, cx, rcond=None)
    return {"res": float(res), "o": int(o), "a": float(a), "b": float(b), "k": float(k), "x0": float(x0), "log": log,
            "n": int(idx[-1] + 1), "W": an["W"], "H": an["H"]}


class Map:
    def __init__(self, m, rows, clip, tf_sec):
        self.m, self.rows, self.clip, self.tf = m, rows, clip, tf_sec
        self.ts = [r[0] for r in rows]

    def row_index(self, d):
        if d == "last": return len(self.rows) - 1
        if isinstance(d, str) and d.startswith("+"): return len(self.rows) - 1 + int(d[1:])
        t = ts_of(d); i = int(np.searchsorted(self.ts, t, side="right") - 1)
        return max(0, i)

    def x(self, d):                                        # css-пиксель страницы
        i = self.row_index(d) - self.m["o"]; return self.clip["x"] + (self.m["x0"] + self.m["k"] * i) / S

    def price(self, d, p):
        if isinstance(p, (int, float)): return float(p)
        i = min(self.row_index(d), len(self.rows) - 1); r = self.rows[i]
        return {"open": r[1], "high": r[2], "low": r[3], "close": r[4]}[p]

    def y(self, p):
        v = math.log(p) if self.m["log"] else p; return self.clip["y"] + (self.m["a"] * v + self.m["b"]) / S

    def pt(self, at): return (self.x(at[0]), self.y(self.price(at[0], at[1])))


def analyze(R, rows, log, tf_sec, tag):
    p = f"/tmp/tvscene_{tag}.png"
    R.p.mouse.move(R.clip["x"] + R.clip["width"] * 0.5, R.clip["y"] + R.clip["height"] + 14)   # курсор с графика — без перекрестия
    R.p.wait_for_timeout(150); R.shot(p); R.p.mouse.move(*R.pos); an = candles(p)
    if not an: R.log.append({"map_fail": "нет свечей"}); return None
    m = fit_map(an, rows, log)
    if not m or m["res"] > 4:
        R.log.append({"map_fail": m and round(m["res"], 2), "candles": len(an["c"]), "rows": len(rows)}); return None
    return Map(m, rows, R.clip, tf_sec)


# ---------------- подгонка вида (до записи) ----------------
def fit_view(R, page, rows, it):
    v = it.get("view") or {}; log = it.get("log", False); tf = TF.get(it.get("interval", "D"))
    W = R.clip["width"]; H = R.clip["height"]; L = v.get("left", 0.05); Rt = v.get("right", 0.90)
    chart_mid = (R.clip["x"] + W * 0.5, R.clip["y"] + H * 0.5)
    M = None; good = None; fails = 0; last_zoom = 0; locked = False
    for it_ in range(36):
        M = analyze(R, rows, log, tf, "fit")
        dbg = {"fit": it_}
        if M: dbg.update(res=round(M.m["res"], 2), bars=M.m["n"], o=M.m["o"])
        R.log.append(dbg)
        if it_ < 2 or not M: Image.open("/tmp/tvscene_fit.png").convert("RGB").save(os.path.join(R.d, f"dbg_{it_:02d}.jpg"), quality=90)
        if not M:                                          # не сопоставилось: откатить последний зум (или приблизить)
            fails += 1; page.mouse.move(R.clip["x"] + W * 0.8, R.clip["y"] + H * 0.5)
            if last_zoom: page.mouse.wheel(0, -last_zoom); last_zoom = 0; locked = True
            else: page.mouse.wheel(0, -120 if fails <= 4 else 120)
            page.wait_for_timeout(500); continue
        good = M
        xa, xb = M.x(v.get("from", "last")), M.x(v.get("to", "last"))
        wa, wb = R.clip["x"] + W * L, R.clip["x"] + W * Rt
        ratio = (xb - xa) / (wb - wa)
        if abs(ratio - 1) > 0.10 and not locked:
            # колесо: вниз (+) — отдалить. Шаг по логарифму отношения, у правого края области
            ticks = max(-5, min(5, round(math.log(ratio) / math.log(1.18))))
            if ticks == 0: ticks = 1 if ratio > 1 else -1
            page.mouse.move(R.clip["x"] + W * 0.8, R.clip["y"] + H * 0.5)
            for _ in range(abs(ticks)): page.mouse.wheel(0, 100 if ticks > 0 else -100); page.wait_for_timeout(120)
            last_zoom = 100 * ticks; page.wait_for_timeout(400); continue
        last_zoom = 0
        dx = wb - xb
        if abs(dx) > 3:                                    # далеко (дни назад) — несколько протяжек подряд, потом снова сверка
            sx, sy = R.clip["x"] + W * (0.2 if dx > 0 else 0.8), R.clip["y"] + H * 0.55
            nd = min(12, max(1, math.ceil(abs(dx) / (W * 0.55)))); step = dx / nd
            for _ in range(nd):
                page.mouse.move(sx, sy); page.mouse.down()
                for i in range(1, 11): page.mouse.move(sx + step * i / 10, sy, steps=1); page.wait_for_timeout(15)
                page.mouse.up(); page.wait_for_timeout(250)
            page.wait_for_timeout(600 if nd > 1 else 300); continue
        break
    # вертикальный запас: нужные цены внутри кадра (тянем шкалу цены)
    lo, hi = v.get("lo"), v.get("hi")
    for _ in range(12):
        if not (lo or hi) or not M: break
        M = analyze(R, rows, log, tf, "fitv") or M
        top, bot = R.clip["y"] + H * 0.10, R.clip["y"] + H * 0.86
        need = []
        if hi and M.y(hi) < top: need.append("out")
        if lo and M.y(lo) > bot: need.append("out")
        if not need: break
        ax = R.clip["x"] + W - 30; ay = R.clip["y"] + H * 0.5
        page.mouse.move(ax, ay); page.mouse.down(); page.mouse.move(ax, ay + 60, steps=8); page.mouse.up(); page.wait_for_timeout(400)
    M = analyze(R, rows, log, tf, "fit2") or M or good
    if M: R.log.append({"view": {"res": round(M.m["res"], 2), "o": M.m["o"], "bars": M.m["n"], "x_from": round(M.x(v.get('from', 'last')), 1),
                                 "x_to": round(M.x(v.get('to', 'last')), 1)}})
    return M


def tool_button(fr, names):
    for n in names:
        b = fr.query_selector(f'[data-name="{n}"]')
        if b and b.bounding_box(): return b
    return None


def blue_rows(png, y_css, tol=6):
    a = np.asarray(Image.open(png).convert("RGB")).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (b > 180) & (r < 110) & (g > 60) & (g < 170); y = int(y_css * S)
    band = m[max(0, y - tol * S): y + tol * S]; return band.mean(1).max() if band.size else 0


def handles_y(a, xe, ye):
    """Ручки рамки позиции на левом крае: кружки с синей обводкой ниже/выше входа → (y_верхней, y_нижней) в px снимка или None."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; H_, W_ = r.shape
    blue = (b > 180) & (r < 110) & (g > 60) & (g < 170)
    col = blue[:, max(0, xe - 3 * S): xe + 3 * S + 1].any(1); ys = np.where(col)[0]
    if not len(ys): return None
    runs = {y: int(blue[y, max(0, xe - 40 * S): xe + 40 * S].sum()) for y in ys}
    cl, cur = [], [ys[0]]
    for y in ys[1:]:
        if y - cur[-1] > 12 * S: cl.append(cur); cur = [y]
        else: cur.append(y)
    cl.append(cur)
    cent = []
    for c in cl:
        short = [y for y in c if runs[y] <= 60 * S]               # строки длинных линий (уровни) не считаем
        if short and c[-1] - c[0] >= 4 * S: cent.append(sum(short) / len(short))
    if len(cent) < 3: return None
    ent = min(cent, key=lambda y: abs(y - ye))
    up = [y for y in cent if y < ent - 6 * S]; dn = [y for y in cent if y > ent + 6 * S]
    if not up or not dn: return None
    return max(up), min(dn)


def position_box(R, e, sym=False, side="long"):
    """Рамка «позиции» на снимке: зелёная зона (тейк) над входом, красная (стоп) под ним — от x входа вправо.
    → (y_верх_зелёной, y_низ_красной, x_правого_края) в css-пикселях страницы или None."""
    p = "/tmp/tvscene_pos.png"; R.p.wait_for_timeout(120); R.shot(p)
    a = np.asarray(Image.open(p).convert("RGB")).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = (g - r > 14) & (b - r > 8) & (g < 140); red = (r - g > 18) & (r - b > 6) & (r < 170)
    if side == "short": green, red = red, green                 # шорт: сверху стоп (красная), снизу тейк (зелёная)
    lit = r + g + b > 70                                        # не фон: свечи под рамкой, подписи, пунктир — не край (для каждой зоны своё)
    skip_u, skip_d = lit & ~green, lit & ~red
    xe = int((e[0] - R.clip["x"]) * S); ye = int((e[1] - R.clip["y"]) * S); H, W = g.shape
    if not (0 <= xe < W - 80 * S and 12 * S <= ye < H - 12 * S): return None
    R.npos = getattr(R, "npos", 0) + 1
    Image.fromarray(a.astype(np.uint8)).save(os.path.join(R.d, f"dbg_pos{getattr(R, 'npos', 0)}.jpg"), quality=85)
    tops, bots, rights = [], [], []
    for dx in range(6 * S, 90 * S, 4 * S):
        x = xe + dx
        if x >= W - 70 * S: break
        col_g, col_r, col_su, col_sd = green[:, x], red[:, x], skip_u[:, x], skip_d[:, x]
        y = ye - 3 * S; miss = 0; top = None
        while y > 0 and miss < 6 * S:
            if col_g[y]: top = y; miss = 0
            elif not col_su[y]: miss += 1
            y -= 1
        y = ye + 3 * S; miss = 0; bot = None            # под линией входа — подпись «Откр. поз…» (~30 px): начать с первой красной точки
        while y < min(H - 1, ye + 45 * S) and not col_r[y]: y += 1
        while y < H - 1 and miss < 6 * S:
            if col_r[y]: bot = y; miss = 0
            elif not col_sd[y]: miss += 1
            y += 1
        if top is not None: tops.append(top)
        if bot is not None: bots.append(bot)
    hv = handles_y(a, xe, ye)                                  # ручки рамки на левом крае (синие кружки) — надёжнее заливки под подписями
    if hv: tops, bots = [hv[0]] * 4, [hv[1]] * 4
    if len(tops) < 4 or len(bots) < 4: return None
    top, bot = float(np.median(tops)), float(np.median(bots))
    if sym and bot - ye < 0.6 * (ye - top): bot = ye + (ye - top)   # только новая рамка (1:1 по умолчанию) — если низ «съела» подпись
    ym_g = int((top + ye) / 2)                             # середина зелёной зоны: там подписей нет (они у краёв и под входом)
    row_g = green[ym_g - 2 * S: ym_g + 2 * S].any(0); row_s = skip_u[ym_g - 2 * S: ym_g + 2 * S].any(0)
    right, gap = None, 0                                   # правый край — конец сплошной полосы от входа (дырки до 6 px; свечи — не дырка)
    for x in range(xe + 2 * S, W - 70 * S):
        if row_g[x]: right, gap = x, 0
        elif row_s[x]: continue
        else:
            gap += 1
            if gap > 6 * S and right is not None: break
            if gap > 20 * S: break
    if right is None:                                      # верхнюю зону закрыла подпись — правый край по нижней зоне
        ym_r = int((bot + ye) / 2); row_r = red[ym_r - 2 * S: ym_r + 2 * S].any(0); row_s2 = skip_d[ym_r - 2 * S: ym_r + 2 * S].any(0); gap = 0
        for x in range(xe + 2 * S, W - 70 * S):
            if row_r[x]: right, gap = x, 0
            elif row_s2[x]: continue
            else:
                gap += 1
                if gap > 6 * S and right is not None: break
                if gap > 20 * S: break
    if right is None: return None
    return (top / S + R.clip["y"], bot / S + R.clip["y"], right / S + R.clip["x"])


# ---------------- шаги сценария ----------------
def run_steps(R, page, fr, rows, it, M):
    log = it.get("log", False); tf = TF.get(it.get("interval", "D")); W = R.clip["width"]; H = R.clip["height"]
    for si, st in enumerate(it.get("steps", [])):
        f0 = R.n; do = st["do"]; info = {"i": si, "do": do}
        try:
            if do == "hold": R.hold(st.get("sec", 0.5))
            elif do == "point":
                R.move(M.pt(st["at"]), st.get("sec", 0.7)); R.hold(st.get("hold", 0.2))
            elif do == "drift":
                sx, sy = R.clip["x"] + W * 0.55, R.clip["y"] + H * 0.55
                R.move((sx, sy), 0.4); R.drag((sx + st.get("dx", 60), sy + st.get("dy", 0)), st.get("sec", 1.0)); R.hold(0.15)
                if M: M = analyze(R, rows, log, tf, "drift") or M
            elif do == "pan":                                  # протащить (за 1–3 движения руки), пока дата не встанет в x
                for k in range(3):
                    want = R.clip["x"] + W * st.get("x", 0.5); dx = want - M.x(st["to"])
                    if abs(dx) < 15: break
                    step = max(-W * 0.8, min(W * 0.8, dx))
                    sx = R.clip["x"] + (W * 0.1 if step > 0 else W * 0.9); sy = R.clip["y"] + H * st.get("y", 0.55)   # y — мимо рисунков (рамка позиции тащится вместо графика)
                    R.move((sx, sy), 0.4); R.drag((sx + step, sy), st.get("sec", 1.5) * abs(step) / (W * 0.8) + 0.4); R.hold(0.15)
                    M = analyze(R, rows, log, tf, "pan") or M
                info["x_after"] = round(M.x(st["to"]), 1)
            elif do == "zoom":
                R.move((R.clip["x"] + W * 0.75, R.clip["y"] + H * 0.5), 0.3)
                for _ in range(abs(st.get("ticks", -2))):
                    page.mouse.wheel(0, -100 if st.get("ticks", -2) < 0 else 100); R.snap(60); R.snap(40)
                R.hold(0.3)
                if M: M = analyze(R, rows, log, tf, "zoom") or M
            elif do == "measure":
                a, b = M.pt(st["a"]), M.pt(st["b"]); info["a"], info["b"] = a, b
                btn = tool_button(fr, ["measure", "Measure", "linetool-measure"])
                R.move(a, st.get("sec_a", 0.7))
                if btn:
                    bb = btn.bounding_box(); R.move((bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2), 0.5); R.click(); R.move(a, 0.6); R.click()
                    info["via"] = "button"
                else:
                    R.click(mods="Shift"); info["via"] = "shift"
                R.move(b, st.get("sec", 1.3), wait=8); R.click(); R.hold(st.get("hold", 0.4))
            elif do in ("hline", "vline"):
                if do == "hline":
                    pr = float(st["price"]) if "price" in st else M.price(*st["at"])
                    p = (R.clip["x"] + W * st.get("x", 0.6) if "at" not in st else M.x(st["at"][0]), M.y(pr)); info["price"] = pr
                else: p = (M.x(st["at"]), R.clip["y"] + H * 0.5)
                R.move(p, st.get("sec", 0.6)); R.hold(0.1)
                page.keyboard.press("Alt+KeyH" if do == "hline" else "Alt+KeyV"); R.snap(60); R.snap(60)
                ok = True
                if do == "hline":
                    ok = blue_rows(R.snap(40), p[1] - R.clip["y"]) > 0.5
                    if not ok:                                   # горячая клавиша не сработала → трендовая поперёк
                        btn = tool_button(fr, ["linetool-group-trend-line"])
                        if btn:
                            bb = btn.bounding_box(); R.move((bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2), 0.4); R.click()
                            R.move((R.clip["x"] + W * 0.06, p[1]), 0.5); R.click(); R.move((R.clip["x"] + W * 0.93, p[1]), 0.9, wait=8); R.click()
                            info["via"] = "trend"
                    else: info["via"] = "alt+h"
                R.hold(st.get("hold", 0.3))
            elif do == "trend":
                a, b = M.pt(st["a"]), M.pt(st["b"]); info["a"], info["b"] = a, b
                btn = tool_button(fr, ["linetool-group-trend-line"])
                if btn:
                    bb = btn.bounding_box(); R.move((bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2), 0.5); R.click()
                R.move(a, 0.6); R.click(); R.move(b, st.get("sec", 1.1), wait=8); R.click(); R.hold(0.1)
                page.keyboard.press("Escape"); R.hold(st.get("hold", 0.3))            # снять выделение (плавающая панель)
            elif do == "long":
                e = M.pt(st["entry"]); info["entry"] = e
                btn = tool_button(fr, ["linetool-group-prediction-and-measurement"])
                bb = btn.bounding_box(); R.move((bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2), 0.5); R.click()
                R.move(e, 0.7); R.click(); R.hold(0.2)
            elif do == "position":                             # «Длинная позиция» TradingView: вход в точке, потом тянем тейк, стоп и правый край
                xe, ye = M.x(st["at"]), M.y(float(st["entry"])); yt, ys = M.y(float(st["take"])), M.y(float(st["stop"]))
                side = st.get("side", "long"); want = "Длинная позиция" if side == "long" else "Короткая позиция"
                page.keyboard.press("Escape"); bx = None; info["side"] = side
                grp = '[data-name="linetool-group-prediction-and-measurement"]'
                btn = fr.query_selector(grp + " button")
                if (btn.get_attribute("aria-label") or "") != want:   # в группе другой инструмент — выбрать из списка (стрелка → пункт)
                    ar = fr.query_selector(grp + ' button[class*="arrow"]'); bb = ar.bounding_box()
                    R.move((bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2), 0.5); R.click(); page.wait_for_timeout(500)
                    it = fr.query_selector('[data-name="LineToolRiskRewardLong"]' if side == "long" else '[data-name="LineToolRiskRewardShort"]')
                    bb = it.bounding_box(); R.move((bb["x"] + bb["width"] * 0.3, bb["y"] + bb["height"] / 2), 0.4); R.click(); page.wait_for_timeout(400)
                for att in range(2):                       # кнопка инструмента (сама кнопка, не стрелка группы); проверка isActive
                    for _ in range(3):                     # класс обновляется не сразу: проверять ДО клика (иначе второй клик выключает)
                        btn = fr.query_selector(grp + " button")
                        if "isActive" in (btn.get_attribute("class") or ""): break
                        bb = btn.bounding_box(); R.move((bb["x"] + bb["width"] * 0.4, bb["y"] + bb["height"] / 2), 0.5); R.click()
                        page.wait_for_timeout(400)
                    if "isActive" not in (fr.query_selector(grp + " button").get_attribute("class") or ""):   # не включилась — через список
                        ar = fr.query_selector(grp + ' button[class*="arrow"]'); bb = ar.bounding_box()
                        R.move((bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2), 0.4); R.click(); page.wait_for_timeout(500)
                        it2 = fr.query_selector('[data-name="LineToolRiskRewardLong"]' if side == "long" else '[data-name="LineToolRiskRewardShort"]')
                        if it2:
                            bb = it2.bounding_box(); R.move((bb["x"] + bb["width"] * 0.3, bb["y"] + bb["height"] / 2), 0.4); R.click(); page.wait_for_timeout(400)
                        btn = fr.query_selector(grp + " button")
                    info.setdefault("active", []).append("isActive" in (btn.get_attribute("class") or ""))
                    R.move((xe, ye), st.get("sec", 0.8)); info["fe"] = R.n; R.click(); R.hold(0.25)
                    bx = position_box(R, (xe, ye), sym=True, side=side); info["box0"] = bx; info["tries"] = att + 1
                    if bx: break
                    page.keyboard.press("Escape")
                if bx:                                     # порядок как в речи: стоп, тейк, срок (кадры начала — fs, ft, fr)
                    S_, T_ = (1, 0) if side == "long" else (0, 1)   # ручка стопа: лонг — низ, шорт — верх; тейк — наоборот
                    info["fs"] = R.n; R.move((xe, bx[S_]), 0.45); R.drag((xe, ys), 0.7); R.hold(0.15)
                    bx2 = position_box(R, (xe, ye), side=side) or bx
                    info["ft"] = R.n; R.move((xe, bx2[T_]), 0.45); R.drag((xe, yt), 0.7); R.hold(0.15)
                    if st.get("to") and M.x(st["to"]) < R.clip["x"] + W - 110:   # срок за краем экрана — потянуть позже (position_to после pan)
                        bx3 = position_box(R, (xe, ye), side=side) or bx2
                        info["fr"] = R.n; R.move((bx3[2], ye), 0.45); R.drag((M.x(st["to"]), ye), 0.8); R.hold(0.15)
                    elif st.get("to"): info["to_later"] = True
                    info["box"] = position_box(R, (xe, ye), side=side); info["via"] = "position"
                    page.keyboard.press("Escape"); R.snap(40)            # снять выделение: подписи TradingView с его «Количеством» прячутся
                else:                                          # не нашли рамку — уровни линиями (вход, тейк, стоп)
                    page.keyboard.press("Escape")
                    for pr in (st["entry"], st["take"], st["stop"]):
                        R.move((xe + W * 0.04, M.y(float(pr))), 0.5); R.hold(0.1); page.keyboard.press("Alt+KeyH"); R.snap(60); R.snap(60)
                    info["via"] = "hlines"
                R.hold(st.get("hold", 0.4))
            elif do == "position_to":                          # растянуть рамку позиции вправо до даты: выделить кликом, тянуть правую ручку
                xe, ye = M.x(st["at"]), M.y(float(st["entry"])); bx = position_box(R, (xe, ye)); info["box0"] = bx
                if bx:
                    R.move((xe + 8, (bx[0] + ye) / 2), 0.5); R.click(); R.hold(0.15)
                    bx = position_box(R, (xe, ye)) or bx; info["fr"] = R.n
                    R.move((bx[2] - 1, ye), 0.45); R.drag((min(M.x(st["to"]), R.clip["x"] + W - 110), ye), st.get("sec", 0.9)); R.hold(0.15)
                    info["box"] = position_box(R, (xe, ye)); page.keyboard.press("Escape"); R.snap(40)
                R.hold(st.get("hold", 0.3))
            elif do == "away":
                R.move((R.clip["x"] + W * st.get("x", 0.5), R.clip["y"] + H * st.get("y", 0.25)), st.get("sec", 0.5)); R.hold(st.get("hold", 0.5))
        except Exception as ex:
            info["error"] = f"{type(ex).__name__}: {str(ex)[:200]}"
        info["f0"], info["f1"] = f0, R.n; R.log.append(info)
    return M


LAST_LOG = []


def record(page, it, od, rows):
    global LAST_LOG
    rid = it["id"]; d = os.path.join("/tmp/tvscene", rid); shutil.rmtree(d, ignore_errors=True)
    box = page.query_selector("iframe").bounding_box(); clip = {"x": box["x"], "y": box["y"], "width": box["width"], "height": box["height"]}
    R = Rec(page, clip, d); LAST_LOG = R.log; fr = page.frames[1] if len(page.frames) > 1 else page.main_frame
    R.log.append({"rows": len(rows), "first": rows[0][0] if rows else None, "last": rows[-1][0] if rows else None})
    page.mouse.click(clip["x"] + clip["width"] * 0.5, clip["y"] + clip["height"] * 0.5)      # фокус в график (горячие клавиши)
    if it.get("log"):                                   # логарифмическая шкала (Alt+L); проверить, включилась ли
        page.keyboard.press("Alt+KeyL"); page.wait_for_timeout(900)
        p = "/tmp/tvscene_log.png"; R.shot(p); an = candles(p)
        if an:
            ml, mn = fit_map(an, rows, True), fit_map(an, rows, False)
            it["log"] = bool(ml and (not mn or ml["res"] < mn["res"])); R.log.append({"log": it["log"], "res_log": ml and round(ml["res"], 1), "res_lin": mn and round(mn["res"], 1)})
    M = None if it.get("nomap") else fit_view(R, page, rows, it)
    if not M and not it.get("nomap"): raise RuntimeError("не удалось сопоставить график с данными")
    page.mouse.move(*R.pos); page.wait_for_timeout(300)
    R.hold(0.5)
    run_steps(R, page, fr, rows, it, M)
    R.hold(0.6)
    mp4 = os.path.join(od, rid + ".mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(d, "f_%05d.jpg"), "-c:v", "libx264",
                    "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", mp4], check=True)
    meta = {**it, "fps": FPS, "scale": S, "clip_css": clip, "frames": R.n, "cursor": R.cur, "log": R.log}
    json.dump(meta, open(os.path.join(od, rid + ".json"), "w"), ensure_ascii=False)
    for f in sorted(glob.glob(os.path.join(d, "dbg_pos*.jpg")))[:4]:                      # снимки рамки позиции — для проверки
        im = Image.open(f); im.thumbnail((960, 540)); im.save(os.path.join(od, rid + "_" + os.path.basename(f)), quality=80)
    print(f"::notice::{rid}: {R.n / FPS:.1f} с; " + "; ".join(json.dumps({k: v for k, v in x.items() if k not in ('a', 'b', 'entry')},
                                                                     ensure_ascii=False)[:140] for x in R.log))


def main():
    root = "/tmp/tvw"; os.makedirs(root, exist_ok=True)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8767), partial(http.server.SimpleHTTPRequestHandler, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start(); rc = 0; cache = {}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        for jf in sorted(glob.glob("jobs/tv_scene/*.json")):
            job = json.load(open(jf, encoding="utf-8")); od = job["out_dir"]; os.makedirs(od, exist_ok=True)
            if job.get("done"): continue
            for it in job["items"]:
                if os.path.exists(os.path.join(od, it["id"] + ".json")): continue
                iv = it.get("interval", "D"); pr = pair_of(it)
                ck = (iv if iv in KR else "60", pr)    # без сопоставления (nomap) можно любой интервал TradingView (30…): данные не нужны
                if ck not in cache: cache[ck] = kraken(*ck)
                if (iv, pr) not in cache: cache[(iv, pr)] = cache[ck]
                ctx = br.new_context(viewport=VIEW, device_scale_factor=S, locale="ru-RU", timezone_id="UTC", color_scheme="dark",
                                     user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
                page = ctx.new_page()
                try:
                    cfg = {"autosize": True, "symbol": it.get("symbol", "KRAKEN:XBTUSD"), "interval": iv, "timezone": "Etc/UTC",
                           "theme": "dark", "style": "1", "locale": it.get("locale", "ru"), "allow_symbol_change": False,
                           "hide_side_toolbar": False, "hide_volume": True, "calendar": False, "save_image": False, "withdateranges": False,
                           "support_host": "https://www.tradingview.com"}
                    if it.get("range"): cfg["range"] = it["range"]
                    if it.get("compare"): cfg["compareSymbols"] = [{"symbol": s, "position": "NewPriceScale"} for s in it["compare"]]
                    open(os.path.join(root, it["id"] + ".html"), "w").write(WIDGET.replace("CFG", json.dumps(cfg)))
                    page.goto(f"http://127.0.0.1:8767/{it['id']}.html", wait_until="load", timeout=60000); page.wait_for_timeout(9000)
                    t = time.time(); record(page, it, od, cache[(iv, pr)]); print(f"{it['id']}: запись {time.time() - t:.0f} с")
                except Exception as e:
                    print(f"::warning::{it['id']}: {type(e).__name__}: {str(e)[:400]}"); rc = 1
                    try: page.screenshot(path=os.path.join(od, it["id"] + "_fail.jpg"))
                    except Exception: pass
                    dd = os.path.join("/tmp/tvscene", it["id"])
                    for f in sorted(glob.glob(os.path.join(dd, "dbg_*.jpg")))[:3]: shutil.copy(f, os.path.join(od, it["id"] + "_" + os.path.basename(f)))
                    print("журнал:", json.dumps(getattr(e, "log", None) or LAST_LOG, ensure_ascii=False)[:2500])
                finally: ctx.close()
        br.close()
    srv.shutdown(); return rc


if __name__ == "__main__":
    sys.exit(main())
