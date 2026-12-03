"""Общие детали монтажа «Дяди Вани»: стиль, шрифты, фоны, текст с тенью, скруглённые плашки со сглаживанием.
Все размеры — в пикселях кадра 1080×1920. Стиль читается из style.json (один раз на ролик)."""
import json, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ST = json.load(open(os.path.join(os.path.dirname(__file__), "style.json"), encoding="utf-8"))
W, H = ST["size"]
C = {k: tuple(v) for k, v in ST["colors"].items()}
SS = 3  # сглаживание фигур

_fcache = {}
def F(kind, size, weight=None):
    key = (kind, int(size), weight)
    if key not in _fcache:
        f = ImageFont.truetype(os.path.join(ROOT, ST["fonts"][kind]), int(size))
        if weight:
            try: f.set_variation_by_name(weight)
            except Exception: pass
        _fcache[key] = f
    return _fcache[key]

def col(c, a=255):
    c = C[c] if isinstance(c, str) else c
    return (c[0], c[1], c[2], a) if len(c) == 3 else c

def ease(p): p = max(0.0, min(1.0, p)); return 1 - (1 - p) ** 3
def ease_back(p, s=1.6):
    p = max(0.0, min(1.0, p)); p -= 1; return 1 + p * p * ((s + 1) * p + s)
def seg(p, a, b): return max(0.0, min(1.0, (p - a) / max(1e-6, b - a)))

# ---------- фоны ----------
def radial(cin, cout, cx=0.5, cy=0.42, r=0.85):
    y, x = np.mgrid[0:H, 0:W]
    d = np.sqrt(((x / W - cx) / 1.0) ** 2 + ((y / H - cy) / 0.75) ** 2) / r
    d = np.clip(d, 0, 1)[..., None] ** 1.4
    a = np.array(cin, float)[None, None, :3]; b = np.array(cout, float)[None, None, :3]
    im = (a * (1 - d) + b * d)
    noise = np.random.default_rng(7).normal(0, 1.6, im.shape)  # лёгкое зерно, чтобы не было полос
    return Image.fromarray(np.clip(im + noise, 0, 255).astype(np.uint8)).convert("RGBA")

_bg = {}
def bg_dark():
    if "d" not in _bg: _bg["d"] = radial(C["bg_glow"], C["bg"])
    return _bg["d"].copy()
def bg_light():
    if "l" not in _bg: _bg["l"] = radial(C["light_glow"], C["light_bg"], r=0.7)
    return _bg["l"].copy()

def grid(img, box, step=96, a=22):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = box
    for x in range(x0, x1 + 1, step): d.line((x, y0, x, y1), fill=(255, 255, 255, a), width=2)
    for y in range(y0, y1 + 1, step): d.line((x0, y, x1, y), fill=(255, 255, 255, a), width=2)
    img.alpha_composite(lay); return img

# ---------- ведущий ----------
_hf = {}
def host_frame(src="samples/images/vanya_host/vertical.jpg", zoom=1.0, cy=0.42):
    k = (src, round(zoom, 3), cy)
    if k not in _hf:
        if len(_hf) > 8: _hf.clear()
        _hf[k] = _host_frame(src, zoom, cy)
    return _hf[k].copy()

def _host_frame(src, zoom, cy):
    im = Image.open(os.path.join(ROOT, src)).convert("RGB")
    s = max(W / im.width, H / im.height); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x0 = (im.width - W) // 2; y0 = (im.height - H) // 2; im = im.crop((x0, y0, x0 + W, y0 + H))
    if zoom > 1:
        w, h = W / zoom, H / zoom; x0 = (W - w) / 2; y0 = cy * H - h * cy
        im = im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.LANCZOS)
    return im.convert("RGBA")

_bh = {}
def blurred_host(src="samples/images/vanya_host/vertical.jpg", dark=120, r=34):
    if (src, dark, r) not in _bh:
        b = host_frame(src).filter(ImageFilter.GaussianBlur(r))
        _bh[(src, dark, r)] = Image.alpha_composite(b, Image.new("RGBA", (W, H), (0, 0, 0, dark)))
    return _bh[(src, dark, r)].copy()

def zoom_img(im, zoom=1.0, cy=0.42):
    """Кадр ведущего (PIL) → 1080×1920 с наездом zoom вокруг точки cy (доля высоты)."""
    im = im.convert("RGBA")
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    if zoom <= 1.001: return im.copy()
    w, h = W / zoom, H / zoom; x0 = (W - w) / 2; y0 = cy * H - h * cy
    return im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.BILINEAR)

def chroma_cutout(path, zoom=1.0, cy=0.42, ymax=1.0):
    """Ваня на зелёном (#00B140) → RGBA с прозрачным фоном, кадр как host_frame."""
    im = host_frame(path, zoom, cy).convert("RGB"); a = np.asarray(im).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    ratio = g / np.maximum(np.maximum(r, b), 1)
    key = np.maximum(np.clip((g - np.maximum(r, b) - 25) / 45, 0, 1), np.clip((ratio - 1.12) / 0.18, 0, 1))  # 1 = зелёный фон
    alpha = (1 - key)
    import cv2                                                    # оставляем только самого Ваню (крупнейшее пятно)
    bw = (alpha > 0.5).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(bw)
    if n > 1: alpha = alpha * (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]))
    alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.4))).astype(float) / 255
    if ymax < 1: alpha[int(ymax * H):, :] = 0                     # ниже — исходный кадр (стол, руки)
    sp = np.minimum(g, np.maximum(r, b) * 1.02)                  # убираем зелёную кайму
    a[..., 1] = np.where(key > 0.02, sp, g)
    out = np.dstack([np.clip(a, 0, 255), alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")

# ---------- фигуры ----------
def rrect(img, box, r, fill=None, outline=None, width=0, rot=0, shadow=0):
    """Скруглённый прямоугольник со сглаживанием (рисуем в 3×), можно повернуть и дать мягкую тень."""
    x0, y0, x1, y1 = [float(v) for v in box]; w, h = x1 - x0, y1 - y0
    pad = int(width + shadow * 2 + 4)
    L = Image.new("RGBA", (int((w + 2 * pad) * SS), int((h + 2 * pad) * SS)), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    d.rounded_rectangle((pad * SS, pad * SS, (pad + w) * SS, (pad + h) * SS), r * SS,
                        fill=col(fill) if fill else None, outline=col(outline) if outline else None, width=int(width * SS))
    L = L.resize((int(w + 2 * pad), int(h + 2 * pad)), Image.LANCZOS)
    if rot: L = L.rotate(rot, expand=True, resample=Image.BICUBIC)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; px, py = int(cx - L.width / 2), int(cy - L.height / 2)
    if shadow:
        sh = Image.new("RGBA", L.size, (0, 0, 0, 0)); sh.putalpha(L.getchannel("A").point(lambda v: int(v * 0.55)))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(shadow)), (px, py + shadow // 2))
    img.alpha_composite(L, (px, py)); return img

def polyline(img, pts, color, width=8, glow=0, dot=0):
    if len(pts) < 2: return img
    L = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    P = [(x * 2, y * 2) for x, y in pts]
    d.line(P, fill=col(color), width=width * 2, joint="curve")
    for p in (P[0], P[-1]): d.ellipse((p[0] - width, p[1] - width, p[0] + width, p[1] + width), fill=col(color))
    if dot:
        x, y = P[-1]; d.ellipse((x - dot * 2, y - dot * 2, x + dot * 2, y + dot * 2), fill=col(color))
    L = L.resize((W, H), Image.LANCZOS)
    if glow:
        g = L.filter(ImageFilter.GaussianBlur(glow)); img.alpha_composite(g)
    img.alpha_composite(L); return img

# ---------- текст ----------
def text(img, xy, s, font, fill, anchor="mm", shadow=0, sa=170, rot=0, spacing=0):
    """Текст с мягкой тенью; spacing — разрядка (px между буквами)."""
    fill = col(fill) if isinstance(fill, (str, tuple)) else fill
    if spacing:
        tw = sum(font.getlength(ch) for ch in s) + spacing * (len(s) - 1)
        x = xy[0] - (tw / 2 if anchor[0] == "m" else tw if anchor[0] == "r" else 0)
        for ch in s:
            img = text(img, (x, xy[1]), ch, font, fill, "l" + anchor[1], shadow, sa); x += font.getlength(ch) + spacing
        return img
    if rot:
        bb = font.getbbox(s, anchor="mm"); w, h = bb[2] - bb[0] + 40 + shadow * 4, bb[3] - bb[1] + 40 + shadow * 4
        L = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0)); L = text(L, (w / 2, h / 2), s, font, fill, "mm", shadow, sa)
        L = L.rotate(rot, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(L, (int(xy[0] - L.width / 2), int(xy[1] - L.height / 2))); return img
    if shadow:
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((xy[0], xy[1] + max(2, shadow // 2)), s, font=font, fill=(0, 0, 0, sa), anchor=anchor)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(shadow)))
    ImageDraw.Draw(img).text(xy, s, font=font, fill=fill, anchor=anchor); return img

def fit_font(kind, weight, s, size, maxw):
    f = F(kind, size, weight); w = f.getlength(s)
    return f if w <= maxw else F(kind, max(10, int(size * maxw / w)), weight)

def marker(img, xy, s, font, anchor="mm", pad=(18, 6), ink="ink", fill="yellow", r=6):
    """Слово на жёлтой плашке (как у Линецкого на светлых экранах): чёрный текст, жёлтый прямоугольник."""
    bb = ImageDraw.Draw(img).textbbox(xy, s, font=font, anchor=anchor)
    asc, desc = font.getmetrics()
    y0 = bb[1] - pad[1]; y1 = bb[3] + pad[1]
    rrect(img, (bb[0] - pad[0], y0, bb[2] + pad[0], y1), r, fill=fill)
    ImageDraw.Draw(img).text(xy, s, font=font, fill=col(ink), anchor=anchor); return img

def words_line(img, cx, y, parts, font, shadow=0, gap=None):
    """Строка из кусков [(текст, цвет)] по центру — для «главное слово жёлтым»."""
    gap = font.getlength(" ") if gap is None else gap
    ws = [font.getlength(t) for t, _ in parts]; tw = sum(ws) + gap * (len(parts) - 1); x = cx - tw / 2
    for (t, c), w in zip(parts, ws):
        img = text(img, (x, y), t, font, c, "lm", shadow); x += w + gap
    return img

def sub(img, s, mode="host", key=None, p=1.0):
    """Субтитр по стилю: s — фраза (1–3 слова), key — главное слово (выделяется цветом key)."""
    S = ST["subs"][mode]; f = F(S["font"], S["size"], S["weight"])
    s = s.upper() if S["case"] == "upper" else s
    parts = []
    for w_ in s.split():
        hit = key and w_.strip(",.!?—").lower() in [k.lower() for k in (key if isinstance(key, list) else [key])]
        parts.append((w_, S["key"] if hit else S["color"]))
    sh = 10 if mode in ("host", "dark", "strip") else 0
    return words_line(img, W / 2, S["y"] * H, parts, f, shadow=sh)

# ---------- субтитр не повторяет крупный текст (владелец 02.12.2026) ----------
import re as _re
_STOP = {"чтобы", "этого", "этот", "тебе", "тебя", "твои", "всего", "почти", "будет", "уже", "если", "когда", "только", "долларов", "доллар"}
def _nums(s):
    out = []
    for m in _re.finditer(r"\d[\d \u00a0]*(?:[.,]\d+)?\s*(тысяч|тыс|млн|миллион\w*)?", s.lower()):
        v = float(_re.sub(r"[ \u00a0]", "", m.group(0).split("т")[0].split("м")[0]).replace(",", "."))
        u = m.group(1) or ""
        out.append(v * (1e3 if u.startswith("тыс") else 1e6 if u.startswith(("млн", "миллион")) else 1))
    return out
def _stems(s):
    return {w[:4] for w in _re.findall(r"[а-яёa-z]+", s.lower()) if len(w) >= 4 and w not in _STOP}
_END = sorted("ями ами ях ах ям ам ей ов ой ом ий ый ая ое ые ую ю я ы и а у е о й ь".split(), key=len, reverse=True)
def _roots(s):
    """Корни без окончания («людям» и «людей» → «люд») — ловит повтор в другом падеже (№3: «ПО ЛЮДЯМ» + «обычных людей»)."""
    out = set()
    for w in _re.findall(r"[а-яё]+", s.lower()):
        if len(w) < 4 or w in _STOP: continue
        for e in _END:
            if w.endswith(e) and len(w) - len(e) >= 3: w = w[:-len(e)]; break
        out.add(w)
    return out
def repeats(sub_text, shown):
    """True, если субтитр повторяет то, что уже крупно на экране (слово или число) — такой субтитр не показываем."""
    if not sub_text: return False
    big = " ".join(shown)
    if _stems(sub_text) & _stems(big): return True
    if _roots(sub_text) & _roots(big): return True
    toks = [w[:4] for w in _re.findall(r"[а-яёa-z]+", sub_text.lower()) if len(w) >= 3]
    bigt = {w[:4] for w in _re.findall(r"[а-яёa-z]+", big.lower()) if len(w) >= 3}
    if toks and all(t in bigt for t in toks): return True          # «в год» при крупном «в год»
    for a in _nums(sub_text):
        for b in _nums(big):
            if b and (abs(a - b) / b < 0.07 or abs(a * 1e3 - b) / b < 0.07): return True
    return False

def money(v, cur="$"):
    return f"{cur}{v:,.0f}".replace(",", " ")
