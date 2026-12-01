"""График-история для рилса «Дяди Вани» в стиле образца: снизу весь ролик ОДИН график, камера ездит по времени
(наезд/отъезд/переезд со «вжух»), IV кварталы подсвечены полосами, на точках — кружки со звуком «пик», подписи полос — «блуп».

plan.json → "chart":
  series   — "data/ext/cm_btc_price.json" (Coin Metrics, дневная цена) или kraken_*.json
  pins     — [{"date", "price"}] — точные экстремумы дня (Kraken) вместо дневной цены в этот день
  log      — логарифмическая шкала (как у образца)
  source   — подпись источника внизу
  timeline — события по словам озвучки: "at": [реплика] | [реплика, "слово"] | [реплика, "слово", N] | [реплика, +сек]
     {"cam": [от, до], "dur": 0.7}            — камера (со звуком «вжух», кроме "silent": true)
     {"draw": [от, до], "dur": 1.8}           — линия рисуется слева направо
     {"title": "ТЕКСТ", "color": "red"}       — заголовок слева сверху
     {"band": "2025Q4", "color": "red|green|purple", "label": "−203 тыс. BTC", "pos": "top|bottom"} — подсветка квартала
     {"ring": ["дата", цена], "label": "…", "color": "white", "pos": "above|below|left|right", "pulse": true}
     {"clear": true}                          — убрать кружки и подписи (полосы гаснут в фиолетовый)
Ничего не выдумываем: линия — настоящая цена, подписи — цифры из источников (script.md выпуска).
"""
import json, math, datetime as dt
import numpy as np, cv2

BG = (10, 10, 10)
COL = {"red": (232, 58, 44), "green": (46, 204, 113), "white": (245, 245, 245), "gray": (140, 140, 140), "yel": (255, 210, 31),
       "purple": (139, 123, 240), "beige": (240, 224, 196)}
BAND = {"purple": (34, 29, 62), "red": (78, 24, 22), "green": (18, 64, 40)}
PLOT = (40, 905, 1040, 1785)
MON = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]


def ts(s): return dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp()
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def inout(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):
    x = clamp(x); c = 1.70158; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def mix(a, b, k): return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def load_series(path, pins):
    d = json.load(open(path))
    if "data" in d:                                       # Coin Metrics
        pts = {x["time"][:10]: float(x["PriceUSD"]) for x in d["data"] if x.get("PriceUSD")}
    else:                                                 # Kraken rows
        pts = {dt.datetime.fromtimestamp(int(float(r[0])), dt.timezone.utc).strftime("%Y-%m-%d"): float(r[4]) for r in d["rows"]}
    for p in pins or []: pts[p["date"]] = float(p["price"])
    out = sorted((ts(k) + 43200, v) for k, v in pts.items())
    return np.array([o[0] for o in out]), np.array([o[1] for o in out])


class ChartStory:
    def __init__(self, spec, at):
        self.spec = spec
        self.T, self.P = load_series(spec["series"], spec.get("pins"))
        self.log = spec.get("log", True)
        self.ev = []
        for e in spec["timeline"]:
            e = dict(e); e["_t"] = at(e["at"]); self.ev.append(e)
        self.ev.sort(key=lambda e: e["_t"])
        self.sfx = []
        first_cam = True
        for e in self.ev:
            if "cam" in e:
                if not first_cam and not e.get("silent") and e.get("dur", 0.7) > 0: self.sfx.append({"t": e["_t"], "k": "whoosh"})
                first_cam = False
            if "ring" in e: self.sfx.append({"t": e["_t"] + 0.02, "k": "pik"})
            if "band" in e and e.get("label"): self.sfx.append({"t": e["_t"] + 0.02, "k": "bloop"})

    # ---- состояние на момент t ----
    def state(self, t):
        cam_prev = cam = None; cam_t = 0; cam_d = 0
        reveal = None; title = []; bands = {}; rings = []
        for e in self.ev:
            if e["_t"] > t: break
            if e.get("clear"):
                rings = []
                for k in bands: bands[k] = dict(bands[k], label=None, color="purple", prev=bands[k]["color"], _t=e["_t"])
            if "cam" in e:
                cur = self._cam_at(cam_prev, cam, cam_t, cam_d, e["_t"]) if cam else None
                cam_prev, cam, cam_t, cam_d = cur, (ts(e["cam"][0]), ts(e["cam"][1]) + 86399), e["_t"], e.get("dur", 0.7)
            if "draw" in e: reveal = (ts(e["draw"][0]), ts(e["draw"][1]) + 86399, e["_t"], e.get("dur", 1.8))
            if "title" in e: title.append((e["title"], e.get("color", "white"), e["_t"]))
            if "band" in e:
                y, q = int(e["band"][:4]), int(e["band"][-1]); m0 = (q - 1) * 3 + 1
                a = ts(f"{y}-{m0:02d}-01"); b = ts(f"{y + (m0 == 10)}-{(m0 + 3 - 1) % 12 + 1:02d}-01") - 1
                bands[e["band"]] = {"a": a, "b": b, "color": e.get("color", "purple"), "label": e.get("label"),
                                    "pos": e.get("pos", "top"), "_t": e["_t"], "prev": bands.get(e["band"], {}).get("color", "purple")}
            if "ring" in e: rings.append(dict(e))
        view = self._cam_at(cam_prev, cam, cam_t, cam_d, t)
        return view, reveal, title, bands, rings

    def _cam_at(self, prev, cur, t0, d, t):
        if prev is None or d <= 0: return cur
        k = inout((t - t0) / d)
        # переезд в логарифме длины окна — наезд выглядит равномерным
        la, lb = math.log(prev[1] - prev[0]), math.log(cur[1] - cur[0])
        w = math.exp(la + (lb - la) * k)
        ca, cb = (prev[0] + prev[1]) / 2, (cur[0] + cur[1]) / 2
        c = ca + (cb - ca) * k
        return (c - w / 2, c + w / 2)

    # ---- рисование ----
    def draw(self, fr, d, t, text, font):
        (ta, tb), reveal, titles, bands, rings = self.state(t)
        x0, y0, x1, y1 = PLOT
        X = lambda tt: x0 + (tt - ta) / (tb - ta) * (x1 - x0)
        m = (self.T >= ta - 86400 * 3) & (self.T <= tb + 86400 * 3)
        Tv, Pv = self.T[m], self.P[m]
        f = (lambda v: np.log(v)) if self.log else (lambda v: v)
        lo, hi = f(Pv.min()), f(Pv.max()); span = hi - lo or 1
        lo -= span * 0.10; hi += span * 0.22
        Y = lambda v: y1 - (f(v) - lo) / (hi - lo) * (y1 - y0)
        # IV кварталы и подсветки
        yrs = range(dt.datetime.fromtimestamp(ta, dt.timezone.utc).year - 1, dt.datetime.fromtimestamp(tb, dt.timezone.utc).year + 1)
        for yy in yrs:
            a = ts(f"{yy}-10-01"); b = ts(f"{yy + 1}-01-01") - 1
            key = f"{yy}Q4"
            st = bands.get(key)
            col = BAND["purple"]
            if st:
                k = ease((t - st["_t"]) / 0.35); col = mix(BAND.get(st["prev"], BAND["purple"]), BAND[st["color"]], k)
            bx0, bx1 = int(max(x0, X(a))), int(min(x1, X(b)))
            if bx1 > bx0: fr[y0:y1, bx0:bx1] = np.maximum(fr[y0:y1, bx0:bx1], np.array(col, np.uint8))
        # сетка: уровни цены
        lv = [1e3, 2e3, 3e3, 4e3, 5e3, 6e3, 8e3, 1e4, 1.5e4, 2e4, 3e4, 4e4, 5e4, 6e4, 8e4, 1e5, 1.2e5, 1.5e5, 2e5]
        vis = [v for v in lv if lo + (hi - lo) * 0.04 < f(v) < hi - (hi - lo) * 0.12]
        while len(vis) > 5: vis = vis[::2]
        for v in vis:
            yy = int(Y(v)); cv2.line(fr, (x0, yy), (x1, yy), (32, 32, 32), 2, cv2.LINE_AA)
            text(d, (x0 + 12, yy - 6), f"${v / 1000:.0f} тыс.", 26, (120, 120, 120), "SemiBold", "lb", stroke=5)
        # подписи времени
        span_d = (tb - ta) / 86400
        cur = dt.datetime.fromtimestamp(ta, dt.timezone.utc)
        if span_d > 800:
            ticks = [dt.datetime(y_, 1, 1, tzinfo=dt.timezone.utc) for y_ in range(cur.year, cur.year + 12)]; lab = lambda m_: str(m_.year)
        else:
            step = 1 if span_d < 140 else 2 if span_d < 300 else 3 if span_d < 500 else 4
            ticks = []; m_ = dt.datetime(cur.year, cur.month, 1, tzinfo=dt.timezone.utc)
            for _ in range(40):
                if (m_.month - 1) % step == 0: ticks.append(m_)
                m_ = dt.datetime(m_.year + (m_.month == 12), m_.month % 12 + 1, 1, tzinfo=dt.timezone.utc)
            lab = lambda m_: MON[m_.month - 1] + (f" {m_.year}" if m_.month == 1 or m_ is ticks[0] else "")
        for m_ in ticks:
            xx = X(m_.timestamp())
            if x0 + 40 < xx < x1 - 40: text(d, (xx, y1 + 30), lab(m_), 26, (120, 120, 120), "SemiBold", "mm")
        # линия цены (раскрытие при draw)
        rt = tb + 1
        if reveal:
            ra, rb, r0, rd = reveal; rt = ra + (rb - ra) * ease((t - r0) / rd)
        mm = Tv <= rt
        if mm.sum() >= 2:
            pts = np.stack([X(Tv[mm]), Y(Pv[mm])], 1)
            if rt < Tv[-1] and mm.sum() < len(Tv):
                i = mm.sum(); a_, b_ = (Tv[i - 1], Pv[i - 1]), (Tv[i], Pv[i]); k = (rt - a_[0]) / (b_[0] - a_[0])
                pts = np.vstack([pts, [X(rt), Y(a_[1] * (b_[1] / a_[1]) ** k)]])
            P4 = (pts * 4).astype(np.int32)
            gy0, gy1 = y0 - 40, y1 + 20                                   # свечение только в полосе графика
            sub = fr[gy0:gy1]; glow = np.zeros_like(sub)
            cv2.polylines(glow, [P4 - np.array([0, gy0 * 4], np.int32)], False, (120, 120, 120), 14, cv2.LINE_AA, shift=2)
            glow = cv2.GaussianBlur(glow, (0, 0), 6)
            np.maximum(sub, (glow * 0.55).astype(np.uint8), out=sub)
            cv2.polylines(fr, [P4], False, COL["white"], 4, cv2.LINE_AA, shift=2)
            if reveal and rt < rb - 1:
                hx, hy = pts[-1]; cv2.circle(fr, (int(hx * 4), int(hy * 4)), 32, COL["white"], -1, cv2.LINE_AA, shift=2)
        # подписи полос
        for key, st in bands.items():
            if not st.get("label"): continue
            k = ease((t - st["_t"]) / 0.3)
            cx = (X(max(st["a"], ta)) + X(min(st["b"], tb))) / 2
            if not (x0 + 30 < cx < x1 - 30): continue
            cy = y1 - 48 if st["pos"] == "bottom" else y0 + 48
            hw = d.textlength(st["label"], font=font(40)) / 2
            cx = clamp(cx, x0 + hw + 12, x1 - hw - 12)
            text(d, (cx, cy + (1 - k) * 14), st["label"], 40, COL[st["color"]] if st["color"] in COL else COL["white"], "Black", "mm", alpha=k,
                 stroke=6)
        # кружки
        for r in rings:
            rx, ry = X(ts(r["ring"][0]) + 43200), Y(float(r["ring"][1]))
            if not (x0 - 10 < rx < x1 + 10): continue
            k = (t - r["_t"]) / 0.35; c = COL[r.get("color", "white")]
            rad = 26 * back(k) if k < 1 else 26 * (1 + (0.12 * math.sin((t - r["_t"]) * 5) if r.get("pulse") else 0))
            if rad <= 1: continue
            bx0, by0 = int(max(0, rx - rad - 4)), int(max(0, ry - rad - 4)); bx1, by1 = int(rx + rad + 5), int(ry + rad + 5)
            reg = fr[by0:by1, bx0:bx1]; ov = reg.copy()
            cv2.circle(ov, (int((rx - bx0) * 4), int((ry - by0) * 4)), int(rad * 4), c, -1, cv2.LINE_AA, shift=2)
            a = 0.28 * clamp(k)
            reg[:] = (reg * (1 - a) + ov * a).astype(np.uint8)
            n = 24                                                          # пунктирное кольцо, как у образца
            for i in range(n):
                if i % 2: continue
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                p0 = (int((rx + rad * math.cos(a0)) * 4), int((ry + rad * math.sin(a0)) * 4))
                p1 = (int((rx + rad * math.cos(a1)) * 4), int((ry + rad * math.sin(a1)) * 4))
                cv2.line(fr, p0, p1, c, 4, cv2.LINE_AA, shift=2)
            cv2.circle(fr, (int(rx * 4), int(ry * 4)), 7 * 4, c, -1, cv2.LINE_AA, shift=2)
            if r.get("label"):
                kk = ease((t - r["_t"] - 0.08) / 0.3); pos = r.get("pos", "above")
                w_ = d.textlength(r["label"], font=font(40))
                if pos == "above": lx, ly, an = rx, ry - 58, "mm"
                elif pos == "below": lx, ly, an = rx, ry + 60, "mm"
                elif pos == "left": lx, ly, an = rx - 44, ry, "rm"
                else: lx, ly, an = rx + 44, ry, "lm"
                if an == "mm": lx = clamp(lx, x0 + w_ / 2 + 10, x1 - w_ / 2 - 10)
                ly = clamp(ly, y0 + 30, y1 - 30)
                text(d, (lx, ly), r["label"], 40, c, "Black", an, alpha=kk, stroke=6)
        # заголовок (меняется с наплывом)
        if titles:
            s, col, t0 = titles[-1]; k = ease((t - t0) / 0.25)
            if len(titles) > 1 and k < 1:
                ps, pc, _ = titles[-2]
                for i, part in enumerate(ps.split("\n")): text(d, (60, 800 + i * 56), part, 48, COL[pc], "Black", "la", alpha=1 - k)
            for i, part in enumerate(s.split("\n")): text(d, (60 - (1 - k) * 24, 800 + i * 56), part, 48, COL[col], "Black", "la", alpha=k)
        # легенда и источник
        text(d, (1030, 806), "— цена BTC (лог.)", 24, (150, 150, 150), "SemiBold", "ra")
        text(d, (540, 1872), self.spec.get("source", ""), 24, (95, 95, 95), "SemiBold", "mm")
