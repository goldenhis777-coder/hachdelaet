"""Монтаж «Бобра» в стиле образца №1 (Iman Gadzhi, docs/channels/bobr_refs.md): ведущий в двух ракурсах (общий/крупный —
кроп), графика поверх на слове из речи, нарезка b-roll, вспышка-переход, свой грейд поверх всего, тихая подложка.

Использование — из render.py эпизода:
    from pipeline import gstyle as G
    ed = G.Edit(audio="...mp3", host="heygen.mp4" | "photo.jpg", words="orus_words.json")
    ed.host(0, 12.5, "wide"); ed.host(12.5, 15, "close"); ed.broll(15, 15.5, "clip.mp4", src_in=2.0, flash=True)
    ed.add(G.Counter(...)); ...
    ed.render("out.mp4")            # или ed.still(t, "frame.jpg") / ed.sheet([t...], "sheet.jpg")
Время везде — секунды озвучки; ed.w("слово", k) — время начала k-го вхождения слова в расшифровке.
"""
import json
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 30
# Звуки — как у образца №1 (разбор 05.12.2026 по разделённому звуку, docs/channels/bobr_refs.md «Звуковые эффекты»):
# виды и их громкость относительно голоса (пик кадра 12 мс к медиане громких кадров речи) — assets/fx/sfx_bobr/levels.json.
SFX_COMP = 2.0      # поправка: при разделении часть энергии эффекта уходит в «тянущуюся» часть — у образца на ~2 дБ громче замера
MUSIC_LU = -23.0    # музыка-подложка на 23 LU тише голоса (у образца: голос −14,3 LUFS, музыка −37,3 LUFS)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FD = os.path.join(ROOT, "assets", "fonts")
CREAM, DIM, GOLD, RED, INK = (253, 247, 241), (176, 170, 160), (232, 205, 146), (232, 84, 76), (14, 16, 15)
FLASH = np.array([226, 249, 246], np.float32)


def font(weight, size):
    return ImageFont.truetype(os.path.join(FD, f"InterDisplay-{weight}.otf"), size)


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def fmt_num(v, dec=0):
    s = f"{v:,.{dec}f}".replace(",", " ").replace(".", ",")   # 18,7 — запятая, как принято в России
    return s


# ---------- элементы графики ----------
class Piece:
    """Кусок графики: RGBA-картинка, которая появляется в t_in (прозрачность + размытие → резкость + сдвиг вверх)."""

    def __init__(self, img, x, y, t_in, dur=0.32, rise=18):
        self.img, self.x, self.y, self.t_in, self.dur, self.rise = img, x, y, t_in, dur, rise

    def at(self, t):
        if t < self.t_in:
            return None
        p = ease((t - self.t_in) / self.dur)
        im = self.img
        if p < 1:
            im = im.filter(ImageFilter.GaussianBlur((1 - p) * 7))
            a = np.array(im)
            a[..., 3] = (a[..., 3].astype(np.float32) * p).astype(np.uint8)
            im = Image.fromarray(a)
        return im, self.x, int(self.y + (1 - p) * self.rise)


def text_img(text, f, fill=CREAM, spacing=0, shadow=True):
    box = f.getbbox(text)
    w = int(box[2] - box[0] + spacing * max(0, len(text) - 1)) + 8
    h = int(f.size * 1.35) + 8
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 4 - box[0]
    if spacing:
        for ch in text:
            d.text((x, 4), ch, font=f, fill=fill)
            x += f.getlength(ch) + spacing
    else:
        d.text((x, 4), text, font=f, fill=fill)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.55)))
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.alpha_composite(sh)
        out.alpha_composite(im)
        return out
    return im


def label_img(text):
    """Маленькая подпись капсом с разрядкой и тире впереди: «— КТО РЯДОМ»."""
    f = font("Medium", 20)
    t = text_img(text.upper(), f, DIM, spacing=3.4, shadow=False)
    im = Image.new("RGBA", (t.width + 46, t.height), (0, 0, 0, 0))
    ImageDraw.Draw(im).line([(2, t.height // 2 + 1), (34, t.height // 2 + 1)], fill=DIM, width=2)
    im.alpha_composite(t, (42, 0))
    return im


def glass(w, h, r=18, a=150):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], r, fill=(18, 20, 19, a), outline=(255, 255, 255, 46), width=2)
    return im


def check_icon(size=26, on=True):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([1, 1, size - 2, size - 2], fill=GOLD + (255,) if on else None, outline=GOLD + (255,), width=2)
    if on:
        d.line([(size * .28, size * .52), (size * .44, size * .68), (size * .74, size * .34)], fill=INK + (255,), width=3)
    return im


_SHADE = {}


def shade_img(box, a):
    """Мягкое тёмное пятно под графикой: box=(x0,y0,x1,y1)."""
    key = (box, round(a, 2))
    if key not in _SHADE:
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rounded_rectangle(box, 60, fill=int(150 * a))
        m = m.filter(ImageFilter.GaussianBlur(70))
        im = Image.new("RGBA", (W, H), (6, 7, 7, 0))
        im.putalpha(m)
        _SHADE.clear() if len(_SHADE) > 40 else None
        _SHADE[key] = im
    return _SHADE[key]


class Overlay:
    t0 = t1 = 0
    sfx = ()
    shade = None

    def pieces(self, t):
        return []


class Counter(Overlay):
    """Крупное число, которое «докручивается» (как счётчик), + подпись. money=True — золото и ₽."""

    def __init__(self, t0, t1, v0, v1, caption="", label="", x=1180, y=230, roll=0.9, suffix="", size=118, color=GOLD, after=None, dec=None):
        self.t0, self.t1, self.v0, self.v1, self.caption, self.label = t0, t1, v0, v1, caption, label
        # знаков после запятой: по умолчанию — как у конечного значения (18,7 → 1), целые — 0
        self.dec = dec if dec is not None else (0 if float(v1).is_integer() else len(f"{v1}".split(".")[1][:2]))
        self.x, self.y, self.roll, self.suffix, self.size, self.color, self.after = x, y, roll, suffix, size, color, after
        # у образца: пока число крутится — тиканье ~20 раз в секунду; падение в ноль — низкий удар (громче обычного, +5 дБ)
        self.sfx = [("tick", t0 + 0.03 + k * 0.05, (k % 3) * -1.0) for k in range(int(roll / 0.05))]
        if after:
            self.sfx.append(("thud", after[0], 5.0))
            self.sfx += [("tick", after[0] + 0.05 + k * 0.05, -1.0) for k in range(12)]
        self.lab = label_img(label) if label else None
        self.cap = text_img(caption, font("Regular", 34)) if caption else None

    def pieces(self, t):
        out = []
        if self.lab:
            out.append(Piece(self.lab, self.x + 4, self.y - 34, self.t0).at(t))
        p = ease((t - self.t0) / self.roll)
        v = self.v0 + (self.v1 - self.v0) * p
        if self.after and t >= self.after[0]:            # смена значения позже (например, в ноль, красным)
            q = ease((t - self.after[0]) / 0.7)
            v = self.v1 + (self.after[1] - self.v1) * q
        col = self.after[2] if (self.after and t >= self.after[0] and len(self.after) > 2) else self.color
        num = text_img(fmt_num(v, self.dec) + self.suffix, font("Light", self.size), col)
        out.append(Piece(num, self.x, self.y, self.t0).at(t))
        if self.cap:
            out.append(Piece(self.cap, self.x + 6, self.y + int(self.size * 1.18), self.t0 + 0.15).at(t))
        return out


class List(Overlay):
    """Список с подписью: пункты появляются на словах; strike — время зачёркивания; check — галочка."""

    def __init__(self, t0, t1, label, items, x=1240, y=200, size=38, panel=False, check=True, gap=62):
        self.t0, self.t1, self.items, self.x, self.y, self.size, self.panel, self.check, self.gap = t0, t1, items, x, y, size, panel, check, gap
        self.lab = label_img(label) if label else None
        # у образца: обычные надписи и списки без звука; пункты с галочкой — короткий «блик» на каждом
        self.sfx = [("glint", it[1], 0.0) for it in items] if check else []

    def pieces(self, t):
        out = []
        n = len(self.items)
        if self.panel:
            wmax = max(font("Regular", self.size).getlength(it[0]) for it in self.items) + 120
            out.append(Piece(glass(int(wmax), 70 + n * self.gap), self.x - 30, self.y - 56, self.t0, dur=0.25, rise=8).at(t))
        if self.lab:
            out.append(Piece(self.lab, self.x, self.y - 34, self.t0).at(t))
        for i, it in enumerate(self.items):
            text, ti = it[0], it[1]
            strike = it[2] if len(it) > 2 else None
            bold = it[3] if len(it) > 3 else False
            y = self.y + 12 + i * self.gap
            if self.check:
                out.append(Piece(check_icon(28, True), self.x, y + 8, ti).at(t))
            im = text_img(text, font("SemiBold" if bold else "Regular", self.size), CREAM)
            if strike is not None and t >= strike:
                p = ease((t - strike) / 0.35)
                im = im.copy()
                a = np.array(im).astype(np.float32)
                a[..., :3] *= 0.62
                im = Image.fromarray(a.astype(np.uint8))
                d = ImageDraw.Draw(im)
                yy = im.height // 2 + 2
                d.line([(4, yy), (4 + (im.width - 8) * p, yy)], fill=CREAM + (255,), width=3)
            out.append(Piece(im, self.x + (44 if self.check else 0), y, ti).at(t))
        return out


class Quote(Overlay):
    """Фраза собирается по словам в такт речи; bold — набор слов жирнее; lines — разбивка на строки."""

    def __init__(self, t0, t1, lines, times, bold=(), x=1150, y=330, size=54):
        self.t0, self.t1, self.lines, self.times, self.bold, self.x, self.y, self.size = t0, t1, lines, times, set(bold), x, y, size
        self.sfx = []   # у образца цитаты по словам — без звука

    def pieces(self, t):
        out, k = [], 0
        for li, line in enumerate(self.lines):
            x = self.x
            for wd in line.split():
                f = font("SemiBold" if wd.strip(",.!?«»—") in self.bold else "Light", self.size)
                im = text_img(wd, f)
                ti = self.times[k] if k < len(self.times) else self.times[-1]
                out.append(Piece(im, x, self.y + li * int(self.size * 1.22), ti, dur=0.28, rise=12).at(t))
                x += int(f.getlength(wd + " "))
                k += 1
        return out


class Card(Overlay):
    """Стеклянная карточка: подпись + строки (строка: (текст, время, жирная?))."""

    def __init__(self, t0, t1, label, rows, x=1230, y=260, w=560, size=38):
        self.t0, self.t1, self.label, self.rows, self.x, self.y, self.w, self.size = t0, t1, label, rows, x, y, w, size
        self.sfx = [("click", t0, 0.0)]   # у образца карточка-виджет («Win a MacBook») появляется со щелчком

    def pieces(self, t):
        h = 80 + len(self.rows) * int(self.size * 1.55)
        out = [Piece(glass(self.w, h), self.x, self.y, self.t0, dur=0.3, rise=10).at(t)]
        if self.label:
            out.append(Piece(label_img(self.label), self.x + 28, self.y + 24, self.t0 + .05).at(t))
        for i, r in enumerate(self.rows):
            im = text_img(r[0], font("SemiBold" if (len(r) > 2 and r[2]) else "Regular", self.size), CREAM, shadow=False)
            out.append(Piece(im, self.x + 28, self.y + 62 + i * int(self.size * 1.55), r[1]).at(t))
        return out


class BankCard(Overlay):
    """Карточка счёта: «доступный баланс» докручивается, в строке поиска печатается вопрос."""

    def __init__(self, t0, t1, v1, query="", t_query=None, x=560, y=700, bank="ЛИЧНЫЙ СЧЁТ"):
        self.t0, self.t1, self.v1, self.query, self.tq, self.x, self.y, self.bank = t0, t1, v1, query, t_query, x, y, bank
        # у образца: карточка/чек выезжает — «удар со шлейфом», сумма крутится — тиканье
        self.sfx = [("impact", t0, 0.0)] + [("tick", t0 + 0.25 + k * 0.05, (k % 3) * -1.0) for k in range(21)]

    def pieces(self, t):
        w, h = 800, 250
        base = glass(w, h, r=22, a=170)
        d = ImageDraw.Draw(base)
        d.ellipse([28, 28, 44, 44], fill=GOLD + (255,))
        d.text((56, 24), self.bank, font=font("Medium", 18), fill=DIM)
        d.text((w - 140, 24), "•••• 7210", font=font("Regular", 18), fill=DIM)
        d.text((30, 58), "Доступный баланс", font=font("Regular", 20), fill=DIM)
        out = [Piece(base, self.x, self.y, self.t0, dur=0.45, rise=40).at(t)]
        p = ease((t - self.t0 - 0.2) / 1.1)
        num = text_img(fmt_num(self.v1 * p) + " ₽", font("SemiBold", 96), GOLD)
        out.append(Piece(num, self.x + 22, self.y + 92, self.t0 + 0.15).at(t))
        if self.tq is not None and t >= self.tq:
            n = int(min(len(self.query), (t - self.tq) / 0.045))
            bar = Image.new("RGBA", (440, 46), (0, 0, 0, 0))
            bd = ImageDraw.Draw(bar)
            bd.rounded_rectangle([0, 0, 439, 45], 22, fill=(40, 42, 40, 230), outline=(255, 255, 255, 50), width=1)
            bd.ellipse([16, 13, 32, 29], outline=DIM, width=2)
            bd.line([(30, 27), (36, 33)], fill=DIM, width=2)
            caret = "|" if int(t * 2.5) % 2 == 0 or n < len(self.query) else ""
            bd.text((46, 10), self.query[:n] + caret, font=font("Regular", 21), fill=CREAM)
            out.append(Piece(bar, self.x + w - 470, self.y + 16, self.tq, dur=0.2, rise=6).at(t))
        return out


TG_DEFAULT = dict(avatar=os.path.join(ROOT, "assets", "vanya_tg_avatar.png"), name="Дядя Ваня", subs="закрытый клуб",
                  desc=["Финансовая грамотность", "для обычных людей."])   # утверждено владельцем 05.12.2026


class TGCard(Overlay):
    """Карточка Telegram-канала для ТГ-байта (стекло справа). Текст по умолчанию — TG_DEFAULT."""

    def __init__(self, t0, t1, avatar, name, subs, desc, link_t, x=1150, y=170):
        self.t0, self.t1, self.av, self.name, self.subs, self.desc, self.link_t, self.x, self.y = t0, t1, avatar, name, subs, desc, link_t, x, y
        self.sfx = [("click", t0, 0.0), ("glint", link_t, 0.0)]

    def pieces(self, t):
        w, h = 640, 306 + 40 * len(self.desc) + 26
        c = glass(w, h, r=24, a=175)
        av = Image.open(self.av).convert("RGBA").resize((150, 150))
        m = Image.new("L", (150, 150), 0)
        ImageDraw.Draw(m).ellipse([0, 0, 149, 149], fill=255)
        c.paste(av, ((w - 150) // 2, 34), m)
        d = ImageDraw.Draw(c)
        tw = font("SemiBold", 34).getlength(self.name)
        d.text(((w - tw) / 2, 200), self.name, font=font("SemiBold", 34), fill=CREAM)
        sw = font("Regular", 24).getlength(self.subs)
        d.text(((w - sw) / 2, 248), self.subs, font=font("Regular", 24), fill=DIM)
        y = 300
        for line in self.desc:                      # описание — по центру, как название
            lw = font("Regular", 28).getlength(line)
            d.text(((w - lw) / 2, y), line, font=font("Regular", 28), fill=CREAM)
            y += 40
        out = [Piece(c, self.x, self.y, self.t0, dur=0.4, rise=24).at(t)]
        link = text_img("↓  ссылка — первой строкой в описании", font("Medium", 28), GOLD)
        out.append(Piece(link, self.x + 22, self.y + h + 22, self.link_t).at(t))
        return out


class Chapter(Overlay):
    """Карточка пункта на весь кадр: «ПУНКТ 01 — ИЗ 05» + название, ряд из N ячеек, текущая загорается."""
    full = True

    def __init__(self, t0, t1, n, total, title, names, prefix="Пункт"):
        self.t0, self.t1, self.n, self.total, self.title, self.names, self.prefix = t0, t1, n, total, title, names, prefix
        # у образца: доска главы появляется — «удар со шлейфом», фишка встаёт на клетку — стук и низкий удар
        self.sfx = [("impact", t0, 0.0), ("knock", t0 + 0.55, 0.0), ("thud", t0 + 0.6, 0.0)]

    def frame(self, t):
        bg = np.zeros((H, W, 3), np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        glow = np.exp(-(((xx - W * .5) / (W * .55)) ** 2 + ((yy - H * .62) / (H * .45)) ** 2))
        bg += glow[..., None] * np.array([46, 34, 20], np.float32) + 8
        im = Image.fromarray(bg.clip(0, 255).astype(np.uint8)).convert("RGBA")
        p = ease((t - self.t0) / 0.5)
        cw, gap = 250, 22
        x0 = (W - (self.total * cw + (self.total - 1) * gap)) // 2
        for i in range(self.total):
            x = x0 + i * (cw + gap)
            cur = i + 1 == self.n
            done = i + 1 < self.n
            cell = Image.new("RGBA", (cw, 150), (0, 0, 0, 0))
            d = ImageDraw.Draw(cell)
            lit = cur and t > self.t0 + 0.55
            d.rounded_rectangle([0, 0, cw - 1, 149], 16, fill=(30, 28, 24, 220) if not lit else (64, 52, 30, 235),
                                outline=GOLD + (255,) if lit else (255, 255, 255, 40), width=2 if lit else 1)
            d.text((20, 18), f"{i + 1:02d}", font=font("Medium", 22), fill=GOLD if (lit or done) else DIM)
            d.text((20, 96), self.names[i], font=font("Regular", 24), fill=CREAM if (lit or done) else DIM)
            a = np.array(cell)
            a[..., 3] = (a[..., 3] * ease((t - self.t0 - 0.06 * i) / 0.4)).astype(np.uint8)
            im.alpha_composite(Image.fromarray(a), (x, 640 + int((1 - p) * 30)))
        lab = label_img(f"{self.prefix} {self.n:02d} — из {self.total:02d}")
        fs = 92                                     # длинное название — уменьшаем, чтобы влезло в кадр
        while fs > 50 and font("Light", fs).getlength(self.title) > W - max(x0, 120) - 80:
            fs -= 4
        tx = x0 if font("Light", fs).getlength(self.title) <= W - x0 - 80 else 120
        tt = text_img(self.title, font("Light", fs))
        for pc in [Piece(lab, tx, 330, self.t0 + 0.1), Piece(tt, tx - 4, 372, self.t0 + 0.2, dur=0.45, rise=24)]:
            r = pc.at(t)
            if r:
                im.alpha_composite(r[0], (r[1], r[2]))
        return np.array(im.convert("RGB")).astype(np.float32)


def footer_img(parts, size=20, spacing=2.6, slant=0.22, stretch=1.28, bar=62):
    """Постоянная подпись внизу на весь ролик — как у образца (рилс «TELEGRAM – @…»): чёрная полоса по низу кадра,
    по центру — широкий жирный курсив капсом с разрядкой; parts — [(текст, цвет)]. Возвращает картинку W×bar."""
    f = ImageFont.truetype(os.path.join(FD, "Montserrat-VF.ttf"), size)
    f.set_variation_by_axes([800])                       # ExtraBold
    w = int(sum(sum(f.getlength(ch) + spacing for ch in t) for t, _ in parts)) + 40
    h = int(size * 1.6) + 12
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 20
    for t, col in parts:
        for ch in t:
            d.text((x, 6), ch, font=f, fill=col + (255,))
            x += f.getlength(ch) + spacing
    im = im.resize((int(w * stretch), h), Image.LANCZOS)                       # растянуть по ширине — «широкий» шрифт
    w2 = im.width
    im = im.transform((w2 + int(h * slant), h), Image.AFFINE, (1, slant, -h * slant, 0, 1, 0), resample=Image.BICUBIC)
    out = Image.new("RGBA", (W, bar), (0, 0, 0, 255))
    out.alpha_composite(im, ((W - im.width) // 2, (bar - h) // 2 + 1))
    return out


FOOTER_WHITE = (236, 236, 236)
FOOTER_YELLOW = (226, 234, 110)     # бледно-жёлтый, как «@INSTARDING» у образца


# ---------- грейд ----------
def _curve(pts):
    xs, ys = zip(*pts)
    return np.interp(np.arange(256), xs, ys).astype(np.float32)


LUT = np.stack([_curve([(0, 2), (40, 24), (128, 122), (200, 212), (255, 252)]),     # R — тёплые светлые
                _curve([(0, 5), (40, 26), (128, 118), (200, 202), (255, 246)]),
                _curve([(0, 8), (40, 29), (128, 112), (200, 188), (255, 232)])])    # B — чуть бирюзовые тени, тёплые света
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGN = (1 - 0.42 * (((_xx - W / 2) / (W * .62)) ** 2 + ((_yy - H / 2) / (H * .70)) ** 2)).clip(0.45, 1)[..., None]


def grade(f, sat=0.9):
    u = f.clip(0, 255).astype(np.uint8)
    g = np.stack([LUT[c][u[..., c]] for c in range(3)], -1)
    m = g.mean(-1, keepdims=True)
    g = m + sat * (g - m)
    return g * VIGN


# ---------- источники кадров ----------
class Reader:
    """Последовательное чтение видео в кадры W×H (cover) с нужного времени."""

    def __init__(self, path, start=0.0, dur=None, size=(W, H)):
        self.w, self.h = size
        vf = f"scale={self.w}:{self.h}:force_original_aspect_ratio=increase,crop={self.w}:{self.h},fps={FPS}"
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", path] + (["-t", f"{dur:.3f}"] if dur else []) + \
              ["-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.last = np.zeros((self.h, self.w, 3), np.float32)

    def next(self):
        b = self.p.stdout.read(self.w * self.h * 3)
        if len(b) == self.w * self.h * 3:
            self.last = np.frombuffer(b, np.uint8).reshape(self.h, self.w, 3).astype(np.float32)
        return self.last

    def close(self):
        """Закрыть ffmpeg: иначе процесс висит на полном канале и держит память декодера."""
        try:
            self.p.stdout.close()
            self.p.kill()
            self.p.wait(timeout=5)
        except Exception:
            pass

    def one(self):
        f = self.next()
        self.close()
        return f


def crop_close(f, fx=0.5, fy=0.33, z=1.55, place=(0.40, 0.36)):
    """Второй ракурс из того же кадра: приближение z, лицо (fx,fy) ставится в точку place кадра."""
    h, w = f.shape[:2]
    cw, ch = w / z, h / z
    x0 = min(max(fx * w - place[0] * cw, 0), w - cw)
    y0 = min(max(fy * h - place[1] * ch, 0), h - ch)
    c = f[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
    return np.array(Image.fromarray(c.clip(0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(np.float32)


# ---------- монтаж ----------
class Edit:
    def __init__(self, audio, host, words=None, face=(0.5, 0.33), words_offset=0.0):
        self.audio, self.hostsrc, self.face, self.woff = audio, host, face, words_offset
        self.dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
                                        capture_output=True, text=True).stdout)
        self.segs, self.ovs, self.flashes, self.sfx = [], [], [], []
        self.words = []
        if words and os.path.exists(words):
            for s in json.load(open(words))["segments"]:
                self.words += [{**x, "s": x["s"] + words_offset, "e": x["e"] + words_offset} for x in s["words"]]

    def w(self, word, k=1, end=False):
        """Время k-го вхождения слова (начало слова, по расшифровке)."""
        n = 0
        key = word.lower().strip(",.!?«»—:")
        for x in self.words:
            if x["w"].lower().strip(",.!?«»—:…") .startswith(key):
                n += 1
                if n == k:
                    return x["e"] if end else x["s"]
        raise KeyError(f"нет слова «{word}» №{k}")

    def after(self, word, t, end=False):
        """Первое вхождение слова, начинающееся не раньше t."""
        key = word.lower().strip(",.!?«»—:")
        for x in self.words:
            if x["s"] >= t - 0.05 and x["w"].lower().strip(",.!?«»—:…").startswith(key):
                return x["e"] if end else x["s"]
        raise KeyError(f"нет слова «{word}» после {t:.2f}")

    def seq(self, t, words):
        """Времена слов фразы подряд, начиная с t."""
        out = []
        for wd in words:
            t = self.after(wd, t)
            out.append(t)
            t += 0.01
        return out

    def host(self, t0, t1, angle="wide"):
        self.segs.append(("host", t0, t1, angle))

    def broll(self, t0, t1, clip, src_in=0.0, flash_in=False, flash_out=False):
        self.segs.append(("broll", t0, t1, (clip, src_in)))
        for i, (on, tf) in enumerate(((flash_in, t0), (flash_out, t1))):
            if on:
                self.flashes.append(tf)
                if i == 0:
                    self.sfx.append(("glint", tf, 0.0))   # у образца на входе в нарезку — короткий «блик» (0:23, 0:44)

    def add(self, ov):
        self.ovs.append(ov)
        self.sfx += list(getattr(ov, "sfx", []))

    def _seg(self, t):
        for s in self.segs:
            if s[1] <= t < s[2]:
                return s
        return self.segs[-1]

    def _host_frame(self, f_wide, angle):
        if angle == "close":
            return crop_close(f_wide, *self.face)
        return f_wide

    def frames(self, ts):
        """Кадры для набора времён (для листа/кадров): хост — из картинки или видео (ищем кадр seek'ом)."""
        out = []
        for t in ts:
            out.append(self._compose(t, self._host_at(t), self._broll_at(t)))
        return out

    def _host_at(self, t):
        if self.hostsrc.lower().endswith((".jpg", ".png", ".jpeg")):
            if not hasattr(self, "_still"):
                im = Image.open(self.hostsrc).convert("RGB")
                r = max(W / im.width, H / im.height)
                im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
                l, tp = (im.width - W) // 2, (im.height - H) // 2
                self._still = np.array(im.crop((l, tp, l + W, tp + H))).astype(np.float32)
            return self._still
        return Reader(self.hostsrc, start=t, dur=0.2).one()

    def _broll_at(self, t):
        s = self._seg(t)
        if s[0] != "broll":
            return None
        clip, src_in = s[3]
        return Reader(clip, start=src_in + (t - s[1]), dur=0.2).one()

    def _compose(self, t, host_wide, broll):
        s = self._seg(t)
        full = next((o for o in self.ovs if getattr(o, "full", False) and o.t0 <= t < o.t1), None)
        if full is not None:
            f = full.frame(t)
            g = grade(f, sat=1.0) * 0.5 + f * 0.5
        else:
            f = broll if (s[0] == "broll" and broll is not None) else self._host_frame(host_wide, s[3] if s[0] == "host" else "wide")
            g = grade(f, sat=0.92 if s[0] == "broll" else 0.9)
        img = Image.fromarray(g.clip(0, 255).astype(np.uint8)).convert("RGBA")
        sh = [o for o in self.ovs if not getattr(o, "full", False) and o.t0 <= t < o.t1 and getattr(o, "shade", None)]
        for o in sh:   # притемнение фона под графикой (книжный шкаф), появляется вместе с ней
            a = ease((t - o.t0) / 0.3)
            img.alpha_composite(shade_img(o.shade, a))
        for o in self.ovs:
            if getattr(o, "full", False) or not (o.t0 <= t < o.t1):
                continue
            for pc in o.pieces(t):
                if pc:
                    img.alpha_composite(pc[0], (max(0, pc[1]), max(0, pc[2])))
        if getattr(self, "footer", None) is not None:      # постоянная подпись внизу — на весь ролик
            fi = self.footer
            img.alpha_composite(fi, (0, H - fi.height))
        g = np.array(img.convert("RGB")).astype(np.float32)
        # вспышка-переход (поверх всего, и графики тоже): 2 кадра пересвета, затем 3 кадра «садится» экспозиция
        for tf in self.flashes:
            k = round((t - tf) * FPS)
            if k == -1:
                g = g * 0.35 + FLASH * 0.65
            elif k == 0:
                g = g * 0.1 + FLASH * 0.9
            elif 1 <= k <= 3:
                g = g * [1.55, 1.3, 1.12][k - 1]
        return g.clip(0, 255).astype(np.uint8)

    def still(self, t, path):
        Image.fromarray(self.frames([t])[0]).save(path, quality=90)

    def sheet(self, ts, path, cols=4, tw=480):
        th = tw * H // W
        rows = (len(ts) + cols - 1) // cols
        sh = Image.new("RGB", (cols * (tw + 6) + 6, rows * (th + 30) + 6), (18, 18, 18))
        d = ImageDraw.Draw(sh)
        for i, t in enumerate(ts):   # по одному кадру — память не копится (у песочницы мало ОЗУ)
            f = self._compose(t, self._host_at(t), self._broll_at(t))
            x, y = 6 + (i % cols) * (tw + 6), 6 + (i // cols) * (th + 30)
            sh.paste(Image.fromarray(f).resize((tw, th)), (x, y))
            del f
            d.text((x + 4, y + th + 4), f"{int(t // 60)}:{t % 60:05.2f}", font=font("Medium", 18), fill=GOLD)
        sh.save(path, quality=86)

    # ---------- рендер ----------
    def render(self, out, music=True, music_db=-24, t_end=None):
        t_end = t_end or self.dur
        n = int(t_end * FPS)
        tmpv = out + ".video.mp4"
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                "-i", "-", "-c:v", "libx264", "-preset", os.environ.get("GSTYLE_PRESET", "medium"), "-crf", os.environ.get("GSTYLE_CRF", "14"),
                                "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmpv],
                               stdin=subprocess.PIPE)
        still = self.hostsrc.lower().endswith((".jpg", ".png", ".jpeg"))
        hr = None if still else Reader(self.hostsrc)
        br, br_seg = None, None
        for i in range(n):
            t = i / FPS
            hw = self._host_at(t) if still else hr.next()
            s = self._seg(t)
            bf = None
            if s[0] == "broll":
                if br_seg is not s:
                    if br:
                        br.close()
                    br, br_seg = Reader(s[3][0], start=s[3][1], dur=s[2] - s[1] + 0.2), s
                bf = br.next()
            enc.stdin.write(self._compose(t, hw, bf).tobytes())
            if i % (FPS * 10) == 0:
                print(f"  {t:5.1f} / {t_end:.1f} с", flush=True)
        enc.stdin.close()
        enc.wait()
        for r in (br, hr):
            if r:
                r.close()
        self._mix(out + ".audio.wav", t_end, music, music_db)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-i", out + ".audio.wav", "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact", "-bsf:v", "filter_units=remove_types=6", "-metadata:s", "handler_name=", "-metadata:s", "vendor_id=", out], check=True)  # без метаданных (правило владельца 07.12.2026)
        os.remove(tmpv)
        os.remove(out + ".audio.wav")

    def remix(self, video, out, music=True, music_db=-24):
        """Только пересобрать звук (картинка та же): video — прошлый рендер этого же монтажа."""
        wav = out + ".audio.wav"
        self._mix(wav, self.dur, music, music_db)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "256k", "-shortest", "-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact", "-bsf:v", "filter_units=remove_types=6", "-metadata:s", "handler_name=", "-metadata:s", "vendor_id=", out], check=True)  # без метаданных (правило владельца 07.12.2026)
        os.remove(wav)

    def _mix(self, out, t_end, music, music_db):
        sr = 48000
        voice = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", self.audio, "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"],
                                             capture_output=True).stdout, np.float32).reshape(-1, 2)
        n = int(t_end * sr)
        mix = np.zeros((n, 2), np.float32)
        mix[:min(n, len(voice))] += voice[:n]
        if music:
            m = ambient_bed(t_end, sr)
            # тихо под голосом, чуть громче в паузах (мягкое «подныривание»)
            env = np.abs(mix[:, 0])
            k = int(sr * 0.25)
            env = np.convolve(env, np.ones(k) / k, "same")
            duck = 1 - 0.45 * np.clip(env / (env.max() * 0.25 + 1e-6), 0, 1)
            md = m * duck[:, None]
            # громкость подложки — как у образца: на MUSIC_LU тише голоса по LUFS
            g = lufs(voice[:n], sr) + MUSIC_LU - lufs(md, sr)
            mix += md * (10 ** (g / 20))
        lv = json.load(open(os.path.join(ROOT, "assets", "fx", "sfx_bobr", "levels.json")))
        fr = int(0.012 * sr)
        vm = voice[:, 0]
        k = len(vm) // fr
        vdb = 10 * np.log10((vm[:k * fr].reshape(k, fr) ** 2).mean(1) + 1e-12)
        vref = float(np.median(vdb[vdb > np.percentile(vdb, 60)]))   # уровень голоса — как мерили у образца
        cache = {}
        for name, t, db in self.sfx:
            p = os.path.join(ROOT, "assets", "fx", "sfx_bobr", f"{name}.wav")
            if not os.path.exists(p) or t >= t_end or t < 0 or name not in lv:
                continue
            if name not in cache:
                s = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"],
                                                 capture_output=True).stdout, np.float32).reshape(-1, 2)
                m0 = s[:, 0]
                kk = max(1, len(m0) // fr)
                peak = 10 * np.log10(max(((m0[:kk * fr].reshape(kk, fr) ** 2).mean(1)).max(), 1e-12))
                cache[name] = (s, peak)
            s, peak = cache[name]
            g = vref + lv[name] + SFX_COMP + db - peak        # пик звука = уровень голоса + громкость вида у образца
            a = int(t * sr)
            b = min(n, a + len(s))
            mix[a:b] += s[:b - a] * (10 ** (g / 20))
        tmp = out + ".raw.wav"
        import wave
        with wave.open(tmp, "wb") as wv:
            wv.setnchannels(2)
            wv.setsampwidth(2)
            wv.setframerate(sr)
            wv.writeframes((mix.clip(-1, 1) * 32767).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(sr), out], check=True)
        os.remove(tmp)


def lufs(x, sr):
    """Интегральная громкость (LUFS) через ffmpeg ebur128."""
    import tempfile
    import wave as _w
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        p = f.name
    x2 = x if x.ndim == 2 else np.stack([x, x], -1)
    with _w.open(p, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x2, -1, 1) * 32767).astype(np.int16).tobytes())
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", p, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    os.remove(p)
    v = [l for l in r.splitlines() if l.strip().startswith("I:")]
    return float(v[-1].split()[1]) if v else -70.0


def ambient_bed(dur, sr=48000, bpm=60, seed=3):
    """Своя тихая атмосферная подложка: мягкий пэд (Am–F–C–G) + глубокий бас, ноты меняются каждые ~2,5 с."""
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    t = np.arange(n) / sr
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    bass = [33, 29, 36, 31]
    step = 2.5
    out = np.zeros(n, np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    for i in range(int(dur / step) + 1):
        a, b = int(i * step * sr), min(n, int((i + 1) * step * sr + 0.8 * sr))
        if a >= n:
            break
        tt = t[a:b] - t[a]
        env = np.minimum(1, tt / 0.9) * np.exp(-np.maximum(0, tt - step) / 0.5)
        ch = chords[i % 4]
        pad = sum(np.sin(2 * np.pi * hz(m) * tt + rng.uniform(0, 6)) * 0.12 + np.sin(2 * np.pi * hz(m) * 1.003 * tt) * 0.06 for m in ch)
        sub = np.sin(2 * np.pi * hz(bass[i % 4]) * tt) * 0.55
        out[a:b] += ((pad + sub) * env).astype(np.float32)
    # мягкий фильтр (сглаживание) и небольшая стереоширина
    k = 64
    out = np.convolve(out, np.ones(k) / k, "same").astype(np.float32)
    out /= np.abs(out).max() + 1e-6
    d = int(0.012 * sr)
    st = np.stack([out, np.r_[np.zeros(d, np.float32), out[:-d]]], -1)
    return st
