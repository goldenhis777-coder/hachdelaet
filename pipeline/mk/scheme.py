"""Схемы «как у Боша» для «Рынков» — стиль №1 «Доска» (владелец 29.11.2026: «давай 1 вар»).
Карточка plan.json: {"type": "scheme", "kind": chain | cols | versus | formula, ...}. Каждый элемент появляется по слову озвучки:
"at": "слово" (как в seq) или секунды от начала куска; без "at" — время раздаётся само по длине куска.

chain   — кружки с 3D-значками и стрелки: {"title", "nodes": [{"t", "icon", "c", "sub", "at"}], или "rows": [{"label", "nodes"}],
          "mark": {"node": 1 | [ряд, i], "t", "at"} — красный круг, "cross": {"arrow"|"node": i, "row", "fade": true, "at"},
          "caption": {"t", "at"} | "текст"}
cols    — колонки ✓/✕: {"title", "cols": [{"t", "icon", "c", "at"}], "rows": [{"t", "v": [1, 0, "5%"], "at"}],
          "active": {"col", "t": "СЕЙЧАС СЮДА", "at"}, "caption"}
versus  — два варианта: {"title", "left"/"right": {"t", "icon", "c", "lines": [..], "res", "res_c", "at"}, "win": {"side", "t", "at"}, "caption"}
formula — расчёт по строкам: {"title", "rows": [{"t", "v", "c", "res": true, "at"}], "caption"}; курсор кликает итог → зелёная рамка
steps   — шаги 1→2→3, камера едет от шага к шагу, в конце показывает все: {"title", "steps": [{"t", "sub", "icon", "c", "at"}], "caption"}
story   — график-история рисуется сам: {"title", "points": [числа], "x": [подписи], "notes": [{"i": точка, "t", "c", "at", "up"}], "caption"}
bars    — столбики (минус — вниз): {"title", "bars": [{"t", "v", "c", "label", "at"}], "unit": "%", "signed", "hi": {"i", "t", "at"}, "caption"}
dots    — сетка кружков: {"title", "n": 100, "cols", "groups": [{"k": 55, "c": "red", "t", "at"}], "caption"}
table   — таблица-тепловая карта, курсор подсвечивает клетки: {"title", "head", "rows": [[...]], "heat": true, "hi": [{"cell": [ряд, кол], "c", "t", "at"}], "caption"}
checklist — {"title", "items": [{"t", "ok": true|false, "at"}], "caption"};  sticky — жёлтый стикер {"t", "sub"};
define  — карточка-определение {"term", "t": текст | {"t", "at"}, "ex": пример | {"t", "at"}, "icon", "c"}
Общее: камера слегка едет к новому элементу ("cam": false — выключить); штамп ("stamp") ставит ep_v2 поверх.
    python3 pipeline/mk/scheme.py <out.mp4>      # демо всех видов (без звука)"""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import brand_mock as B
from brand_mock import W, H, F, INK, YEL, RED, GREY, ease_back, ease_out

GRN = (22, 150, 70); WHITE = (255, 255, 255); DARK = (20, 20, 24); LABEL = (80, 80, 90)
# Цвета доски. Фон ВСЕГДА светлый фирменный (владелец 29.11.2026: «я не говорил делать тёмным… фон зачем меняешь»).
THEMES = {"light": dict(INK=(14, 14, 16), LABEL=(80, 80, 90), GREY=(120, 120, 128), CARD=(255, 255, 255), PILL_BG=(20, 20, 24), PILL_FG=(255, 255, 255),
                        LINE=(20, 20, 24), GRID=(232, 232, 236), VEIL=(236, 236, 238), SOFT=(244, 244, 247), DOT=(214, 214, 222), TITLE=(14, 14, 16), EDGE=None)}
THEME = "light"; CARD = (255, 255, 255); PILL_BG, PILL_FG = DARK, WHITE; LINE = DARK; GRID = (232, 232, 236); VEIL = (236, 236, 238)
SOFT = (244, 244, 247); DOT = (214, 214, 222); TITLE = INK; EDGE = None


def set_theme(name="light"):
    global THEME, INK, LABEL, GREY, CARD, PILL_BG, PILL_FG, LINE, GRID, VEIL, SOFT, DOT, TITLE, EDGE
    THEME = "light"; g = THEMES[THEME]
    INK, LABEL, GREY, CARD, PILL_BG, PILL_FG = g["INK"], g["LABEL"], g["GREY"], g["CARD"], g["PILL_BG"], g["PILL_FG"]
    LINE, GRID, VEIL, SOFT, DOT, TITLE, EDGE = g["LINE"], g["GRID"], g["VEIL"], g["SOFT"], g["DOT"], g["TITLE"], g["EDGE"]


def hl_rect(im, box, col, a, r=10):
    """Полупрозрачный прямоугольник (маркер) — с настоящим смешиванием."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle(box, r, fill=tuple(col) + (int(a),)); im.alpha_composite(lay)
COL = {"blue": (60, 110, 220), "green": GRN, "orange": (240, 160, 40), "red": RED, "teal": (28, 170, 170),
       "violet": (130, 80, 220), "grey": (160, 160, 170), "yellow": (250, 196, 20), "ink": (30, 30, 36)}
AUTO = ["blue", "green", "orange", "red", "teal", "violet"]


def cl(u): return min(max(u, 0.0), 1.0)
def smooth(u): u = cl(u); return u * u * (3 - 2 * u)
def colr(c, k=0):
    if c == "ink": return INK
    return tuple(c) if isinstance(c, (list, tuple)) else COL.get(c or AUTO[k % len(AUTO)], COL["blue"])
def at_of(e): return e.get("_at", e.get("at")) if isinstance(e, dict) and not isinstance(e.get("_at", e.get("at")), str) else None


def as_el(e): return {"t": e} if isinstance(e, str) else dict(e)


def font(size, weight=900, face="mont"):
    if face == "dv":
        from PIL import ImageFont
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(size))
    return F(int(size), weight)


def fits(text, maxw, size, weight=900):
    """Кегль ≤ size, при котором самая длинная строка влезает в maxw."""
    d = ImageDraw.Draw(Image.new("RGB", (4, 4))); f = F(size, weight)
    w = max(d.textlength(l, font=f) for l in str(text).split("\n"))
    return max(14, int(size * min(1.0, maxw / max(w, 1))))


def wrap(text, size, weight, maxw):
    d = ImageDraw.Draw(Image.new("RGB", (4, 4))); f = F(size, weight); out = []
    for para in str(text).split("\n"):
        cur = ""
        for w in para.split(" "):
            nxt = (cur + " " + w).strip()
            if cur and d.textlength(nxt, font=f) > maxw: out.append(cur); cur = w
            else: cur = nxt
        out.append(cur)
    return "\n".join(out)


def layer_alpha(lay, a):
    if a >= 0.999: return lay
    l = lay.copy(); l.putalpha(l.split()[3].point(lambda v: int(v * a))); return l


_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]


def card_sprite(w, h, r=34, border=None, fill=None):
    fill = fill or CARD; edge = EDGE
    """Белая карточка с мягкой тенью (пад 60 px)."""
    def mk():
        P = 60; im = Image.new("RGBA", (int(w) + 2 * P, int(h) + 2 * P), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((P, P + 14, P + w, P + h + 14), r, fill=(0, 0, 0, 40))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
        ImageDraw.Draw(im).rounded_rectangle((P, P, P + w, P + h), r, fill=fill, outline=border or edge, width=7 if border else (2 if edge else 0))
        return im
    return cached(("card", int(w), int(h), r, border, fill, edge), mk)


def circle_sprite(r, col):
    def mk():
        P = 40; s = 2 * r + 2 * P; im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse((P, P + 12, P + 2 * r, P + 2 * r + 12), fill=(0, 0, 0, 50))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(13)))
        ImageDraw.Draw(im).ellipse((P, P, P + 2 * r, P + 2 * r), fill=col); return im
    return cached(("circ", r, col), mk)


def put(im, lay, cx, cy, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    l = lay if abs(scale - 1) < 0.002 else lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.BILINEAR)
    l = layer_alpha(l, alpha); x, y = int(round(cx - l.width / 2)), int(round(cy - l.height / 2))
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + l.width), min(H, y + l.height)
    if x1 > x0 and y1 > y0: im.alpha_composite(l.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def tlay(text, size, weight, fill, spacing=6, align="center", face="mont"):
    """Текст слоем (кэш)."""
    def mk():
        f = font(size, weight, face); d = ImageDraw.Draw(Image.new("RGB", (4, 4)))
        bb = d.multiline_textbbox((0, 0), text, font=f, spacing=spacing, align=align)
        lay = Image.new("RGBA", (int(math.ceil(bb[2] - bb[0])) + 8, int(math.ceil(bb[3] - bb[1])) + 8), (0, 0, 0, 0))
        ImageDraw.Draw(lay).multiline_text((4 - bb[0], 4 - bb[1]), text, font=f, fill=fill, spacing=spacing, align=align); return lay
    return cached(("txt", text, int(size), weight, fill, spacing, align, face), mk)


def pill(im, cx, cy, text, u, bg=None, fg=None, size=44, maxw=1500):
    bg = bg or PILL_BG; fg = fg or (PILL_FG if bg == PILL_BG else WHITE)
    """Плашка-вывод: выезжает снизу."""
    if u <= 0: return
    f = F(fits(text, maxw, size, 800), 800); d = ImageDraw.Draw(im); w = d.textlength(text, font=f); h = f.size * 2.05
    lay = cached(("pill", text, size, bg, fg, maxw), lambda: _pill(text, f, w, h, bg, fg))
    put(im, lay, cx, cy + 50 * (1 - ease_out(u / 0.35)), alpha=cl(u / 0.25))


def _pill(text, f, w, h, bg, fg):
    lay = Image.new("RGBA", (int(w + 2 * 0.55 * h + 40), int(h + 40)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((20, 26, lay.width - 20, lay.height - 14), h / 2, fill=(0, 0, 0, 60))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(lay); d.rounded_rectangle((20, 20, lay.width - 20, lay.height - 20), h / 2, fill=bg)
    d.text((lay.width / 2, lay.height / 2), text, font=f, fill=fg, anchor="mm"); return lay


def arrow(d, x0, y0, x1, y1, p, col=None, w=8, head=30):
    col = col or INK
    if p <= 0: return
    L = math.hypot(x1 - x0, y1 - y0) or 1; ux, uy = (x1 - x0) / L, (y1 - y0) / L
    xe, ye = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
    d.line((x0, y0, xe - ux * head * 0.6 * (p >= 0.98), ye - uy * head * 0.6 * (p >= 0.98)), fill=col, width=w)
    if p >= 0.98:
        nx, ny = -uy, ux; bx, by = x1 - ux * head, y1 - uy * head
        d.polygon([(x1, y1), (bx + nx * head * 0.6, by + ny * head * 0.6), (bx - nx * head * 0.6, by - ny * head * 0.6)], fill=col)


def cross(d, cx, cy, s, u, w=16):
    """Красный крест: два штриха по 0,13 с."""
    a, b = cl(u / 0.13), cl((u - 0.13) / 0.13)
    if a > 0: d.line((cx - s, cy - s, cx - s + 2 * s * a, cy - s + 2 * s * a), fill=RED, width=w)
    if b > 0: d.line((cx + s, cy - s, cx + s - 2 * s * b, cy - s + 2 * s * b), fill=RED, width=w)


def ring(d, cx, cy, r, u, w=9, col=RED):
    """Красный круг-пометка рисуется от руки за 0,4 с."""
    p = cl(u / 0.4)
    if p > 0: d.arc((cx - r, cy - r, cx + r, cy + r), -100, -100 + 370 * ease_out(p), fill=col, width=w)


def title(im, spec, y, maxw=1640, size=58, t=0.0):
    if not spec.get("title"): return
    lay = tlay(spec["title"], fits(spec["title"], maxw, size), 900, TITLE)
    put(im, lay, W / 2, y + 20 * (1 - ease_out(t / 0.35)), alpha=cl(0.35 + t / 0.25))   # заголовок виден с первого кадра


def auto_times(els, t0, t1, clamp=True):
    """Элементам без времени — равномерно между соседями с временем (в начале — от t0, в конце — до t1)."""
    ts = [at_of(e) for e in els]; n = len(ts); i = 0
    while i < n:
        if ts[i] is not None: i += 1; continue
        j = i
        while j < n and ts[j] is None: j += 1
        a = ts[i - 1] if i > 0 else None; b = ts[j] if j < n else None; m = j - i
        for k in range(m):
            if a is None and b is None: ts[i + k] = t0 + (t1 - t0) * k / max(1, m - 1)
            elif a is None: ts[i + k] = t0 + (b - t0) * k / m
            elif b is None: ts[i + k] = a + (t1 - a) * (k + 1) / m
            else: ts[i + k] = a + (b - a) * (k + 1) / (m + 1)
        i = j
    if clamp and ts and ts[0] > 0.7: ts[0] = 0.5          # пустая доска дольше секунды скучна: первый элемент — сразу, дальше — по словам
    return ts


class Cam:
    """Камера: лёгкий наезд + сдвиг к последнему появившемуся элементу (как у Боша). at(t, x, y, z) — z меняет приближение."""
    def __init__(self, T, z0=1.05, pan=0.07, drift=0.03): self.ev = []; self.T = T; self.z0, self.pan, self.drift = z0, pan, drift
    def at(self, t, x, y, z=None): self.ev.append((t, x, y, z))

    def apply(self, im, t):
        fx, fy, z = W / 2, H / 2, self.z0
        for te, x, y, ze in sorted(self.ev, key=lambda e: e[0]):
            if t < te: break
            k = smooth((t - te) / 0.7); fx, fy = fx + (x - fx) * k, fy + (y - fy) * k
            if ze is not None: z += (ze - z) * k
        z += self.drift * smooth(t / max(1, self.T))
        lim = max(0.0, (z - 1) * W / 2 - 8); ox = float(np.clip((fx - W / 2) * self.pan, -lim, lim)); oy = float(np.clip((fy - H / 2) * self.pan, -lim * 0.56, lim * 0.56))
        M = np.float32([[z, 0, W / 2 * (1 - z) - ox * z], [0, z, H / 2 * (1 - z) - oy * z]])
        a = cv2.warpAffine(np.asarray(im.convert("RGB")), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return Image.fromarray(a).convert("RGBA")


def cursor_sprite(h=50):
    def mk():
        s = 4; pts = [(0, 0), (0, 25), (6, 19), (10, 29), (14, 27), (10, 18), (18, 18)]
        im = Image.new("RGBA", (24 * s, 34 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        P = [(x * s + 2 * s, y * s + 2 * s) for x, y in pts]; d.polygon(P, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=int(1.6 * s))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).polygon([(x + 3 * s, y + 4 * s) for x, y in P], fill=(0, 0, 0, 110))
        out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2 * s))); out.alpha_composite(im)
        return out.resize((int(out.width * h / out.height), h), Image.LANCZOS)
    return cached(("cursor", h), mk)


class Cur:
    """Курсор мыши: подлетает к точке за 0,5 с и «кликает» (жёлтое кольцо). go(t прибытия, x, y)."""
    def __init__(self): self.ev = []
    def go(self, t, x, y, click=True): self.ev.append((t, x, y, click))

    def draw(self, im, t):
        if not self.ev: return
        ev = sorted(self.ev); px, py = W * 0.9, H * 1.12
        if t < ev[0][0] - 0.55: return
        pos = (px, py)
        for te, x, y, ck in ev:
            if t >= te: pos = (x, y); continue
            u = smooth((t - (te - 0.5)) / 0.5); pos = (pos[0] + (x - pos[0]) * u, pos[1] + (y - pos[1]) * u); break
        d = ImageDraw.Draw(im); press = False
        for te, x, y, ck in ev:
            v = (t - te) / 0.45
            if ck and 0 <= v <= 1:
                r = 14 + 40 * ease_out(v); d.ellipse((x - r, y - r, x + r, y + r), outline=YEL + (int(240 * (1 - v)),), width=7)
                press = press or v < 0.25
        cs = cursor_sprite(50 if not press else 44)
        im.alpha_composite(cs, (int(pos[0]) - 4, int(pos[1]) - 3))


# ---------------------------------------------------------------- chain
def chain(im, spec, t, T, icon, cam, cur):
    rows = spec.get("rows") or [{"nodes": spec["nodes"], "label": spec.get("label")}]
    rows = [dict(r, nodes=[as_el(n) for n in r["nodes"]]) for r in rows]
    nr = len(rows); cap = spec.get("caption"); top = 160 if spec.get("title") else 90
    ys = [470] if nr == 1 else [375, 715]
    if nr == 1 and not cap: ys = [500]
    r = 120 if nr == 1 else 88
    flat = [(ri, i, n) for ri, row in enumerate(rows) for i, n in enumerate(row["nodes"])]
    extras = [("mark", as_el(m)) for m in _lst(spec.get("mark"))] + [("cross", as_el(c)) for c in _lst(spec.get("cross"))] + \
             ([("cap", as_el(cap))] if cap else [])
    times = auto_times([n for _, _, n in flat] + [e for _, e in extras], 0.35, T - 1.5)
    nt = {(ri, i): times[k] for k, (ri, i, _) in enumerate(flat)}; et = times[len(flat):]
    put(im, card_sprite(1720, 960, 40), 960, 540)
    d = ImageDraw.Draw(im); title(im, spec, top, t=t)
    pos = {}
    for ri, row in enumerate(rows):
        n = len(row["nodes"]); xl, xr = (310, 1610) if not row.get("label") or nr == 1 else (400, 1540)
        xs = [960] if n == 1 else [xl + (xr - xl) * i / (n - 1) for i in range(n)]
        if n == 2: xs = [660, 1260]
        rr = int(r * (0.86 if n >= 5 else 1.0)); sp = (xs[1] - xs[0]) if n > 1 else 600
        for i, x in enumerate(xs): pos[(ri, i)] = (x, ys[ri], rr, sp)
    # кто погашен крестом (fade): узлы после стрелки/узла с крестом
    faded = {}
    for (kind, e), te in zip(extras, et):
        if kind == "cross" and e.get("fade"):
            ri = e.get("row", 0); i0 = e.get("arrow", e.get("node", 0)) + (1 if "arrow" in e else 0)
            for i in range(i0, len(rows[ri]["nodes"])): faded[(ri, i)] = max(faded.get((ri, i), 0), cl((t - te - 0.3) / 0.4))
            if e.get("fade") == "row":
                for i in range(len(rows[ri]["nodes"])): faded[(ri, i)] = max(faded.get((ri, i), 0), cl((t - te - 0.3) / 0.4))
    for ri, row in enumerate(rows):
        if row.get("label"):
            x0, y0 = pos[(ri, 0)][0] - pos[(ri, 0)][2], ys[ri] - r - 46; u = t - nt[(ri, 0)] + 0.2
            if u > 0:
                f = F(30, 900); w = d.textlength(row["label"], font=f)
                lay = cached(("rl", row["label"], THEME), lambda: _pill(row["label"], f, w, 52, PILL_BG, PILL_FG))
                put(im, lay, x0 + lay.width / 2 - 20, y0, alpha=cl(u / 0.25))
        for i, nd in enumerate(row["nodes"]):
            x, y, rr, sp = pos[(ri, i)]; u = t - nt[(ri, i)]; fd = faded.get((ri, i), 0)
            if i > 0:                                          # стрелка от предыдущего — рисуется прямо перед узлом
                xp = pos[(ri, i - 1)][0]; p = cl((u + 0.35) / 0.32)
                ac = tuple(int(a + (205 - a) * fd) for a in INK)
                arrow(d, xp + rr + 22, y, x - rr - 22, y, p, col=ac)
            if u <= 0: continue
            cam.at(nt[(ri, i)], x, y)
            c = colr(nd.get("c"), i + 3 * ri)
            put(im, circle_sprite(rr, c), x, y, scale=0.3 + 0.7 * ease_back(cl(u / 0.35)))
            if nd.get("icon"): put(im, icon(nd["icon"], int(rr * 1.4)), x, y, scale=0.2 + 0.8 * ease_back(cl((u - 0.08) / 0.35)), alpha=cl((u - 0.05) / 0.1))
            elif nd.get("sym"): put(im, tlay(nd["sym"], int(rr * 1.05), 900, WHITE), x, y, scale=0.3 + 0.7 * ease_back(cl((u - 0.08) / 0.35)))
            ul = cl((u - 0.12) / 0.3); fs = 46 if nr == 1 else 36
            lay = tlay(nd["t"], fits(nd["t"], sp - 40, fs, 800), 800, INK)
            ly = y + rr + (34 if nr == 1 else 22) + lay.height / 2
            put(im, lay, x, ly + 18 * (1 - ease_out(ul)), alpha=ul)
            if nd.get("sub"):
                ls = tlay(nd["sub"], fits(nd["sub"], sp - 40, 28, 700), 700, GREY)
                put(im, ls, x, ly + lay.height / 2 + 8 + ls.height / 2, alpha=cl((u - 0.3) / 0.3))
            if fd > 0:                                         # погашено: белая вуаль
                v = Image.new("RGBA", (2 * rr + 40, 2 * rr + 40), (0, 0, 0, 0)); ImageDraw.Draw(v).ellipse((0, 0, v.width - 1, v.height - 1), fill=CARD + (int(170 * fd),))
                put(im, v, x, y)
                vl = Image.new("RGBA", (int(sp - 20), lay.height + 20), CARD + (int(150 * fd),)); put(im, vl, x, ly)
            d = ImageDraw.Draw(im)
    for (kind, e), te in zip(extras, et):
        u = t - te
        if u <= 0: continue
        d = ImageDraw.Draw(im)
        if kind == "mark":
            k = e.get("node", 0); ri, i = (k if isinstance(k, (list, tuple)) else (0, k)); x, y, rr, sp = pos[(ri, i)]
            ring(d, x, y, rr + 30, u); cam.at(te, x, y)
            if e.get("t"):
                lay = tlay(e["t"], 34 if nr == 1 else 28, 800, RED)
                put(im, lay, x + rr * 0.5 + lay.width / 2, y - rr - 66, alpha=cl((u - 0.25) / 0.25))
        elif kind == "cross":
            ri = e.get("row", 0)
            if "arrow" in e:
                i = e["arrow"]; x = (pos[(ri, i)][0] + pos[(ri, i + 1)][0]) / 2; y = ys[ri]; s = 42
            else:
                i = e.get("node", 0); x, y, rr, _ = pos[(ri, i)]; s = rr * 0.75
            cross(d, x, y, s, u); cam.at(te, x, y)
            if e.get("t"):
                lay = cached(("xl", e["t"]), lambda: _pill(e["t"], F(28, 900), d.textlength(e["t"], font=F(28, 900)), 50, RED, WHITE))
                put(im, lay, x, y - (r + 56 if "node" in e else 82), alpha=cl((u - 0.25) / 0.25))
        elif kind == "cap":
            pill(im, 960, 932 if nr == 1 else 948, e["t"], u, bg=RED if e.get("c") == "red" else None); cam.at(te, 960, 760)


def _lst(x): return [] if x is None else (x if isinstance(x, list) else [x])


# ---------------------------------------------------------------- cols
def cols(im, spec, t, T, icon, cam, cur):
    C = [as_el(c) for c in spec["cols"]]; R = [as_el(r) for r in spec["rows"]]; n = len(C); cap = spec.get("caption")
    act = as_el(spec["active"]) if spec.get("active") else None
    els = C + R + ([act] if act else []) + ([as_el(cap)] if cap else [])
    ts = auto_times(els, 0.25, T - 1.5); tc, tr = ts[:n], ts[n:n + len(R)]; ta = ts[n + len(R)] if act else None; tcap = ts[-1] if cap else None
    title(im, spec, 100, t=t)
    cw = min(520, (1720 - (n - 1) * 46) / n); gx = (W - n * cw - (n - 1) * 46) / 2
    y0, y1 = 225, (900 if cap else 1030)
    step = (y1 - y0 - 262) / max(1, len(R))
    for k, c in enumerate(C):
        u = t - tc[k]
        if u <= 0: continue
        cx = gx + k * (cw + 46) + cw / 2; is_act = act is not None and act.get("col") == k and ta is not None and t >= ta
        lift = -26 * ease_out((t - ta) / 0.3) if is_act else 0; slide = 220 * (1 - ease_back(cl(u / 0.45)))
        cy0 = y0 + lift + slide
        put(im, card_sprite(cw, y1 - y0, 34), cx, cy0 + (y1 - y0) / 2, alpha=cl(u / 0.2))
        if is_act:
            put(im, card_sprite(cw, y1 - y0, 34, border=YEL), cx, cy0 + (y1 - y0) / 2, alpha=cl((t - ta) / 0.2))
        d = ImageDraw.Draw(im); col = colr(c.get("c"), k)
        put(im, circle_sprite(62, col), cx, cy0 + 102, scale=0.4 + 0.6 * ease_back(cl(u / 0.35)))
        if c.get("icon"): put(im, icon(c["icon"], 96), cx, cy0 + 102, scale=0.3 + 0.7 * ease_back(cl((u - 0.08) / 0.35)))
        put(im, tlay(c["t"], fits(c["t"], cw - 40, 40), 900, INK), cx, cy0 + 205)
        for j, rw in enumerate(R):
            ur = t - tr[j]
            if ur <= -0.0: continue
            yy = cy0 + 262 + step * (j + 0.5)
            ll = tlay(wrap(rw["t"], 30, 700, cw - 60), 30, 700, LABEL, 4)
            put(im, ll, cx, yy - 40 + (0 if ll.height < 50 else -10), alpha=cl(ur / 0.25))
            v = (rw.get("v") or [None] * n)[k] if k < len(rw.get("v") or []) else None; uc = ur - 0.12 * k
            if uc <= 0: continue
            if v in (0, 1, True, False):
                put(im, circle_sprite(38, GRN if v else RED), cx, yy + 38, scale=0.3 + 0.7 * ease_back(cl(uc / 0.3)))
                put(im, tlay("✓" if v else "✕", 46, 900, WHITE, face="dv"), cx, yy + 38, scale=0.3 + 0.7 * ease_back(cl(uc / 0.3)))
            elif v is not None:
                put(im, tlay(str(v), fits(str(v), cw - 60, 52), 900, INK), cx, yy + 34, scale=0.5 + 0.5 * ease_back(cl(uc / 0.3)))
        if is_act and act.get("t", "СЕЙЧАС СЮДА"):
            tx = act.get("t", "СЕЙЧАС СЮДА"); f = F(30, 900)
            lay = cached(("tag", tx), lambda: _pill(tx, f, ImageDraw.Draw(im).textlength(tx, font=f), 56, YEL, INK))
            put(im, lay, cx, cy0 - 4, scale=0.5 + 0.5 * ease_back(cl((t - ta) / 0.3)))
    for j in range(len(R)): cam.at(tr[j], 960, y0 + 262 + step * (j + 0.5))
    if ta is not None: cam.at(ta, gx + act.get("col", 0) * (cw + 46) + cw / 2, 540)
    if cap: pill(im, 960, 968, as_el(cap)["t"], t - tcap)


# ---------------------------------------------------------------- versus
def versus(im, spec, t, T, icon, cam, cur):
    Ls, Rs = as_el(spec["left"]), as_el(spec["right"]); cap = spec.get("caption"); win = as_el(spec["win"]) if spec.get("win") else None
    seq = []
    for s in (Ls, Rs):
        seq.append(s); seq += [as_el(x) for x in s.get("lines", [])]
        if s.get("res"): seq.append({"res": True, **({"at": s["res_at"]} if s.get("res_at") else {})})
    if win: seq.append(win)
    if cap: seq.append(as_el(cap))
    ts = auto_times(seq, 0.25, T - 1.5); it = iter(ts)
    title(im, spec, 100, t=t)
    y0, y1 = 210, (890 if cap else 1000); boxes = {"left": (180, 900), "right": (1020, 1740)}
    tl = {}
    for side, s in (("left", Ls), ("right", Rs)):
        tl[side] = {"card": next(it), "lines": [next(it) for _ in s.get("lines", [])], "res": next(it) if s.get("res") else None}
    tw = next(it) if win else None; tcap = next(it) if cap else None
    for side, s in (("left", Ls), ("right", Rs)):
        x0, x1 = boxes[side]; cx = (x0 + x1) / 2; cw = x1 - x0; u = t - tl[side]["card"]
        if u <= 0: continue
        cam.at(tl[side]["card"], cx, 560)
        won = win is not None and tw is not None and t >= tw and win.get("side") == side
        lost = win is not None and tw is not None and t >= tw and win.get("side") != side
        lift = -22 * ease_out((t - tw) / 0.3) if won else 0
        dx = (-1 if side == "left" else 1) * 500 * (1 - ease_back(cl(u / 0.45)))
        put(im, card_sprite(cw, y1 - y0, 34), cx + dx, (y0 + y1) / 2 + lift, alpha=cl(u / 0.2))
        if won: put(im, card_sprite(cw, y1 - y0, 34, border=YEL), cx + dx, (y0 + y1) / 2 + lift, alpha=cl((t - tw) / 0.2))
        col = colr(s.get("c"), 0 if side == "left" else 2); yy = y0 + lift
        put(im, circle_sprite(66, col), cx + dx, yy + 110, scale=0.4 + 0.6 * ease_back(cl(u / 0.35)))
        if s.get("icon"): put(im, icon(s["icon"], 104), cx + dx, yy + 110, scale=0.3 + 0.7 * ease_back(cl((u - 0.08) / 0.35)))
        put(im, tlay(s["t"], fits(s["t"], cw - 60, 46), 900, INK), cx + dx, yy + 222)
        for j, (ln, tj) in enumerate(zip(s.get("lines", []), tl[side]["lines"])):
            ul = t - tj
            if ul <= 0: continue
            txt = as_el(ln)["t"]; ly = yy + 315 + j * 80
            d = ImageDraw.Draw(im); d.ellipse((x0 + dx + 50, ly - 10, x0 + dx + 70, ly + 10), fill=col)
            lay = tlay(wrap(txt, 37, 700, cw - 130), 37, 700, INK, 2, align="left")
            put(im, lay, x0 + dx + 90 + lay.width / 2, ly + 14 * (1 - ease_out(cl(ul / 0.3))), alpha=cl(ul / 0.25))
        if s.get("res") and tl[side]["res"] is not None and t > tl[side]["res"]:
            ur = t - tl[side]["res"]; rc = colr(s.get("res_c", "ink"))
            put(im, tlay(s["res"], fits(s["res"], cw - 80, 84), 900, rc), cx + dx, y1 + lift - 85, scale=0.5 + 0.5 * ease_back(cl(ur / 0.3)))
        if lost:
            v = Image.new("RGBA", (int(cw + 10), int(y1 - y0 + 10)), (0, 0, 0, 0))
            ImageDraw.Draw(v).rounded_rectangle((0, 0, v.width - 1, v.height - 1), 36, fill=CARD + (int(150 * cl((t - tw) / 0.35)),))
            put(im, v, cx, (y0 + y1) / 2)
        if won:
            tx = win.get("t", "ЛУЧШЕ"); f = F(30, 900)
            lay = cached(("wtag", tx), lambda: _pill(tx, f, ImageDraw.Draw(im).textlength(tx, font=f), 56, GRN, WHITE))
            put(im, lay, cx, y0 + lift - 4, scale=0.5 + 0.5 * ease_back(cl((t - tw) / 0.3)))
    ur = t - tl["right"]["card"]
    if ur > 0:                                                 # «VS» между карточками
        vs = cached("vs", lambda: _vs()); put(im, vs, 960, (y0 + y1) / 2, scale=0.3 + 0.7 * ease_back(cl(ur / 0.35)))
    if tw is not None and t >= tw: cam.at(tw, (sum(boxes[win.get("side", "left")]) / 2), 560)
    if cap: pill(im, 960, 962, as_el(cap)["t"], t - tcap)


def _vs():
    s = circle_sprite(62, (20, 20, 24)).copy(); ImageDraw.Draw(s).text((s.width / 2, s.height / 2), "VS", font=F(46, 900), fill=YEL, anchor="mm"); return s


# ---------------------------------------------------------------- formula
def formula(im, spec, t, T, icon, cam, cur):
    R = [as_el(r) for r in spec["rows"]]; cap = spec.get("caption")
    ts = auto_times(R + ([as_el(cap)] if cap else []), 0.45, T - 1.5)
    y1 = 850 if cap else 960; put(im, card_sprite(1320, y1 - 110, 40), 960, (110 + y1) / 2)
    title(im, spec, 200, maxw=1180, size=56, t=t)
    n = len(R); top = 320 if spec.get("title") else 230; step = min(130, (y1 - 90 - top) / max(1, n))
    d = ImageDraw.Draw(im)
    for j, (r, tj) in enumerate(zip(R, ts)):
        u = t - tj
        if u <= 0: continue
        y = top + step * j + (24 if r.get("res") else 0)
        if r.get("res"):                                       # черта перед итогом
            p = ease_out(cl(u / 0.25)); d.line((400, y - step / 2 + 4, 400 + 1120 * p, y - step / 2 + 4), fill=INK, width=5)
        cam.at(tj, 960, y)
        lab = r.get("t", ""); ll = tlay(lab, 44 if r.get("res") else 40, 800, INK if r.get("res") else LABEL)
        put(im, ll, 400 + ll.width / 2, y, alpha=cl(u / 0.2))
        v = str(r.get("v", "")); dur = max(0.3, len(v) * 0.04); nch = int(len(v) * cl((u - 0.1) / dur))
        fv = F(76 if r.get("res") else 64, 900); vc = colr(r.get("c", "ink"))
        full_w = d.textlength(v, font=fv); xr = 1520
        if r.get("res") and u > 0.1 + dur:                    # жёлтый маркер под итогом
            hp = ease_out(cl((u - 0.1 - dur) / 0.35))
            bx = (xr - full_w - 22, y - fv.size * 0.55, xr - full_w - 22 + (full_w + 44) * hp, y + fv.size * 0.6)
            hl_rect(im, bx, YEL, 255 if THEME == "light" else 70); d = ImageDraw.Draw(im)
        d.text((xr - full_w, y), v[:nch], font=fv, fill=vc, anchor="lm")
        if r.get("res") and spec.get("cursor", True):             # курсор наводится на итог → зелёная рамка (как у Боша)
            tc = tj + 0.1 + dur + 0.9; cur.go(tc, xr - full_w / 2, y + 8)
            if t >= tc:
                g = ease_back(cl((t - tc) / 0.3)); pw, ph = (full_w + 70) * (0.9 + 0.1 * g), fv.size * 1.5 * (0.9 + 0.1 * g); cx_ = xr - full_w / 2
                d.rounded_rectangle((cx_ - pw / 2, y - ph / 2 + 4, cx_ + pw / 2, y + ph / 2 + 4), 16, outline=GRN, width=8)
        if nch < len(v) or (u < dur + 0.6 and j == max(i for i, tt in enumerate(ts[:n]) if t > tt)):
            if int(t * 3.2) % 2 == 0 or nch < len(v):          # курсор-каретка
                cx = xr - full_w + d.textlength(v[:nch], font=fv) + 8; d.rectangle((cx, y - fv.size * 0.45, cx + 6, y + fv.size * 0.45), fill=INK)
    if cap: pill(im, 960, 935, as_el(cap)["t"], t - ts[-1], bg=RED if as_el(cap).get("c") == "red" else None)


# ---------------------------------------------------------------- steps (шаги 1→2→3, камера переезжает)
def steps(im, spec, t, T, icon, cam, cur):
    S = [as_el(x) for x in spec["steps"]]; n = len(S); cap = spec.get("caption")
    ts = auto_times(S + ([as_el(cap)] if cap else []), 0.3, T - 1.5)
    t_over = ts[n] if cap else min(T - 1.0, ts[n - 1] + 1.2)       # в конце камера отъезжает и показывает все шаги
    cam.z0, cam.pan, cam.drift = 1.15, 0.45, 0.0
    title(im, spec, 105, t=t)
    gap = 80; cw = min(400, (1720 - (n - 1) * gap) / n); ch = 560; y0 = 250; gx = (W - n * cw - (n - 1) * gap) / 2
    xs = [gx + i * (cw + gap) + cw / 2 for i in range(n)]; cy = y0 + ch / 2
    cur_i = max([i for i in range(n) if t >= ts[i]], default=-1)
    for i, st in enumerate(S):
        if i > 0:
            p = cl((t - ts[i] + 0.4) / 0.35); d = ImageDraw.Draw(im)
            arrow(d, xs[i - 1] + cw / 2 + 12, cy, xs[i] - cw / 2 - 12, cy, p, w=7, head=24)
        u = t - ts[i]
        if u <= 0: continue
        act = (i == cur_i) and t < t_over
        sc = (0.6 + 0.4 * ease_back(cl(u / 0.4))) * (1 + 0.05 * (smooth(u / 0.3) if act else 0))
        put(im, card_sprite(cw, ch, 34, border=YEL if act else None), xs[i], cy, scale=sc, alpha=cl(u / 0.2))
        col = colr(st.get("c"), i); oy = (1 - sc) * 0                 # содержимое карточки
        put(im, circle_sprite(70, col), xs[i], y0 + 130, scale=sc)
        if st.get("icon"): put(im, icon(st["icon"], 108), xs[i], y0 + 130, scale=sc * (0.3 + 0.7 * ease_back(cl((u - 0.1) / 0.35))))
        nb = cached(("num", i + 1, THEME), lambda: _num(i + 1)); put(im, nb, xs[i] - cw / 2 + 52, y0 + 52, scale=sc)
        lt = tlay(wrap(st["t"], 42, 900, cw - 50), 42, 900, INK, 4); put(im, lt, xs[i], y0 + 250 + lt.height / 2, alpha=cl((u - 0.15) / 0.25))
        if st.get("sub"):
            ls = tlay(wrap(st["sub"], 30, 700, cw - 60), 30, 700, LABEL, 6); put(im, ls, xs[i], y0 + 280 + lt.height + ls.height / 2, alpha=cl((u - 0.3) / 0.3))
        if not act and t < t_over and i < cur_i:                       # пройденные шаги бледнее
            v = Image.new("RGBA", (int(cw), int(ch)), (0, 0, 0, 0)); ImageDraw.Draw(v).rounded_rectangle((0, 0, v.width - 1, v.height - 1), 34, fill=VEIL + (int(150 * cl((t - ts[i + 1]) / 0.3))))
            put(im, v, xs[i], cy)
        cam.at(ts[i], xs[i], cy - 50)
    cam.at(t_over, W / 2, H / 2, z=1.02)
    if cap: pill(im, 960, 960, as_el(cap)["t"], t - ts[n])


def _num(k):
    s = circle_sprite(34, PILL_BG).copy(); ImageDraw.Draw(s).text((s.width / 2, s.height / 2 + 1), str(k), font=F(38, 900), fill=PILL_FG, anchor="mm"); return s


# ---------------------------------------------------------------- story (график-история, рисуется сам)
def _catmull(pts, k=14):
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for j in range(k):
            u = j / k; u2, u3 = u * u, u * u * u
            out.append((0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * u + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3),
                        0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * u + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3), i + u))
    out.append((pts[-1][0], pts[-1][1], len(pts) - 1)); return out


def story(im, spec, t, T, icon, cam, cur):
    P = spec["points"]; N = len(P); notes = [as_el(x) for x in spec.get("notes", [])]; cap = spec.get("caption")
    put(im, card_sprite(1720, 960, 40), 960, 540); title(im, spec, 150, t=t)
    x0, x1, y0, y1 = 230, 1690, 290, (800 if cap else 880)
    lo, hi = min(P), max(P); pad = (hi - lo) * 0.12 or 1; lo, hi = lo - pad, hi + pad
    pts = [(x0 + (x1 - x0) * i / (N - 1), y1 - (y1 - y0) * (v - lo) / (hi - lo)) for i, v in enumerate(P)]
    d = ImageDraw.Draw(im)
    for k in range(5): yy = y0 + (y1 - y0) * k / 4; d.line((x0, yy, x1, yy), fill=GRID, width=2)
    for i, xl in (spec.get("x") or {}).items() if isinstance(spec.get("x"), dict) else enumerate(spec.get("x") or []):
        if xl: d.text((pts[int(i)][0], y1 + 34), str(xl), font=F(28, 700), fill=GREY, anchor="mm")
    nt = auto_times(notes + ([as_el(cap)] if cap else []), 0.9, T - 1.5, clamp=False)
    # голова линии доходит до точки заметки ровно к её времени
    tl_ = nt[len(notes) - 1] if notes else 0.3
    t_end = max(tl_ + 0.8, min(T - 1.2, tl_ + 2.0)) if notes and notes[-1]["i"] < N - 1 else (T - 1.5 if not notes else tl_)
    anchors = sorted([(0.3, 0.0)] + [(nt[k], float(n["i"])) for k, n in enumerate(notes)] + [(t_end, float(N - 1))])
    anchors = [a for a in anchors if a[0] <= T]
    def s_at(tt):
        if tt <= anchors[0][0]: return 0.0
        for (ta, sa), (tb, sb) in zip(anchors, anchors[1:]):
            if tt < tb: return sa + (sb - sa) * smooth((tt - ta) / max(0.01, tb - ta)) if sb >= sa else sa
        return anchors[-1][1]
    sh = s_at(t); dense = [p for p in _catmull(pts) if p[2] <= sh]
    if sh > 0 and dense:
        head = min(_catmull(pts, 60), key=lambda p: abs(p[2] - sh)); line = [(x, y) for x, y, _ in dense] + [(head[0], head[1])]
        fill = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(fill).polygon(line + [(line[-1][0], y1), (line[0][0], y1)], fill=(60, 110, 220, 34))
        im.alpha_composite(fill); d = ImageDraw.Draw(im)
        if len(line) > 1: d.line(line, fill=LINE, width=10, joint="curve")
        hx, hy = line[-1]; d.ellipse((hx - 15, hy - 15, hx + 15, hy + 15), fill=YEL, outline=LINE, width=5)
        cam.at(0.3, hx, hy)
    for k, n in enumerate(notes):
        u = t - nt[k]
        if u <= 0: continue
        i = int(n["i"]); x, y = pts[i]; c = colr(n.get("c"), 3 if n.get("c") is None else 0)
        up = n.get("up", not ((i == 0 or P[i] <= P[i - 1]) and (i == N - 1 or P[i] <= P[i + 1])))   # подпись снизу только у впадин
        d = ImageDraw.Draw(im); g = ease_back(cl(u / 0.3)); r = 16 * g
        d.ellipse((x - r - 6, y - r - 6, x + r + 6, y + r + 6), fill=CARD); d.ellipse((x - r, y - r, x + r, y + r), fill=c)
        f = F(34, 900); w = d.textlength(n["t"], font=f); lay = cached(("note", n["t"], c), lambda: _pill(n["t"], f, w, 64, c, WHITE))
        ly = y - 95 if up else y + 95; d.line((x, y + (-24 if up else 24), x, ly + (28 if up else -28)), fill=c, width=4)
        put(im, lay, min(max(x, 140 + lay.width / 2), 1780 - lay.width / 2), ly + 20 * (1 - ease_out(cl(u / 0.3))) * (1 if up else -1), alpha=cl(u / 0.2))
        cam.at(nt[k], x, y)
    if cap: pill(im, 960, 935, as_el(cap)["t"], t - nt[-1])


# ---------------------------------------------------------------- bars (столбики растут по одному; минус — вниз)
def bars(im, spec, t, T, icon, cam, cur):
    Bs = [as_el(b) for b in spec["bars"]]; n = len(Bs); cap = spec.get("caption"); hl = as_el(spec["hi"]) if spec.get("hi") else None
    ts = auto_times(Bs + ([hl] if hl else []) + ([as_el(cap)] if cap else []), 0.35, T - 1.5)
    put(im, card_sprite(1720, 960, 40), 960, 540); title(im, spec, 150, t=t)
    vals = [b["v"] for b in Bs]; hi_, lo_ = max(0, max(vals)), min(0, min(vals)); rng = (hi_ - lo_) or 1
    x0, x1, y0, y1 = 250, 1670, (400 if hl else 320), (790 if cap else 860) - (60 if lo_ < 0 else 0)
    zy = y0 + (y1 - y0) * hi_ / rng; d = ImageDraw.Draw(im); d.line((x0 - 20, zy, x1 + 20, zy), fill=GREY, width=4)
    slot = (x1 - x0) / n; bw = min(190, slot * 0.6); unit = spec.get("unit", ""); signed = lo_ < 0 or spec.get("signed")
    th = ts[n] if hl else None
    for i, b in enumerate(Bs):
        u = t - ts[i]; cx = x0 + slot * (i + 0.5); d = ImageDraw.Draw(im)
        d.text((cx, y1 + (42 if lo_ >= 0 else 100)), str(b.get("t", "")), font=F(32, 800), fill=LABEL, anchor="mm")
        if u <= 0: continue
        g = ease_back(cl(u / 0.55)); v = b["v"]; hpx = (y1 - y0) * abs(v) / rng * g
        c = colr(b.get("c")) if b.get("c") else (GRN if v >= 0 else RED)
        pale = hl is not None and t >= th and hl.get("i") != i
        if pale: c = tuple(int(a + (232 - a) * 0.6 * cl((t - th) / 0.3)) for a in c)
        top, bot = (zy - hpx, zy) if v >= 0 else (zy, zy + hpx)
        if hpx > 2: d.rounded_rectangle((cx - bw / 2, top, cx + bw / 2, bot), 14, fill=c)
        vv = v * ease_out(cl(u / 0.55)); txt = b.get("label") if (b.get("label") and u > 0.55) else (f"{vv:+.0f}{unit}" if signed else f"{vv:.0f}{unit}").replace("-", "−")
        ly = top - 40 if v >= 0 else bot + 40
        put(im, tlay(txt, 46, 900, INK if not pale else GREY), cx, ly, alpha=cl(u / 0.2))
        cam.at(ts[i], cx, (top + bot) / 2)
    if hl is not None:
        i = hl.get("i", n - 1); cx = x0 + slot * (i + 0.5); v = Bs[i]["v"]; hpx = (y1 - y0) * abs(v) / rng
        tip = zy - hpx - 40 if v >= 0 else zy + hpx + 40
        if hl.get("t") and t >= th:
            f = F(30, 900); lay = cached(("btag", hl["t"]), lambda: _pill(hl["t"], f, ImageDraw.Draw(im).textlength(hl["t"], font=f), 56, YEL, INK))
            put(im, lay, cx, tip + (-62 if v >= 0 else 62), scale=0.5 + 0.5 * ease_back(cl((t - th) / 0.3)))
        cur.go(th, cx + 10, tip + (10 if v >= 0 else -10)); cam.at(th, cx, zy)
    if cap: pill(im, 960, 935, as_el(cap)["t"], t - ts[-1])


# ---------------------------------------------------------------- dots (сетка кружков краснеет/зеленеет)
def dots(im, spec, t, T, icon, cam, cur):
    N = spec.get("n", 100); nc = spec.get("cols", 20 if N >= 60 else 10); nr = math.ceil(N / nc); G = [as_el(g) for g in spec["groups"]]; cap = spec.get("caption")
    ts = auto_times(G + ([as_el(cap)] if cap else []), 1.3, T - 1.5, clamp=False)
    put(im, card_sprite(1720, 960, 40), 960, 540); title(im, spec, 150, t=t)
    gx0, gx1, gy0, gy1 = 190, 1150, 280, (800 if cap else 880)
    cell = min((gx1 - gx0) / nc, (gy1 - gy0) / nr); r = cell * 0.38; ox = gx0 + ((gx1 - gx0) - cell * nc) / 2; oy = gy0 + ((gy1 - gy0) - cell * nr) / 2
    colmap, start = {}, 0
    for k, g in enumerate(G):
        per = min(0.012, 0.9 / max(1, g["k"]))
        for j in range(g["k"]): colmap[start + j] = (k, ts[k] + per * j)
        start += g["k"]
    d = ImageDraw.Draw(im)
    for idx in range(N):
        ta = 0.15 + idx * min(0.006, 0.6 / N); u = t - ta
        if u <= 0: continue
        x = ox + cell * (idx % nc + 0.5); y = oy + cell * (idx // nc + 0.5); c = DOT; s = ease_back(cl(u / 0.25))
        if idx in colmap and t >= colmap[idx][1]:
            k, tc = colmap[idx]; c = colr(G[k].get("c"), k); s = 1 + 0.25 * (1 - ease_out(cl((t - tc) / 0.3)))
        rr = r * s; d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=c)
    ly = 330
    for k, g in enumerate(G):                                          # легенда справа: число набегает
        u = t - ts[k]
        if u <= 0: continue
        c = colr(g.get("c"), k); v = int(round(g["k"] * ease_out(cl(u / 0.9))))
        put(im, tlay(str(v), 120, 900, c), 1290 + tlay(str(v), 120, 900, c).width / 2, ly + 60, alpha=cl(u / 0.2))
        lt = tlay(wrap(g.get("t", ""), 36, 800, 330), 36, 800, INK, 4, align="left")
        put(im, lt, 1300 + lt.width / 2, ly + 160 + lt.height / 2 - 18, alpha=cl((u - 0.2) / 0.3))
        ly += 230 + max(0, lt.height - 50); cam.at(ts[k], 900, 540)
    if cap: pill(im, 960, 935, as_el(cap)["t"], t - ts[-1])


# ---------------------------------------------------------------- table (тепловая таблица, курсор подсвечивает клетки)
def _num_of(s):
    import re
    m = re.search(r"[-+−]?\d+(?:[.,]\d+)?", str(s).replace(" ", ""))
    return float(m.group(0).replace("−", "-").replace(",", ".")) if m else None


def table(im, spec, t, T, icon, cam, cur):
    head = spec.get("head"); rows = spec["rows"]; HL = [as_el(h) for h in spec.get("hi", [])]; cap = spec.get("caption")
    nR, nC = len(rows), len(rows[0]); ts = auto_times(HL + ([as_el(cap)] if cap else []), 1.4, T - 1.5, clamp=False)
    put(im, card_sprite(1720, 960, 40), 960, 540); title(im, spec, 150, t=t)
    x0, x1, top, bot = 220, 1700, 250, (830 if cap else 920)
    nrows = nR + (1 if head else 0); rh = min(104, (bot - top) / nrows); top = top + ((bot - top) - rh * nrows) / 2
    wts = [1.5] + [1.0] * (nC - 1); tw = sum(wts); cx = []; acc = x0
    for w_ in wts: cx.append((acc, acc + (x1 - x0) * w_ / tw)); acc += (x1 - x0) * w_ / tw
    d = ImageDraw.Draw(im); y = top
    if head:
        if t > 0.15:
            for j, h in enumerate(head): d.text(((cx[j][0] + 30) if j == 0 else sum(cx[j]) / 2, y + rh / 2), str(h), font=F(32, 800), fill=GREY, anchor="lm" if j == 0 else "mm")
            d.line((x0, y + rh - 2, x1, y + rh - 2), fill=LINE, width=4)
        y += rh
    vals = [_num_of(c) for row in rows for c in row[1:]]; mx = max([abs(v) for v in vals if v is not None] or [1])
    hi_cells = {}
    for k, h in enumerate(HL): hi_cells[tuple(h["cell"])] = (k, ts[k])
    for i, row in enumerate(rows):
        u = t - (0.25 + i * 0.12)
        if u <= 0: y += rh; continue
        a = cl(u / 0.25); d = ImageDraw.Draw(im)
        for j, c in enumerate(row):
            xa, xb = cx[j]; v = _num_of(c) if j else None
            if spec.get("heat", True) and v is not None and v != 0:
                base = (22, 150, 70) if v > 0 else (225, 29, 46); al = int((40 + 90 * min(1, abs(v) / mx)) * a)
                lay = Image.new("RGBA", (int(xb - xa - 10), int(rh - 10)), base + (al,)); im.alpha_composite(lay, (int(xa + 5), int(y + 5)))
            if (i, j) in hi_cells and t >= hi_cells[(i, j)][1]:
                k, th = hi_cells[(i, j)]; g = ease_back(cl((t - th) / 0.3)); hc = colr(HL[k].get("c"), 3 if (v or 0) < 0 else 1)
                pw, ph = (xb - xa - 8) * (0.85 + 0.15 * g), (rh - 8) * (0.85 + 0.15 * g); mxc, myc = (xa + xb) / 2, y + rh / 2
                d = ImageDraw.Draw(im); d.rounded_rectangle((mxc - pw / 2, myc - ph / 2, mxc + pw / 2, myc + ph / 2), 14, fill=hc)
            d = ImageDraw.Draw(im); hot = (i, j) in hi_cells and t >= hi_cells[(i, j)][1]
            d.text(((xa + 30) if j == 0 else (xa + xb) / 2, y + rh / 2), str(c).replace("-", "−") if j else str(c), font=F(40 if j else 38, 900 if j else 800), fill=WHITE if hot else INK, anchor="lm" if j == 0 else "mm")
        d.line((x0, y + rh, x1, y + rh), fill=GRID, width=2); y += rh
    yb = top + (rh if head else 0)
    for k, h in enumerate(HL):
        i, j = h["cell"]; mxc, myc = sum(cx[j]) / 2, yb + rh * (i + 0.5); cur.go(ts[k], mxc + 18, myc + 8); cam.at(ts[k], mxc, myc)
        if h.get("t") and t >= ts[k]:
            f = F(28, 900); lay = cached(("ttag", h["t"], THEME), lambda: _pill(h["t"], f, ImageDraw.Draw(im).textlength(h["t"], font=f), 52, PILL_BG, PILL_FG))
            xa_ = cx[j][0]; put(im, lay, xa_ - 16 - lay.width / 2 + 20, myc, alpha=cl((t - ts[k] - 0.2) / 0.25))
    if cap: pill(im, 960, 960, as_el(cap)["t"], t - ts[-1])


# ---------------------------------------------------------------- checklist / sticky / define
def checklist(im, spec, t, T, icon, cam, cur):
    It = [as_el(x) for x in spec["items"]]; n = len(It); cap = spec.get("caption")
    ts = auto_times(It + ([as_el(cap)] if cap else []), 0.45, T - 1.5)
    yb = 850 if cap else 950; put(im, card_sprite(1200, yb - 120, 40), 960, (120 + yb) / 2); title(im, spec, 210, maxw=1080, size=58, t=t)
    top = 330 if spec.get("title") else 220; step = min(120, (yb - 60 - top) / max(1, n))
    for k, it in enumerate(It):
        u = t - ts[k]
        if u <= 0: continue
        y = top + step * (k + 0.5); bx = 470; d = ImageDraw.Draw(im)
        put(im, cached(("cb", THEME), lambda: _cbox()), bx, y, scale=0.5 + 0.5 * ease_back(cl(u / 0.3)))
        lt = tlay(it["t"], fits(it["t"], 880, 50, 900), 900, INK); put(im, lt, bx + 70 + lt.width / 2, y, alpha=cl((u - 0.1) / 0.25))
        ok = it.get("ok", True); p = cl((u - 0.35) / 0.3); d = ImageDraw.Draw(im)
        if ok is True and p > 0:
            a, b_, c = (bx - 20, y + 2), (bx - 5, y + 18), (bx + 26, y - 22)
            if p < 0.4: d.line((a, (a[0] + (b_[0] - a[0]) * p / 0.4, a[1] + (b_[1] - a[1]) * p / 0.4)), fill=GRN, width=10)
            else: q = (p - 0.4) / 0.6; d.line((a, b_, (b_[0] + (c[0] - b_[0]) * q, b_[1] + (c[1] - b_[1]) * q)), fill=GRN, width=10, joint="curve")
        elif ok is False and p > 0:
            cross(d, bx, y, 17, (u - 0.35), w=9)
            if p >= 1: lt2 = d.textlength(it["t"], font=F(fits(it["t"], 880, 50, 900), 900)); q = ease_out(cl((u - 0.7) / 0.3)); d.line((bx + 66, y + 3, bx + 66 + (lt2 + 10) * q, y + 3), fill=RED, width=8)
        cam.at(ts[k], 960, y)
    if cap: pill(im, 960, 935, as_el(cap)["t"], t - ts[-1], bg=RED if as_el(cap).get("c") == "red" else None)


def _cbox():
    s = Image.new("RGBA", (80, 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((8, 8, 72, 72), 14, fill=CARD, outline=LINE, width=5); return s


def sticky(im, spec, t, T, icon, cam, cur):
    title(im, spec, 120, t=t)
    lay = cached(("sticky", spec["t"], spec.get("sub")), lambda: _sticky(spec["t"], spec.get("sub")))
    u = t - 0.15
    if u <= 0: return
    s = 1.35 - 0.35 * ease_out(cl(u / 0.3)); rot = -3 + 4 * (1 - ease_back(cl(u / 0.45)))
    l = lay.resize((int(lay.width * s), int(lay.height * s)), Image.BILINEAR).rotate(rot, expand=True, resample=Image.BICUBIC)
    put(im, l, 960, 570, alpha=cl(u / 0.15)); cam.at(0.2, 960, 560)


def _sticky(text, sub):
    w, h = 900, 620; P = 50; im = Image.new("RGBA", (w + 2 * P, h + 2 * P), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).polygon([(P + 10, P + 24), (P + w - 4, P + 18), (P + w + 8, P + h + 26), (P + 18, P + h + 18)], fill=(0, 0, 0, 70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16))); d = ImageDraw.Draw(im); d.rectangle((P, P, P + w, P + h), fill=(255, 224, 80))
    d.polygon([(P + w - 70, P + h), (P + w, P + h - 70), (P + w, P + h)], fill=(232, 196, 50))     # загнутый уголок
    tape = Image.new("RGBA", (220, 56), (255, 255, 255, 150)); im.alpha_composite(tape.rotate(-4, expand=True), (int(P + w / 2 - 115), P - 30))
    sz = fits(wrap(text, 70, 900, w - 140), w - 140, 70); body = wrap(text, sz, 900, w - 140)
    lt = tlay(body, sz, 900, (14, 14, 16), 14); ls = tlay(wrap(sub, 36, 700, w - 160), 36, 700, (90, 72, 10), 6) if sub else None
    hh = lt.height + (ls.height + 30 if ls else 0); y = P + h / 2 - hh / 2
    im.alpha_composite(lt, (int(P + w / 2 - lt.width / 2), int(y)))
    if ls: im.alpha_composite(ls, (int(P + w / 2 - ls.width / 2), int(y + lt.height + 30)))
    return im


def define(im, spec, t, T, icon, cam, cur):
    ex = spec.get("ex"); yb = 900; put(im, card_sprite(1360, yb - 170, 40), 960, (170 + yb) / 2)
    dfn = as_el(spec["t"]); ts = auto_times([dfn] + ([as_el(ex)] if ex else []), 0.9, T - 1.8, clamp=False)
    d = ImageDraw.Draw(im); u = t - 0.15
    if u > 0:
        if spec.get("icon"): put(im, circle_sprite(62, colr(spec.get("c"), 0)), 1500, 290, scale=0.4 + 0.6 * ease_back(cl(u / 0.35))); put(im, icon(spec["icon"], 96), 1500, 290, scale=0.3 + 0.7 * ease_back(cl((u - 0.08) / 0.35)))
        put(im, tlay("ЧТО ТАКОЕ", 30, 800, GREY), 380 + tlay("ЧТО ТАКОЕ", 30, 800, GREY).width / 2, 255, alpha=cl(u / 0.2))
        lt = tlay(spec["term"], fits(spec["term"], 1000, 100), 900, INK); tw_ = lt.width
        hp = ease_out(cl((u - 0.3) / 0.4)); d = ImageDraw.Draw(im)
        if hp > 0: hl_rect(im, (372, 330 + lt.height * 0.25, 372 + (tw_ + 16) * hp, 330 + lt.height * 0.95), YEL, 255 if THEME == "light" else 80); d = ImageDraw.Draw(im)
        put(im, lt, 380 + tw_ / 2, 330 + lt.height / 2, alpha=cl(u / 0.2))
    tdef = ts[0]; body = wrap(dfn["t"], 46, 700, 1150); nch = int(len(body) * cl((t - tdef) / max(0.5, len(body) * 0.028)))
    if t > tdef:
        part = body[:nch]; d = ImageDraw.Draw(im); d.multiline_text((380, 480), part, font=F(46, 700), fill=INK, spacing=14)
        cam.at(tdef, 960, 560)
    if ex and t > ts[1]:
        u = t - ts[1]; e = as_el(ex)["t"]; lay = cached(("ex", e, THEME), lambda: _exbox(e)); put(im, lay, 960, yb - 40 - lay.height / 2 + 30 * (1 - ease_out(cl(u / 0.3))), alpha=cl(u / 0.25))
        cam.at(ts[1], 960, 760)


def _exbox(e):
    body = wrap(e, 38, 700, 1100); lt = tlay(body, 38, 700, INK, 10, align="left"); w, h = 1220, lt.height + 110
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, w - 1, h - 1), 24, fill=SOFT)
    d.rounded_rectangle((0, 0, 14, h - 1), 7, fill=YEL); d.text((44, 30), "ПРИМЕР", font=F(26, 900), fill=GREY)
    im.alpha_composite(lt, (44, 66)); return im


KINDS = {"chain": chain, "cols": cols, "versus": versus, "formula": formula, "steps": steps, "story": story, "bars": bars,
         "dots": dots, "table": table, "checklist": checklist, "sticky": sticky, "define": define}


def frame(bg, spec, t, T, icon):
    """Кадр схемы в момент t (сек от начала куска)."""
    set_theme()
    im = bg.copy().convert("RGBA"); cam = Cam(T); cur = Cur()
    KINDS[spec.get("kind", "chain")](im, spec, t, T, icon, cam, cur)
    if spec.get("cursor", True) is not False: cur.draw(im, t)
    return cam.apply(im, t) if spec.get("cam", True) else im


def resolve(q, word_time, line, tp):
    """"at": "слово" у вложенных элементов → "_at" (сек от начала куска). word_time(line, q) — сек от начала ролика."""
    def walk(x, depth):
        if isinstance(x, dict):
            if depth and "at" in x:
                a = x["at"]; x["_at"] = (word_time(line, a) - tp - 0.05) if isinstance(a, str) else float(a)
            for k, v in x.items():
                if k not in ("stamp",): walk(v, depth + 1)
        elif isinstance(x, list):
            for v in x: walk(v, depth + 1)
    walk(q, 0); return q


# ---------------------------------------------------------------- демо
DEMO = [
    (8.0, {"kind": "chain", "title": "Почему биткоин падает, когда ФРС держит ставку",
           "nodes": [{"t": "ФРС держит\nставку", "icon": "lock", "c": "blue"}, {"t": "Доллар\nдорожает", "icon": "dollar", "c": "green"},
                     {"t": "Фонды уходят\nиз риска", "icon": "moneybag", "c": "orange"}, {"t": "Биткоин\nпадает", "icon": "bear", "c": "red"}],
           "mark": {"node": 1, "t": "индекс доллара ↑"}, "caption": "Дорогие деньги = дешёвая крипта"}),
    (9.0, {"kind": "chain", "title": "Как новичок теряет деньги — и как без этого",
           "rows": [{"label": "НОВИЧОК", "nodes": [{"t": "Видит рост", "icon": "rocket", "c": "green"}, {"t": "Покупает на хаях", "icon": "fire", "c": "orange"},
                                                  {"t": "Продаёт в минус", "icon": "bear", "c": "red"}]},
                    {"label": "С ПЛАНОМ", "nodes": [{"t": "Видит рост", "icon": "rocket", "c": "green"}, {"t": "Ждёт отката", "icon": "clock", "c": "blue"},
                                                   {"t": "Вход у уровня + стоп", "icon": "target", "c": "teal"}]}],
           "cross": {"row": 0, "arrow": 0, "t": "ошибка", "fade": True}}),
    (8.5, {"kind": "cols", "title": "Куда бегут деньги, когда ставка высокая",
           "cols": [{"t": "Облигации США", "icon": "shield", "c": "blue"}, {"t": "Акции роста", "icon": "rocket", "c": "orange"},
                    {"t": "Биткоин", "icon": "coin_btc", "c": "red"}],
           "rows": [{"t": "Платят процент без риска", "v": [1, 0, 0]}, {"t": "Выигрывают от высокой ставки", "v": [1, 0, 0]},
                    {"t": "Растут, когда ставку снижают", "v": [0, 1, 1]}],
           "active": {"col": 0, "t": "СЕЙЧАС СЮДА"}}),
    (9.0, {"kind": "versus", "title": "Купить всё сразу или частями?",
           "left": {"t": "Всё сразу", "icon": "money", "c": "orange", "lines": ["Одна цена входа", "Можно попасть на хай", "Нервы на пределе"], "res": "риск выше", "res_c": "red"},
           "right": {"t": "Частями каждую неделю", "icon": "clock", "c": "blue", "lines": ["Средняя цена", "Не нужно ловить дно", "Спокойнее"], "res": "риск ниже", "res_c": "green"},
           "win": {"side": "right", "t": "СПОКОЙНЕЕ"}}),
    (8.0, {"kind": "formula", "title": "Считаем плечо ×10",
           "rows": [{"t": "Депозит", "v": "1 000 $"}, {"t": "Плечо", "v": "× 10"}, {"t": "Позиция", "v": "10 000 $"},
                    {"t": "Цена падает на 10%", "v": "−1 000 $", "c": "red", "res": True}],
           "caption": {"t": "Минус 10% — и депозита нет", "c": "red"}}),
    # --- 29.11: остальные виды из разбора Боша
    (9.0, {"kind": "steps", "title": "Как зайти в сделку по плану",
           "steps": [{"t": "Найти уровень", "sub": "где цену уже разворачивали", "icon": "target", "c": "blue"},
                     {"t": "Дождаться реакции", "sub": "не вход «заранее»", "icon": "clock", "c": "orange"},
                     {"t": "Поставить стоп", "sub": "за уровнем, до входа", "icon": "shield", "c": "red"},
                     {"t": "Цель", "sub": "минимум в 2–3 раза дальше стопа", "icon": "trophy", "c": "green"}],
           "caption": "Сначала стоп — потом вход"}),
    (9.0, {"kind": "story", "title": "Как обычно идёт цикл на рынке",
           "points": [20, 28, 45, 70, 96, 74, 42, 30, 34, 55, 82],
           "notes": [{"i": 4, "t": "все покупают", "c": "red"}, {"i": 7, "t": "паника", "c": "red"},
                     {"i": 8, "t": "киты набирают", "c": "green"}, {"i": 10, "t": "новый рост", "c": "green"}],
           "caption": "Толпа покупает на хаях — крупные игроки на страхе"}),
    (8.0, {"kind": "bars", "title": "Сколько нужно вырасти, чтобы отбить просадку",
           "bars": [{"t": "после −10%", "v": 11, "c": "orange"}, {"t": "после −25%", "v": 33, "c": "orange"},
                    {"t": "после −50%", "v": 100, "c": "red"}, {"t": "после −75%", "v": 300, "c": "red"}],
           "unit": "%", "signed": True, "hi": {"i": 3, "t": "ВОТ ЗАЧЕМ СТОП"}}),
    (7.0, {"kind": "bars", "title": "Плюс и минус в обе стороны",
           "bars": [{"t": "Пн", "v": 4}, {"t": "Вт", "v": -2}, {"t": "Ср", "v": 6}, {"t": "Чт", "v": -7}, {"t": "Пт", "v": 3}], "unit": "%"}),
    (9.0, {"kind": "dots", "title": "100 сделок: угадал меньше половины — и в плюсе",
           "n": 100, "groups": [{"k": 55, "c": "red", "t": "закрылись по стопу: −1% каждая"},
                                {"k": 45, "c": "green", "t": "дошли до цели: +3% каждая"}],
           "caption": "45 × 3% − 55 × 1% = +80%"}),
    (9.0, {"kind": "table", "title": "Плечо: при каком движении против вас ликвидация (примерно)",
           "head": ["Плечо", "Ликвидация при", "1% цены — это"],
           "rows": [["×2", "−50%", "+2%"], ["×5", "−20%", "+5%"], ["×10", "−10%", "+10%"], ["×20", "−5%", "+20%"], ["×50", "−2%", "+50%"], ["×100", "−1%", "+100%"]],
           "hi": [{"cell": [2, 1], "c": "red"}, {"cell": [5, 1], "c": "red", "t": "одна свеча"}]}),
    (8.0, {"kind": "checklist", "title": "Чек-лист перед сделкой",
           "items": [{"t": "Есть уровень на графике"}, {"t": "Стоп стоит до входа"}, {"t": "Риск не больше 1% депозита"},
                     {"t": "Вход «на эмоциях»", "ok": False}], "caption": "Нет хоть одной галочки — сделки нет"}),
    (5.0, {"kind": "sticky", "t": "Не торгуй то, что не можешь объяснить одной фразой", "sub": "правило, которое экономит депозит"}),
    (8.0, {"kind": "define", "term": "Ликвидация", "icon": "fire", "c": "red",
           "t": "биржа сама закрывает сделку с плечом, когда убыток съел ваш залог",
           "ex": "Плечо ×10, цена пошла против вас на 10% — залога больше нет, позиция закрыта."}),
]


if __name__ == "__main__":
    import subprocess, importlib
    out = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/w_mk/markets/scheme_demo/scheme_demo.mp4"; os.makedirs(os.path.dirname(out), exist_ok=True)
    ep = importlib.import_module("ep_v2"); bg = B.background("РЫНКИ"); FPS = 30
    only = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else range(len(DEMO))
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for k in only:
        T, spec = DEMO[k]
        for f in range(int(T * FPS)):
            enc.stdin.write(frame(bg, spec, f / FPS, T, ep.icon_img).convert("RGB").tobytes())
        print("ok", k, spec["kind"], flush=True)
    enc.stdin.close(); enc.wait(); print(out)
