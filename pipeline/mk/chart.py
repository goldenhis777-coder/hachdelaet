"""Свечной график в светлом стиле (как TradingView light) из реальных свечей Kraken + анимированные пометки.
Рисуется один раз в увеличенном размере (S=1.5 от 1920x1080), чтобы наезды камеры оставались чёткими."""
import json, math, time, calendar
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "assets/fonts/Montserrat-VF.ttf"
W, H = 1920, 1080
S = 1.5
BW, BH = int(W * S), int(H * S)
UP, DN = (8, 153, 129), (242, 54, 69)
GRID, AXIS_TXT = (240, 243, 250), (120, 123, 134)


def font(size, weight=700):
    f = ImageFont.truetype(FONT, int(size))
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f


def ts(s):  # 'YYYY-MM-DD' или 'YYYY-MM-DD HH:MM' (UTC) → unix
    fmt = "%Y-%m-%d %H:%M" if " " in s else "%Y-%m-%d"
    return calendar.timegm(time.strptime(s, fmt))


class Chart:
    def __init__(self, data_path, t0, t1, log=False, title="BTC/USD", tf="1D", pad_right=0.12, ylim=None):
        d = json.load(open(data_path))
        rows = [r for r in d["rows"] if ts(t0) <= r[0] <= ts(t1)]
        self.rows = [(r[0], float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in rows]
        self.log, self.title, self.tf = log, title, tf
        lo = min(r[3] for r in self.rows); hi = max(r[2] for r in self.rows)
        if ylim: lo, hi = ylim
        if log: lo, hi = math.log(lo), math.log(hi)
        span = hi - lo; self.ylo, self.yhi = lo - span * 0.17, hi + span * 0.22
        self.x0, self.x1 = 40 * S, BW - 150 * S          # область свечей (справа — ось цен)
        self.y0, self.y1 = 70 * S, BH - 70 * S
        n = len(self.rows); self.n = n
        self.step = (self.x1 - self.x0) * (1 - pad_right) / n
        self.tstart = self.rows[0][0]; self.tstep = (self.rows[1][0] - self.rows[0][0]) if n > 1 else 86400

    def X(self, t):  # время → x
        t = ts(t) if isinstance(t, str) else t
        return self.x0 + ((t - self.tstart) / self.tstep + 0.5) * self.step

    def Y(self, p):
        v = math.log(p) if self.log else p
        return self.y1 - (v - self.ylo) / (self.yhi - self.ylo) * (self.y1 - self.y0)

    def candle_at(self, t):
        t = ts(t) if isinstance(t, str) else t
        return min(self.rows, key=lambda r: abs(r[0] - t))

    def render(self):
        im = Image.new("RGB", (BW, BH), (255, 255, 255)); d = ImageDraw.Draw(im)
        f_ax = font(15 * S, 500)
        # сетка и подписи цен
        lo, hi = self.ylo, self.yhi
        if self.log:
            levels = [v for v in (100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000) if lo <= math.log(v) <= hi]
        else:
            rng = hi - lo; st = 10 ** math.floor(math.log10(rng / 6)); st *= 5 if rng / st > 30 else (2 if rng / st > 12 else 1)
            levels = list(np.arange(math.ceil(lo / st) * st, hi, st))
        for v in levels:
            y = self.Y(v); d.line([(0, y), (self.x1 + 30 * S, y)], fill=GRID, width=int(1 * S))
            d.text((self.x1 + 40 * S, y - 10 * S), f"{v:,.0f}".replace(",", " "), font=f_ax, fill=AXIS_TXT)
        # подписи дат
        last = None
        for i, r in enumerate(self.rows):
            tm = time.gmtime(r[0])
            key = (tm.tm_year, tm.tm_mon) if self.tf in ("1D", "4H") else ((tm.tm_year,) if self.tf == "1W" else (tm.tm_mday,))
            if key != last:
                last = key; x = self.X(r[0])
                if self.tf == "1W" and tm.tm_year % 2: continue
                lab = {"1D": "%b %Y" if tm.tm_mon == 1 else "%b", "4H": "%d %b", "1W": "%Y", "1H": "%d %b"}[self.tf]
                lab = time.strftime(lab, tm)
                d.line([(x, self.y0), (x, self.y1)], fill=GRID, width=int(1 * S))
                d.text((x + 6 * S, self.y1 + 18 * S), ru_month(lab), font=f_ax, fill=AXIS_TXT)
        # свечи
        bw = max(1.0, self.step * 0.68)
        for r in self.rows:
            x = self.X(r[0]); o, h, l, c = r[1:]
            col = UP if c >= o else DN
            d.line([(x, self.Y(h)), (x, self.Y(l))], fill=col, width=max(1, int(self.step * 0.12)) if self.step > 6 else 1)
            ya, yb = sorted((self.Y(o), self.Y(c)))
            d.rectangle([x - bw / 2, ya, x + bw / 2, max(yb, ya + 1.5 * S)], fill=col)
        # последняя цена
        lc = self.rows[-1][4]; y = self.Y(lc); col = UP if lc >= self.rows[-1][1] else DN
        d.line([(self.x0, y), (self.x1 + 30 * S, y)], fill=col, width=int(1 * S))
        d.rectangle([self.x1 + 32 * S, y - 14 * S, BW, y + 14 * S], fill=col)
        d.text((self.x1 + 40 * S, y - 10 * S), f"{lc:,.0f}".replace(",", " "), font=f_ax, fill=(255, 255, 255))
        return np.asarray(im).astype(np.float32)


RU = {"Jan": "янв", "Feb": "фев", "Mar": "мар", "Apr": "апр", "May": "май", "Jun": "июн", "Jul": "июл", "Aug": "авг",
      "Sep": "сен", "Oct": "окт", "Nov": "ноя", "Dec": "дек"}


def ru_month(s):
    for k, v in RU.items(): s = s.replace(k, v)
    return s


# ---------- пометки: каждая = RGBA-слой в размере графика + как появляется ----------
class Ann:
    """Пометка: только свой прямоугольник (uint8 RGBA) + как появляется (fade или wipe слева направо)."""
    def __init__(self, layer, kind="fade", x0=0, x1=0, dur=0.5):
        a = np.asarray(layer, dtype=np.uint8) if not isinstance(layer, np.ndarray) else layer.astype(np.uint8)
        ys, xs = np.nonzero(a[..., 3])
        if len(xs):
            self.bx, self.by = int(xs.min()), int(ys.min())
            self.crop = a[self.by:ys.max() + 1, self.bx:xs.max() + 1].copy()
        else:
            self.bx = self.by = 0; self.crop = a[:1, :1].copy()
        self.kind, self.x0, self.x1, self.dur = kind, x0, x1, dur

    def apply(self, img, p, ox=0, oy=0):
        """Наложить на img (фрагмент холста графика с левым верхним углом ox, oy) с прогрессом p 0..1."""
        h, w = self.crop.shape[:2]; ih, iw = img.shape[:2]
        x0, y0 = max(self.bx, ox), max(self.by, oy); x1, y1 = min(self.bx + w, ox + iw), min(self.by + h, oy + ih)
        if x1 <= x0 or y1 <= y0 or p <= 0: return img
        c = self.crop[y0 - self.by:y1 - self.by, x0 - self.bx:x1 - self.bx].astype(np.float32)
        al = c[..., 3:4] / 255.0
        if self.kind == "wipe":
            xs = np.arange(x0, x1, dtype=np.float32)
            al = al * (xs <= self.x0 + (self.x1 - self.x0) * p).astype(np.float32)[None, :, None]
        else: al = al * p
        reg = img[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        img[y0 - oy:y1 - oy, x0 - ox:x1 - ox] = reg * (1 - al) + c[..., :3] * al
        return img


def _layer():
    return Image.new("RGBA", (BW, BH), (0, 0, 0, 0))


def hline(ch, price, color, label=None, width=4, dash=False, x_from=None, label_side="left"):
    im = _layer(); d = ImageDraw.Draw(im); y = ch.Y(price)
    xa = ch.X(x_from) if x_from else ch.x0; xb = ch.x1 + 30 * S
    if dash:
        x = xa
        while x < xb: d.line([(x, y), (min(x + 18 * S, xb), y)], fill=color, width=int(width * S)); x += 30 * S
    else: d.line([(xa, y), (xb, y)], fill=color, width=int(width * S))
    if label: _label(d, label, (xa + 20 * S if label_side == "left" else xb - 20 * S, y - 58 * S), color, anchor=label_side)
    return Ann(np.asarray(im), "wipe", xa, xb + 400 * S)


def zone(ch, p_lo, p_hi, color, label=None):
    im = _layer(); d = ImageDraw.Draw(im)
    d.rectangle([ch.x0, ch.Y(p_hi), ch.x1 + 30 * S, ch.Y(p_lo)], fill=color + (60,), outline=color + (255,), width=int(2 * S))
    if label: _label(d, label, (ch.x0 + 20 * S, ch.Y(p_lo) + 12 * S), color)
    return Ann(np.asarray(im), "fade")


def circle(ch, t, price, color=(225, 29, 46), r=46, label=None, label_pos=(60, -110)):
    im = _layer(); d = ImageDraw.Draw(im); x, y = ch.X(t), ch.Y(price); R = r * S
    d.ellipse([x - R, y - R * 0.88, x + R, y + R * 0.88], outline=color, width=int(6 * S))
    if label: _label(d, label, (x + label_pos[0] * S, y + label_pos[1] * S), (11, 11, 11), box=True)
    return Ann(np.asarray(im), "fade")


def path(ch, pts, color, width=6, dash=False, head=True):
    """pts: [(t, price), ...] — линия от руки со стрелкой на конце, рисуется слева направо."""
    im = _layer(); d = ImageDraw.Draw(im); P = [(ch.X(t), ch.Y(p)) for t, p in pts]
    for a, b in zip(P, P[1:]):
        if dash:
            n = max(1, int(math.dist(a, b) / (26 * S)))
            for k in range(n):
                if k % 2 == 0:
                    u0, u1 = k / n, min(1, (k + 1) / n)
                    d.line([(a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0), (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)], fill=color, width=int(width * S))
        else: d.line([a, b], fill=color, width=int(width * S), joint="curve")
    if head and len(P) > 1:
        (ax, ay), (bx, by) = P[-2], P[-1]; ang = math.atan2(by - ay, bx - ax); L = 30 * S
        for s in (+0.5, -0.5):
            d.line([(bx, by), (bx - L * math.cos(ang + s), by - L * math.sin(ang + s))], fill=color, width=int(width * S))
    xs = [p[0] for p in P]
    return Ann(np.asarray(im), "wipe", min(xs) - 10, max(xs) + 40 * S)


def label(ch, text, t, price, color=(11, 11, 11), box=True, dx=0, dy=0):
    im = _layer(); d = ImageDraw.Draw(im)
    _label(d, text, (ch.X(t) + dx * S, ch.Y(price) + dy * S), color, box=box)
    return Ann(np.asarray(im), "fade")


def _label(d, text, xy, color, box=True, anchor="left"):
    f = font(30 * S, 900); tw = d.textlength(text, font=f); x, y = xy
    if anchor == "right": x -= tw + 28 * S
    if box:
        d.rectangle([x, y, x + tw + 28 * S, y + 50 * S], fill=(255, 255, 255, 255), outline=color if color != (255, 255, 255) else (11, 11, 11), width=int(4 * S))
        d.text((x + 14 * S, y + 6 * S), text, font=f, fill=color)
    else:
        d.text((x, y), text, font=f, fill=color)
