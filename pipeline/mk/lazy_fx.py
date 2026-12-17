"""Графика «Рынков» в новом формате (как у Артемьева «Ленивый инвестор»): фоны, заставки, карточки, маркер, засветка.
Все функции отдают кадры 1920×1080 RGB (numpy uint8) или PIL-картинки. Используется сборщиком pipeline/mk/lazy_ep.py.
Правила — docs/channels/markets.md (ФОРМАТ): ведущий только на весь экран; оранжевый фирменный; заголовки из 2 строк вровень."""
import functools
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from title_block import title_block  # noqa: E402
import tg_plate  # noqa: E402

W, H = 1920, 1080
ORANGE = (255, 150, 30)
YELLOW = (255, 210, 31)
WHITE = (255, 255, 255)
RED = (235, 50, 45)
GREEN = (40, 200, 110)
TG = (42, 171, 238)
FONTS = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "fonts")


def mont(px, w="Black"):
    f = ImageFont.truetype(os.path.join(FONTS, "Montserrat-VF.ttf"), px)
    try:
        f.set_variation_by_name(w)
    except Exception:
        pass
    return f


def inter(px, w="Bold"):
    return ImageFont.truetype(os.path.join(FONTS, f"InterDisplay-{w}.otf"), px)


def ease_out(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


# ---------------- фоны ----------------
@functools.lru_cache(4)
def grid_bg(dark=False):
    im = Image.new("RGB", (W, H), (14, 14, 16) if dark else (246, 246, 246))
    d = ImageDraw.Draw(im)
    c = (34, 34, 38) if dark else (226, 226, 226)
    for x in range(0, W, 64):
        d.line((x, 0, x, H), fill=c, width=1)
    for y in range(0, H, 64):
        d.line((0, y, W, y), fill=c, width=1)
    a = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    v = 1 - (0.55 if dark else 0.12) * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    return np.clip(a * v[..., None], 0, 255).astype(np.uint8)


@functools.lru_cache(2)
def techno_bg():
    """Тёмный техно-фон под посты X/Telegram: сетка + синеватое свечение."""
    a = grid_bg(True).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    g = np.exp(-(((xx - W * 0.5) / (W * 0.45)) ** 2 + ((yy - H * 0.45) / (H * 0.5)) ** 2))
    a += g[..., None] * np.array([10, 22, 40], np.float32)[None, None]
    return np.clip(a, 0, 255).astype(np.uint8)


@functools.lru_cache(2)
def grunge_bg(seed=3):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32)
    n = cv2.resize(cv2.GaussianBlur(n, (0, 0), 3), (W, H), interpolation=cv2.INTER_CUBIC)
    fine = rng.normal(0, 1, (H, W)).astype(np.float32)
    base = 30 + 11 * n + 5 * fine
    yy, xx = np.mgrid[0:H, 0:W]
    base *= 1 - 0.5 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    im = Image.fromarray(np.clip(np.dstack([base, base * 0.98, base * 0.95]), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(-6, 14):
        x = i * 170
        d.line((x, 0, x + 700, H), fill=(255, 255, 255, 18), width=2)
    return np.asarray(im)


@functools.lru_cache(8)
def _leak_layer(seed):
    rng = np.random.default_rng(seed)
    q = np.zeros((H // 4, W // 4, 3), np.float32)
    yy, xx = np.mgrid[0:H // 4, 0:W // 4]
    spots = [(0.78, 0.2, 0.45, (255, 120, 20)), (0.95, 0.55, 0.35, (255, 60, 10)), (0.6, 0.05, 0.25, (255, 200, 80))]
    for cx, cy, r, col in spots:
        cx += rng.uniform(-0.15, 0.1); cy += rng.uniform(-0.1, 0.2)
        dd = ((xx / (W / 4) - cx) ** 2 + (yy / (H / 4) - cy) ** 2) / (r ** 2)
        q += np.exp(-dd)[..., None] * np.array(col, np.float32)[None, None]
    return cv2.resize(cv2.GaussianBlur(q, (0, 0), 6), (W, H))


def leak(frame, strength, seed=5, shift=0.0):
    """Оранжевая засветка (screen). strength 0..~1.6; shift — сдвиг пятна по x (движение засветки)."""
    if strength <= 0.01:
        return frame
    q = _leak_layer(seed)
    if shift:
        q = np.roll(q, int(shift * W), axis=1)
    q = np.clip(q * strength, 0, 255)
    a = frame.astype(np.float32)
    return np.clip(255 - (255 - a) * (255 - q) / 255, 0, 255).astype(np.uint8)


def leak_env(t, dur=0.7):
    """Огибающая засветки на входе куска: вспышка в начале, гаснет за dur."""
    if t > dur:
        return 0.0
    return 1.3 * (1 - smooth(t / dur))


# ---------------- плашка Telegram и наложения ----------------
@functools.lru_cache(1)
def plate_rgba():
    return np.asarray(tg_plate.plate(W))


def over(frame, rgba, x, y, alpha=1.0):
    """Наложить RGBA (numpy) на кадр в точке x,y (с обрезкой)."""
    h, w = rgba.shape[:2]
    x0, y0 = max(0, int(x)), max(0, int(y))
    x1, y1 = min(W, int(x) + w), min(H, int(y) + h)
    if x1 <= x0 or y1 <= y0:
        return frame
    sub = rgba[y0 - int(y):y1 - int(y), x0 - int(x):x1 - int(x)]
    a = sub[..., 3:4].astype(np.float32) / 255 * alpha
    out = frame.copy()
    out[y0:y1, x0:x1] = (frame[y0:y1, x0:x1] * (1 - a) + sub[..., :3] * a).astype(np.uint8)
    return out


def with_plate(frame):
    off = 16
    return over(frame, plate_rgba(), off, off)


def zoom(frame, z, cx=0.5, cy=0.5):
    if abs(z - 1) < 1e-4:
        return frame
    M = np.float32([[z, 0, (1 - z) * W * cx], [0, z, (1 - z) * H * cy]])
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def pil_rgba(im):
    return np.asarray(im.convert("RGBA"))


def shadowed(card, radius=22, blur=26, off=14, alpha=110):
    """PIL RGB/RGBA карточка → RGBA с тенью и скруглением; возвращает (картинка, поле)."""
    w, h = card.size
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    if card.mode == "RGBA":
        m = Image.fromarray(np.minimum(np.asarray(m), np.asarray(card.split()[3])))
    sh = Image.new("RGBA", (w + 4 * blur, h + 4 * blur), (0, 0, 0, 0))
    s2 = Image.new("RGBA", (w, h), (0, 0, 0, alpha))
    s2.putalpha(m.point(lambda v: v * alpha // 255))
    sh.alpha_composite(s2, (2 * blur, 2 * blur + off))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    c = card.convert("RGBA")
    c.putalpha(m)
    sh.alpha_composite(c, (2 * blur, 2 * blur))
    return sh, 2 * blur


def perspective(card, tilt=0.08, side="left"):
    a = np.asarray(card.convert("RGBA"))
    h, w = a.shape[:2]
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    d = h * tilt
    dst = np.float32([[0, d], [w, 0], [w, h], [0, h - d]]) if side == "left" else np.float32([[0, 0], [w, d], [w, h - d], [0, h]])
    M = cv2.getPerspectiveTransform(src, dst)
    return Image.fromarray(cv2.warpPerspective(a, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)))


def pop(bg, card_rgba, t, cx=W / 2, cy=H / 2, t_in=0.35, z1=0.06):
    """Карточка всплывает (0.9→1.0) и потом медленно наезжает (×(1+z1) за ~8 с)."""
    u = ease_out(t / t_in)
    s = (0.9 + 0.1 * u) * (1 + z1 * min(1.0, t / 8))
    h, w = card_rgba.shape[:2]
    nw, nh = max(2, int(w * s)), max(2, int(h * s))
    c = cv2.resize(card_rgba, (nw, nh), interpolation=cv2.INTER_LINEAR)
    return over(bg, c, cx - nw / 2, cy - nh / 2, alpha=min(1.0, u * 1.5))


# ---------------- маркер по статье ----------------
def marker_rects(img, rects, progress, color=(255, 168, 64), pad=(10, 6)):
    """img — numpy RGB; rects — [(x0,y0,x1,y1)]; progress 0..1 по всем прямоугольникам подряд (слева направо)."""
    if progress <= 0:
        return img
    out = img.astype(np.float32)
    total = sum(r[2] - r[0] for r in rects) or 1
    left = progress * total
    col = np.array(color, np.float32) / 255
    # №5 приёмка: соседние прямоугольники одной фразы перекрывались отступами, а дубли прямоугольников
    # заливались дважды-трижды (тёмные полосы) — собираем общую маску и умножаем один раз
    mask = np.zeros(img.shape[:2], bool)
    for x0, y0, x1, y1 in rects:
        if left <= 0:
            break
        w = x1 - x0
        xe = x0 + min(w, left)
        left -= w
        X0, Y0, X1, Y1 = int(x0 - pad[0]), int(y0 - pad[1]), int(xe + pad[0]), int(y1 + pad[1])
        X0, Y0 = max(0, X0), max(0, Y0)
        X1, Y1 = min(img.shape[1], X1), min(img.shape[0], Y1)
        if X1 > X0 and Y1 > Y0:
            mask[Y0:Y1, X0:X1] = True
    out[mask] *= col
    return np.clip(out, 0, 255).astype(np.uint8)


# ---------------- заставки ----------------
def chapter_frame(top, bottom, t, dur=1.9):
    """Заставка главы: гранж + две строки вровень (белая + оранжевая), буквы печатаются по одной; засветка на входе/выходе."""
    bg = grunge_bg().copy()
    blk = _title(top, bottom, 760)
    a = np.asarray(blk).copy()
    n1, n2 = len(top), len(bottom)
    typed = (t - 0.12) / 0.75 * (n1 + n2)
    h = a.shape[0]
    split = _title_split(top, bottom, 760)
    k1 = min(1.0, max(0.0, typed / n1))
    k2 = min(1.0, max(0.0, (typed - n1) / n2))
    a[:split, int(a.shape[1] * k1):, 3] = 0
    a[split:, int(a.shape[1] * k2):, 3] = 0
    z = 1 + 0.03 * t / dur
    fr = over(bg, a, (W - a.shape[1]) / 2, (H - h) / 2)
    fr = zoom(fr, z)
    s = leak_env(t, 0.45) + (1.3 * smooth((t - (dur - 0.4)) / 0.4) if t > dur - 0.4 else 0)
    return leak(fr, s, seed=7)


@functools.lru_cache(16)
def _title(top, bottom, width):
    return title_block([top, bottom], [WHITE, ORANGE], width=width)


@functools.lru_cache(16)
def _title_split(top, bottom, width):
    a = np.asarray(_title(top, bottom, width))[..., 3]
    rows = np.where(a.max(1) > 0)[0]
    gaps = np.where(np.diff(rows) > 1)[0]
    return int(rows[gaps[0]] + 1 + (rows[gaps[0] + 1] - rows[gaps[0]]) // 2) if len(gaps) else a.shape[0] // 2


@functools.lru_cache(1)
def _fire_base():
    im = np.full((H, W, 3), (60, 6, 0), np.uint8)
    return im


def logo_frame(t, dur=3.0, l1="ТРЕЗВЫЙ", l2="ИНВЕСТОР"):
    """Заставка канала: огненная засветка, название вровень, в конце белая вспышка."""
    fr = leak(_fire_base(), 1.5 + 0.2 * math.sin(t * 3), seed=11, shift=-0.06 * t)
    a = fr.astype(np.float32)
    yy = np.arange(H)[:, None, None]
    band = np.clip((yy - H * 0.74) / (H * 0.14), 0, 1)
    a = a * (1 - band) + 255 * band
    fr = np.clip(a, 0, 255).astype(np.uint8)
    blk = np.asarray(_title(l1, l2, 900))
    u = ease_out((t - 0.1) / 0.5)
    s = 1.18 - 0.18 * u + 0.03 * t / dur
    bw, bh = int(blk.shape[1] * s), int(blk.shape[0] * s)
    b = cv2.resize(blk, (bw, bh), interpolation=cv2.INTER_LINEAR)
    sh = b.copy(); sh[..., :3] = 0
    sh[..., 3] = (cv2.GaussianBlur(sh[..., 3], (0, 0), 10).astype(np.float32) * 0.45).astype(np.uint8)
    x, y = (W - bw) / 2, (H - bh) / 2 - 60
    fr = over(fr, sh, x, y + 6, alpha=min(1, u * 2))
    fr = over(fr, b, x, y, alpha=min(1, u * 2))
    if t < 0.25:                                   # вход — со вспышки
        fr = np.clip(fr.astype(np.float32) + 255 * (1 - t / 0.25), 0, 255).astype(np.uint8)
    if t > dur - 0.35:                             # выход — белая вспышка
        k = smooth((t - (dur - 0.35)) / 0.35)
        fr = np.clip(fr.astype(np.float32) * (1 - k) + 255 * k, 0, 255).astype(np.uint8)
    return fr


# ---------------- карточки ----------------
def text_w(f, s):
    return ImageDraw.Draw(Image.new("RGB", (4, 4))).textlength(s, font=f)


def wrap(text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if text_w(f, t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w_
    if cur:
        lines.append(cur)
    return lines


def x_post_card(name, handle, text, date, mark=None, w=1180):
    """Карточка поста X (нейтральная, без логотипа X): аватар-инициалы, имя, ник, текст крупно, дата. mark — фраза под маркер."""
    ft, fn, fh, fd = inter(64, "Bold"), inter(40, "Bold"), inter(34, "Medium"), inter(30, "Medium")
    lines = wrap(text, ft, w - 120)
    h = 200 + len(lines) * 84 + 110
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse((60, 56, 160, 156), fill=(30, 30, 34))
    ini = "".join(p[0] for p in name.split()[:2]).upper()
    d.text((110, 106), ini, font=inter(40, "Bold"), fill=WHITE, anchor="mm")
    d.text((184, 64), name, font=fn, fill=(15, 15, 20))
    d.text((184, 114), handle, font=fh, fill=(110, 118, 125))
    y = 196
    rects = []
    for ln in lines:
        d.text((60, y), ln, font=ft, fill=(15, 15, 20))
        if mark and mark in ln:
            x0 = 60 + text_w(ft, ln[:ln.index(mark)])
            bb = ft.getbbox(mark)
            rects.append((x0 + bb[0], y + bb[1], x0 + text_w(ft, mark), y + bb[3]))
        y += 84
    d.text((60, y + 30), date, font=fd, fill=(110, 118, 125))
    return im, rects


def big_card(num, caption, source, num_color=ORANGE, w=1500):
    """Тёмная карточка с крупной цифрой: «12 млн BTC» + подпись + источник."""
    fnum = mont(150, "Black"); fcap = inter(54, "Bold"); fsrc = inter(30, "Medium")
    cap_lines = wrap(caption, fcap, w - 160)
    h = 140 + 170 + len(cap_lines) * 68 + 110
    im = Image.new("RGB", (w, h), (24, 26, 30))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, outline=(60, 62, 70), width=2)
    d.text((w / 2, 120), num, font=fnum, fill=num_color, anchor="mt")
    y = 120 + 175
    for ln in cap_lines:
        d.text((w / 2, y), ln, font=fcap, fill=WHITE, anchor="mt"); y += 68
    d.text((w / 2, y + 36), source, font=fsrc, fill=(140, 146, 156), anchor="mt")
    return im


def list_card(title, items, shown, w=1400):
    """Список «за чем следить»: пункты появляются по одному (shown — сколько видно, дробная часть — проявление)."""
    ftit = mont(64, "Black"); fit = inter(52, "Bold")
    h = 150 + len(items) * 120 + 60
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(24, 26, 30, 255), outline=(60, 62, 70, 255), width=2)
    d.text((70, 60), title, font=ftit, fill=ORANGE)
    for i, it in enumerate(items):
        k = min(1.0, max(0.0, shown - i))
        if k <= 0:
            break
        y = 170 + i * 120
        a = int(255 * k)
        d.ellipse((70, y + 8, 110, y + 48), fill=ORANGE + (a,))
        d.text((90, y + 28), str(i + 1), font=inter(30, "Bold"), fill=(20, 20, 20, a), anchor="mm")
        d.text((140 - 30 * (1 - k), y), it, font=fit, fill=(255, 255, 255, a))
    return im


def keys_card(t, w=1500, h=760):
    """Два ключа: закрытый = пароль (знаешь только ты), открытый = видят все; стрелка открытый→закрытый перечёркнута."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(24, 26, 30, 255), outline=(60, 62, 70, 255), width=2)
    f1, f2 = mont(60, "Black"), inter(40, "Medium")
    for i, (x, name, sub, col) in enumerate([(w * 0.27, "ЗАКРЫТЫЙ", "твой пароль — знаешь только ты", ORANGE),
                                             (w * 0.73, "ОТКРЫТЫЙ", "его видят все", (120, 190, 255))]):
        k = ease_out((t - 0.15 - 0.6 * i) / 0.4)
        if k <= 0:
            continue
        a = int(255 * k)
        _key_icon(d, x, 250, 120, col + (a,), locked=(i == 0))
        d.text((x, 420), name, font=f1, fill=col + (a,), anchor="mt")
        for j, ln in enumerate(wrap(sub, f2, w * 0.46)):
            d.text((x, 500 + j * 50), ln, font=f2, fill=(220, 220, 225, a), anchor="mt")
    k = ease_out((t - 1.6) / 0.4)
    if k > 0:
        a = int(255 * k)
        y = 250
        d.line((w * 0.62, y, w * 0.40, y), fill=(200, 200, 200, a), width=8)
        d.polygon([(w * 0.40, y), (w * 0.43, y - 18), (w * 0.43, y + 18)], fill=(200, 200, 200, a))
        cx = w * 0.51
        d.line((cx - 50, y - 50, cx + 50, y + 50), fill=RED + (a,), width=14)
        d.line((cx - 50, y + 50, cx + 50, y - 50), fill=RED + (a,), width=14)
    return im


def _key_icon(d, x, y, s, col, locked=True):
    if locked:   # замок
        d.rounded_rectangle((x - s * 0.55, y - s * 0.1, x + s * 0.55, y + s * 0.75), 14, fill=col)
        d.arc((x - s * 0.38, y - s * 0.75, x + s * 0.38, y + s * 0.1), 180, 360, fill=col, width=int(s * 0.14))
        d.ellipse((x - 12, y + s * 0.22, x + 12, y + s * 0.22 + 24), fill=(24, 26, 30, 255))
    else:        # глаз — «видят все»
        d.ellipse((x - s * 0.75, y - s * 0.38, x + s * 0.75, y + s * 0.38), outline=col, width=int(s * 0.12))
        d.ellipse((x - s * 0.2, y - s * 0.2, x + s * 0.2, y + s * 0.2), fill=col)


def address_card(t, w=1500, h=760):
    """Адрес: пока не отправлял — ключ спрятан; отправил хоть раз — открытый ключ виден навсегда."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(24, 26, 30, 255), outline=(60, 62, 70, 255), width=2)
    f1, f2, fk = mont(52, "Black"), inter(40, "Medium"), inter(34, "Bold")
    for i, (x, title, sub) in enumerate([(w * 0.27, "НЕ ОТПРАВЛЯЛ", "ключ спрятан"), (w * 0.73, "ОТПРАВИЛ ХОТЬ РАЗ", "ключ виден навсегда")]):
        k = ease_out((t - 0.15 - 1.2 * i) / 0.4)
        if k <= 0:
            continue
        a = int(255 * k)
        ex, ey, ew, eh = x - 200, 170, 400, 250
        d.rounded_rectangle((ex, ey, ex + ew, ey + eh), 16, fill=(235, 235, 238, a))
        d.line((ex, ey, x, ey + eh * 0.55, ex + ew, ey), fill=(160, 160, 168, a), width=6)
        d.text((x, ey + eh + 50), title, font=f1, fill=(ORANGE if i else WHITE) + (a,), anchor="mt")
        d.text((x, ey + eh + 125), sub, font=f2, fill=(220, 220, 225, a), anchor="mt")
        if i:
            kk = ease_out((t - 1.8) / 0.5)
            if kk > 0:
                d.rounded_rectangle((x - 210, ey - 70, x + 210, ey - 10), 12, fill=(120, 190, 255, int(255 * kk)))
                d.text((x, ey - 40), "открытый ключ: 02a7…f3c9", font=fk, fill=(15, 20, 30, int(255 * kk)), anchor="mm")
    return im


def disclaimer(frame):
    f = inter(30, "Medium")
    s = "Не является инвестиционной рекомендацией"
    tw = text_w(f, s)
    lay = Image.new("RGBA", (int(tw) + 48, 54), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((0, 0, lay.width - 1, 53), 14, fill=(0, 0, 0, 150))
    ImageDraw.Draw(lay).text((24, 27), s, font=f, fill=(235, 235, 235, 255), anchor="lm")
    return over(frame, np.asarray(lay), 70, H - 190)


def tv_caption(frame, text="ГРАФИК: BTC/USD"):
    return over(frame, _cap(text), 0, 0)


@functools.lru_cache(4)
def _cap(text):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = mont(46, "Black")
    w = text_w(f, text)
    x, y = (W - w) / 2, H - 112
    for dx, dy in [(0, 3), (2, 2), (-2, 2)]:
        d.text((x + dx, y + dy), text, font=f, fill=(0, 0, 0, 150))
    d.text((x, y), text, font=f, fill=ORANGE)
    return np.asarray(im)


def label_on_tv(frame, text, color, y=120, t=1.0):
    """Пометка на графике (напр. «−26 % ЗА НЕДЕЛЮ»): плашка сверху по центру."""
    u = ease_out(t / 0.35)
    if u <= 0:
        return frame
    f = mont(56, "Black")
    w = text_w(f, text) + 60
    lay = Image.new("RGBA", (int(w), 90), (0, 0, 0, 0))
    g = ImageDraw.Draw(lay)
    g.rounded_rectangle((0, 0, w - 1, 89), 20, fill=color + (235,))
    g.text((w / 2, 45), text, font=f, fill=WHITE, anchor="mm")
    return over(frame, np.asarray(lay), (W - w) / 2, y - 30 * (1 - u), alpha=u)


@functools.lru_cache(32)
def credit_rgba(text):
    """Подпись источника видео: «Видео: CNBC» — мелко, белым с тенью."""
    f = inter(26, "Medium"); w = int(text_w(f, text)) + 30
    im = Image.new("RGBA", (w, 44), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for dx, dy in [(1, 2), (2, 2), (0, 2)]: d.text((8 + dx, 8 + dy), text, font=f, fill=(0, 0, 0, 170))
    d.text((8, 8), text, font=f, fill=(255, 255, 255, 235))
    return np.asarray(im)
