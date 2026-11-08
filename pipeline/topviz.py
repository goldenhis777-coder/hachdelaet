"""Оформление верхней зоны кадра (над персонажами): цифра-герой, табличка, плашки, 3D-значок с подписью, список,
плюс элементы призыва в Telegram. Значки: Microsoft Fluent Emoji 3D (MIT), флаги: Noto region-flags.
Набор качается скриптом pipeline/get_icons.sh в assets/icons/."""
import os, glob, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from flat import mont, INK

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FL = os.path.join(ROOT, "assets", "icons", "fluent", "assets")
FLAGS = os.path.join(ROOT, "assets", "icons", "noto", "third_party", "region-flags", "png")
GOLD = ((255, 205, 70), (230, 140, 20), (120, 62, 8))
GREEN = ((120, 230, 110), (30, 165, 70), (10, 80, 30))
REDC = ((255, 120, 110), (215, 40, 40), (110, 12, 12))
BLUE = ((120, 190, 255), (30, 110, 220), (10, 45, 110))
COLS = {"gold": GOLD, "green": GREEN, "red": REDC, "blue": BLUE}
RED, OK = (225, 60, 60), (30, 165, 70)
_cache = {}


def icon(name, size):
    key = ("ic", name, size)
    if key not in _cache:
        p = glob.glob(f"{FL}/{name}/3D/*.png") or glob.glob(f"{FL}/{name}/Default/3D/*.png")
        if not p: raise FileNotFoundError(f"icon {name!r} (bash pipeline/get_icons.sh)")
        _cache[key] = Image.open(p[0]).convert("RGBA").resize((size, size), Image.LANCZOS)
    return _cache[key]


def flag(code, h):
    im = Image.open(f"{FLAGS}/{code}.png").convert("RGBA")
    w = round(im.width * h / im.height); im = im.resize((w, h), Image.LANCZOS)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 7, fill=255)
    im.putalpha(m)
    o = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    ImageDraw.Draw(o).rounded_rectangle([0, 0, w + 7, h + 7], radius=h // 7 + 4, fill=(255, 255, 255, 255))
    o.alpha_composite(im, (4, 4)); return o


def shadow(sp, blur=18, off=(0, 14), a=.28):
    pad = blur * 3
    o = Image.new("RGBA", (sp.width + 2 * pad, sp.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", sp.size, (20, 30, 50, 0)); sh.putalpha(sp.getchannel("A").point(lambda v: int(v * a)))
    o.alpha_composite(sh, (pad + off[0], pad + off[1])); o = o.filter(ImageFilter.GaussianBlur(blur))
    o.alpha_composite(sp, (pad, pad)); return o


def hero_text(text, size, col="gold"):
    top, bot, line = COLS[col]
    f = mont(size, 900)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); bb = d0.textbbox((0, 0), text, font=f, stroke_width=size // 11)
    w, h = bb[2] - bb[0] + 20, bb[3] - bb[1] + 20
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text((10 - bb[0], 10 - bb[1]), text, font=f, fill=255)
    st = Image.new("L", (w, h), 0); ImageDraw.Draw(st).text((10 - bb[0], 10 - bb[1]), text, font=f, fill=255, stroke_width=size // 11, stroke_fill=255)
    g = np.linspace(0, 1, h)[:, None]
    col_ = (np.array(top) * (1 - g) + np.array(bot) * g)[:, None, :].repeat(w, 1)
    fill = np.dstack([np.broadcast_to(col_, (h, w, 3)), np.asarray(m)]).astype(np.uint8)
    o = Image.new("RGBA", (w, h), line + (0,)); o.putalpha(st)
    o.alpha_composite(Image.fromarray(fill, "RGBA"))
    hl = Image.new("RGBA", (w, h), (255, 255, 255, 0)); hm = np.asarray(m).astype(np.float32) / 255 * np.clip(1 - g * 3.2, 0, 1) * 90
    hl.putalpha(Image.fromarray(hm.astype(np.uint8))); o.alpha_composite(hl)
    return o


def caption(text, size=40, col=(70, 78, 92), weight=700):
    f = mont(size, weight); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); bb = d0.textbbox((0, 0), text, font=f)
    o = Image.new("RGBA", (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(o).text((4 - bb[0], 4 - bb[1]), text, font=f, fill=col + (255,)); return o


def card(w, h, r=34, fill=(255, 255, 255, 255)):
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(o).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=fill); return o


def chip(text, fill, fg=(255, 255, 255), size=36, ic=None):
    f = mont(size, 800); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); bb = d0.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]; ix = (size + 22) if ic else 0
    o = card(tw + 64 + ix, th + 44, r=(th + 44) // 2, fill=tuple(fill) + (255,)); d = ImageDraw.Draw(o)
    if ic: o.alpha_composite(icon(ic, size + 14), (26, (o.height - size - 14) // 2))
    d.text((32 + ix - bb[0], 22 - bb[1]), text, font=f, fill=fg + (255,)); return o


def hcat(parts, gap=18):
    w = sum(p.width for p in parts) + gap * (len(parts) - 1); h = max(p.height for p in parts)
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); x = 0
    for p in parts: o.alpha_composite(p, (x, (h - p.height) // 2)); x += p.width + gap
    return o


def vcat(parts, gap=10):
    w = max(p.width for p in parts); h = sum(p.height for p in parts) + gap * (len(parts) - 1)
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for p in parts: o.alpha_composite(p, ((w - p.width) // 2, y)); y += p.height + gap
    return o


def fit(im, maxw=980, maxh=520):
    k = min(1., maxw / im.width, maxh / im.height)
    return im if k >= 1 else im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)


# ------------------------------------------------------------------ элементы (возвращают RGBA без тени)
def el_hero(text, col="gold", flag_code=None, cap=None, size=170, ic=None):
    row = [hero_text(text, size, col)]
    if flag_code: row.insert(0, flag(flag_code, round(size * .54)))
    if ic: row.insert(0, icon(ic, round(size * 1.05)))
    parts = [hcat(row, 26)]
    if cap: parts.append(caption(cap))
    return vcat(parts, 4)


def el_table(title, rows, flag_code=None, w=900):
    c = card(w, 96 + 112 * len(rows)); d = ImageDraw.Draw(c); x = 36
    if flag_code: c.alpha_composite(flag(flag_code, 50), (36, 26)); x = 140
    d.text((x, 30), title, font=mont(46, 800), fill=INK)
    for i, (a, b, good) in enumerate(rows):
        y = 104 + i * 112; col = OK if good else RED
        d.rounded_rectangle([24, y, w - 24, y + 96], radius=24, fill=(243, 245, 250))
        d.text((54, y + 26), a, font=mont(40, 700), fill=(60, 66, 80))
        f = mont(52, 900); tw = d.textlength(b, font=f)
        d.rounded_rectangle([w - 60 - tw - 36, y + 14, w - 44, y + 82], radius=20, fill=col)
        d.text((w - 60 - tw - 18, y + 18), b, font=f, fill=(255, 255, 255))
    return c


def el_chips(ic, chips, size=230):
    parts = []
    if ic: parts.append(icon(ic, size))
    parts.append(hcat([chip(t, c, ic=i) for t, c, i in chips], 20))
    return vcat(parts, 18)


def el_icon(ic, cap=None, size=260):
    parts = [icon(ic, size)]
    if cap: parts.append(caption(cap, 48, (40, 46, 60)))
    return vcat(parts, 6)


def el_list(rows, w=880):
    parts = []
    for t, good in rows:
        c = card(w, 104, r=28); d = ImageDraw.Draw(c)
        c.alpha_composite(icon("Check mark button" if good else "Cross mark", 70), (24, 17))
        d.text((118, 30), t, font=mont(42, 700), fill=INK); parts.append(c)
    return vcat(parts, 14)


def el_plus(cap="комменты"):
    """Большой чёрный «плюс», как у конкурента, с подписью."""
    s = 220; o = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(o); t = 62
    d.rounded_rectangle([s / 2 - t / 2, 10, s / 2 + t / 2, s - 10], radius=10, fill=(16, 16, 18, 255))
    d.rounded_rectangle([10, s / 2 - t / 2, s - 10, s / 2 + t / 2], radius=10, fill=(16, 16, 18, 255))
    return vcat([o, caption(cap, 44, (30, 34, 44), 800)], 8)


def el_tg(cap="телеграм"):
    """Круглый голубой значок с бумажным самолётиком (знак Telegram) + подпись."""
    s = 230; ss = 3; o = Image.new("RGBA", (s * ss, s * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.ellipse([0, 0, s * ss - 1, s * ss - 1], fill=(42, 171, 238, 255))
    P = lambda x, y: (x * s * ss, y * s * ss)
    d.polygon([P(.22, .49), P(.76, .27), P(.67, .74), P(.50, .62), P(.41, .70), P(.40, .58)], fill=(255, 255, 255, 255))
    d.polygon([P(.40, .58), P(.66, .36), P(.45, .60)], fill=(200, 226, 240, 255))
    o = o.resize((s, s), Image.LANCZOS)
    return vcat([o, caption(cap, 44, (30, 34, 44), 800)], 8)


def el_news(label, lines, hl=None, flag_code=None, w=900):
    """Новостная карточка: красная метка-источник сверху, жирный заголовок в 2–3 строки,
    строка с индексом hl подсвечена жёлтым маркером."""
    fh = mont(54, 900); fl = mont(30, 800)
    lh = 70; c = card(w, 120 + lh * len(lines) + 36); d = ImageDraw.Draw(c); x = 44
    if flag_code: c.alpha_composite(flag(flag_code, 40), (44, 34)); x = 140
    tw = d.textlength(label, font=fl)
    d.rounded_rectangle([x, 34, x + tw + 36, 82], radius=12, fill=RED)
    d.text((x + 18, 40), label, font=fl, fill=(255, 255, 255))
    for i, t in enumerate(lines):
        y = 112 + i * lh
        if i == hl:
            tl = d.textlength(t, font=fh)
            d.rounded_rectangle([36, y + 2, 52 + tl + 8, y + lh - 2], radius=10, fill=(255, 214, 70))
        d.text((48, y), t, font=fh, fill=INK)
    return c


def build(spec):
    """spec — кортеж: ("hero", text, {opts}) / ("table", title, rows, {opts}) / ("chips", icon, chips) /
    ("icon", name, caption) / ("list", rows) / ("plus", cap) / ("tg", cap)."""
    kind, *a = spec
    opts = a[-1] if a and isinstance(a[-1], dict) else {}
    if opts: a = a[:-1]
    if kind == "hero": el = el_hero(a[0], opts.get("col", "gold"), opts.get("flag"), opts.get("cap"), opts.get("size", 170), opts.get("ic"))
    elif kind == "table": el = el_table(a[0], a[1], opts.get("flag"))
    elif kind == "chips": el = el_chips(a[0], a[1])
    elif kind == "icon": el = el_icon(a[0], a[1] if len(a) > 1 else None)
    elif kind == "list": el = el_list(a[0])
    elif kind == "plus": el = el_plus(*a)
    elif kind == "tg": el = el_tg(*a)
    elif kind == "news": el = el_news(a[0], a[1], opts.get("hl"), opts.get("flag"))
    else: raise ValueError(kind)
    return shadow(fit(el))
