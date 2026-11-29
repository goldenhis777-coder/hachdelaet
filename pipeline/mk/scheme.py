"""Схемы «как у Боша» для «Рынков» — стиль №1 «Доска» (владелец 29.11.2026: «давай 1 вар»).
Карточка plan.json: {"type": "scheme", "kind": chain | cols | versus | formula, ...}. Каждый элемент появляется по слову озвучки:
"at": "слово" (как в seq) или секунды от начала куска; без "at" — время раздаётся само по длине куска.

chain   — кружки с 3D-значками и стрелки: {"title", "nodes": [{"t", "icon", "c", "sub", "at"}], или "rows": [{"label", "nodes"}],
          "mark": {"node": 1 | [ряд, i], "t", "at"} — красный круг, "cross": {"arrow"|"node": i, "row", "fade": true, "at"},
          "caption": {"t", "at"} | "текст"}
cols    — колонки ✓/✕: {"title", "cols": [{"t", "icon", "c", "at"}], "rows": [{"t", "v": [1, 0, "5%"], "at"}],
          "active": {"col", "t": "СЕЙЧАС СЮДА", "at"}, "caption"}
versus  — два варианта: {"title", "left"/"right": {"t", "icon", "c", "lines": [..], "res", "res_c", "at"}, "win": {"side", "t", "at"}, "caption"}
formula — расчёт по строкам: {"title", "rows": [{"t", "v", "c", "res": true, "at"}], "caption"}
Общее: камера слегка едет к новому элементу ("cam": false — выключить); штамп ("stamp") ставит ep_v2 поверх.
    python3 pipeline/mk/scheme.py <out.mp4>      # демо всех видов (без звука)"""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import brand_mock as B
from brand_mock import W, H, F, INK, YEL, RED, GREY, ease_back, ease_out

GRN = (22, 150, 70); WHITE = (255, 255, 255); DARK = (20, 20, 24); LABEL = (80, 80, 90)
COL = {"blue": (60, 110, 220), "green": GRN, "orange": (240, 160, 40), "red": RED, "teal": (28, 170, 170),
       "violet": (130, 80, 220), "grey": (160, 160, 170), "yellow": (250, 196, 20), "ink": (30, 30, 36)}
AUTO = ["blue", "green", "orange", "red", "teal", "violet"]


def cl(u): return min(max(u, 0.0), 1.0)
def smooth(u): u = cl(u); return u * u * (3 - 2 * u)
def colr(c, k=0): return tuple(c) if isinstance(c, (list, tuple)) else COL.get(c or AUTO[k % len(AUTO)], COL["blue"])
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


def card_sprite(w, h, r=34, border=None, fill=WHITE):
    """Белая карточка с мягкой тенью (пад 60 px)."""
    def mk():
        P = 60; im = Image.new("RGBA", (int(w) + 2 * P, int(h) + 2 * P), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((P, P + 14, P + w, P + h + 14), r, fill=(0, 0, 0, 40))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
        ImageDraw.Draw(im).rounded_rectangle((P, P, P + w, P + h), r, fill=fill, outline=border, width=7 if border else 0)
        return im
    return cached(("card", int(w), int(h), r, border, fill), mk)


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


def pill(im, cx, cy, text, u, bg=DARK, fg=WHITE, size=44, maxw=1500):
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


def arrow(d, x0, y0, x1, y1, p, col=INK, w=8, head=30):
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
    lay = tlay(spec["title"], fits(spec["title"], maxw, size), 900, INK)
    put(im, lay, W / 2, y + 20 * (1 - ease_out(t / 0.35)), alpha=cl(t / 0.25))


def auto_times(els, t0, t1):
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
    if ts and ts[0] > 0.7: ts[0] = 0.5          # пустая доска дольше секунды скучна: первый элемент — сразу, дальше — по словам
    return ts


class Cam:
    """Камера: общий лёгкий наезд + сдвиг к последнему появившемуся элементу (как у Боша)."""
    def __init__(self, T): self.ev = []; self.T = T
    def at(self, t, x, y): self.ev.append((t, x, y))

    def apply(self, im, t):
        z = 1.05 + 0.03 * smooth(t / max(1, self.T)); fx, fy = W / 2, H / 2
        for te, x, y in sorted(self.ev):
            if t < te: break
            k = smooth((t - te) / 0.7); fx, fy = fx + (x - fx) * k, fy + (y - fy) * k
        lim = (z - 1) * W / 2 - 8; ox = float(np.clip((fx - W / 2) * 0.07, -lim, lim)); oy = float(np.clip((fy - H / 2) * 0.07, -lim * 0.56, lim * 0.56))
        M = np.float32([[z, 0, W / 2 * (1 - z) - ox * z], [0, z, H / 2 * (1 - z) - oy * z]])
        a = cv2.warpAffine(np.asarray(im.convert("RGB")), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return Image.fromarray(a).convert("RGBA")


# ---------------------------------------------------------------- chain
def chain(im, spec, t, T, icon, cam):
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
                lay = cached(("rl", row["label"]), lambda: _pill(row["label"], f, w, 52, DARK, WHITE))
                put(im, lay, x0 + lay.width / 2 - 20, y0, alpha=cl(u / 0.25))
        for i, nd in enumerate(row["nodes"]):
            x, y, rr, sp = pos[(ri, i)]; u = t - nt[(ri, i)]; fd = faded.get((ri, i), 0)
            if i > 0:                                          # стрелка от предыдущего — рисуется прямо перед узлом
                xp = pos[(ri, i - 1)][0]; p = cl((u + 0.35) / 0.32)
                ac = tuple(int(a + (205 - a) * fd) for a in INK)
                arrow(d, xp + rr + 22, y, x - rr - 22, y, p, col=ac)
            if u <= 0: continue
            if i == 0 or u < 0.05: cam.at(nt[(ri, i)], x, y)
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
                v = Image.new("RGBA", (2 * rr + 40, 2 * rr + 40), (0, 0, 0, 0)); ImageDraw.Draw(v).ellipse((0, 0, v.width - 1, v.height - 1), fill=(255, 255, 255, int(170 * fd)))
                put(im, v, x, y)
                vl = Image.new("RGBA", (int(sp - 20), lay.height + 20), (255, 255, 255, int(150 * fd))); put(im, vl, x, ly)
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
            pill(im, 960, 932 if nr == 1 else 948, e["t"], u, bg=RED if e.get("c") == "red" else DARK); cam.at(te, 960, 760)


def _lst(x): return [] if x is None else (x if isinstance(x, list) else [x])


# ---------------------------------------------------------------- cols
def cols(im, spec, t, T, icon, cam):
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
def versus(im, spec, t, T, icon, cam):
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
        if u < 0.05: cam.at(tl[side]["card"], cx, 560)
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
            ImageDraw.Draw(v).rounded_rectangle((0, 0, v.width - 1, v.height - 1), 36, fill=(255, 255, 255, int(150 * cl((t - tw) / 0.35))))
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
    s = circle_sprite(62, DARK).copy(); ImageDraw.Draw(s).text((s.width / 2, s.height / 2), "VS", font=F(46, 900), fill=YEL, anchor="mm"); return s


# ---------------------------------------------------------------- formula
def formula(im, spec, t, T, icon, cam):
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
            d.rounded_rectangle((xr - full_w - 22, y - fv.size * 0.55, xr - full_w - 22 + (full_w + 44) * hp, y + fv.size * 0.6), 10, fill=YEL)
        d.text((xr - full_w, y), v[:nch], font=fv, fill=vc, anchor="lm")
        if nch < len(v) or (u < dur + 0.6 and j == max(i for i, tt in enumerate(ts[:n]) if t > tt)):
            if int(t * 3.2) % 2 == 0 or nch < len(v):          # курсор-каретка
                cx = xr - full_w + d.textlength(v[:nch], font=fv) + 8; d.rectangle((cx, y - fv.size * 0.45, cx + 6, y + fv.size * 0.45), fill=INK)
    if cap: pill(im, 960, 935, as_el(cap)["t"], t - ts[-1], bg=RED if as_el(cap).get("c") == "red" else DARK)


KINDS = {"chain": chain, "cols": cols, "versus": versus, "formula": formula}


def frame(bg, spec, t, T, icon):
    """Кадр схемы в момент t (сек от начала куска)."""
    im = bg.copy().convert("RGBA"); cam = Cam(T)
    KINDS[spec.get("kind", "chain")](im, spec, t, T, icon, cam)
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
