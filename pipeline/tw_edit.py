"""Монтаж «Трейд Воркера» (docs/channels/tradeworker.md): стиль COIN 22 + «Ленивый инвестор».

Время монтажного листа — секунды ИСХОДНОЙ записи владельца (экран + голос). Паузы длиннее PAUSE_MAX режутся
одновременно в звуке и в картинке (cut_pauses), дальше всё пересчитывается в выходное время.

Слои кадра:
  host   — ведущий на весь экран (пока фото вместо HeyGen): план wide / close, медленный наезд, плашка Telegram
  chart  — запись экрана владельца (кроп графика) + ведущий в окошке слева снизу + жёлтая подпись «ГРАФИК: …»
  news   — статья целиком: прокрутка сверху вниз, маркер по очереди на нужные фразы, наезд, размытые тёмные края
  clip   — видеоклип (сюжет, интервью) на весь экран
поверх: big (крупная цифра/вопрос, влёт букв с размытием, стопка строк), chapter (заставка главы ~1,8 с),
        sting (заставка канала), glitch (переход 0,8 с: картинка рвётся, голос «заикается»), dip (провал в чёрное).
Звук: голос (вырезанные паузы, микро-кроссфейды), тёмная подложка (в хуке тише голоса на 18 LU, дальше на 27 LU),
громче на заставке канала, «заикание» голоса на глитчах, провал звука на dip; итог −14 LUFS.
"""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1920, 1080, 30, 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FD = os.path.join(ROOT, "assets", "fonts")
ACCENT = (255, 176, 46)
WHITE = (255, 255, 255)
GLOW = (150, 90, 255)
PAUSE_MAX, PAUSE_KEEP = 0.45, 0.30


def font(name, size, wght=None):
    f = ImageFont.truetype(os.path.join(FD, name), size)
    if wght is not None:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


F_BIG = lambda s: font("Oswald-VF.ttf", s, 700)
F_CH = lambda s: font("Montserrat-Black.ttf", s)
F_UI = lambda s: font("Montserrat-VF.ttf", s, 800)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


# ---------------------------------------------------------------- время: вырезание пауз
def cut_pauses(words, total, pmax=PAUSE_MAX, keep=PAUSE_KEEP, start=0.0, end=None):
    """Интервалы исходника [(a, b)], которые оставляем: всё, кроме середины пауз длиннее pmax."""
    end = end or total
    ws = [w for w in words if w["e"] > start and w["s"] < end]
    keepi, cur = [], start
    prev_e = start
    for w in ws:
        gap = w["s"] - prev_e
        if gap > pmax:
            a = prev_e + keep / 2
            b = w["s"] - keep / 2
            keepi.append((cur, a)); cur = b
        prev_e = max(prev_e, w["e"])
    keepi.append((cur, end))
    return [(round(a, 3), round(b, 3)) for a, b in keepi if b - a > 0.02]


def insert_gap(keep, at, dur):
    """Вставка паузы-вставки (заставка канала) в исходное время at: элемент ("gap", dur) в списке интервалов."""
    out, done = [], False
    for a, b in keep:
        if not done and a < at < b:
            out += [(a, at), ("gap", dur), (at, b)]; done = True
        elif not done and at <= a:
            out += [("gap", dur), (a, b)]; done = True        # точка попала в вырезанную паузу — вставка перед куском
        else:
            out.append((a, b))
    return out


class TimeMap:
    """keep: [(a, b) | ("gap", dur)] — куски исходника и вставки без исходника (заставка)."""

    def __init__(self, keep):
        self.keep = keep
        lens = [(k[1] if k[0] == "gap" else k[1] - k[0]) for k in keep]
        self.out0 = np.cumsum([0] + lens)[:-1]
        self.lens = lens
        self.dur = float(sum(lens))

    def o(self, s):
        """исходное время → выходное (паузы, попавшие в вырез, прижимаются к краю)"""
        for k, o0, L in zip(self.keep, self.out0, self.lens):
            if k[0] == "gap":
                continue
            a, b = k
            if s < a:
                return float(o0)
            if s <= b:
                return float(o0 + s - a)
        return self.dur

    def gap_out(self, i=0):
        g = [(o0, L) for k, o0, L in zip(self.keep, self.out0, self.lens) if k[0] == "gap"]
        return g[i] if g else None


# ---------------------------------------------------------------- картинки
def cover(im, w=W, h=H):
    r = max(w / im.width, h / im.height)
    im2 = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = (im2.width - w) // 2, (im2.height - h) // 2
    return im2.crop((x, y, x + w, y + h))


def zoom_frame(img, z, cx=0.5, cy=0.5):
    """img (W×H или больше) → кадр W×H c увеличением z вокруг точки (cx, cy) в долях."""
    iw, ih = img.size
    cw, ch = iw / z, ih / z
    x0 = min(max(cx * iw - cw / 2, 0), iw - cw)
    y0 = min(max(cy * ih - ch / 2, 0), ih - ch)
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    return m


def glow_frame(w, h, r, color=GLOW, spread=22, alpha=170):
    pad = spread * 2
    g = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((pad, pad, pad + w, pad + h), r + 4, fill=color + (alpha,))
    g = g.filter(ImageFilter.GaussianBlur(spread))
    ImageDraw.Draw(g).rounded_rectangle((pad - 2, pad - 2, pad + w + 1, pad + h + 1), r + 2, outline=color + (230,), width=3)
    return g, pad


def text_layer(text, f, fill=WHITE, shadow=True, stroke=0, ref=None):
    """ref — строка, по которой берётся вертикальная рамка (чтобы у отдельных букв была общая базовая линия)."""
    box = f.getbbox(text, stroke_width=stroke)
    if ref is not None:
        rb = f.getbbox(ref, stroke_width=stroke)
        box = (box[0], rb[1], box[2], rb[3])
    w, h = box[2] - box[0] + 80, box[3] - box[1] + 80
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((40 - box[0], 44 - box[1]), text, font=f, fill=(0, 0, 0, 230))
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        im.alpha_composite(sh); im.alpha_composite(sh)
    d.text((40 - box[0], 40 - box[1]), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=fill)
    return im


def paste_rgba(base, layer, x, y, alpha=1.0):
    if alpha <= 0:
        return
    if alpha < 1:
        layer = layer.copy(); a = layer.getchannel("A").point(lambda v: int(v * alpha)); layer.putalpha(a)
    base.alpha_composite(layer, (int(x), int(y))) if base.mode == "RGBA" else base.paste(layer, (int(x), int(y)), layer)


class Host:
    """Ведущий из фото (до HeyGen): общий и крупный план, окошко для графиков."""

    def __init__(self, path, face=(0.50, 0.30)):
        self.src = Image.open(path).convert("RGB")
        self.base = cover(self.src, int(W * 1.6), int(H * 1.6))   # запас под наезд и крупный план
        self.face = face

    def frame(self, plan, u):
        z0 = 1.0 if plan == "wide" else 1.32
        z = z0 * (1.0 + 0.035 * ease(u))
        cy = 0.5 if plan == "wide" else self.face[1] + 0.12
        return zoom_frame(self.base, z, self.face[0], cy)

    def pip(self, w, h, u):
        f = zoom_frame(self.base, 1.75 * (1 + 0.02 * u), self.face[0], self.face[1] + 0.06)
        return f.resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- оверлеи
class Big:
    """Крупная цифра / вопрос как у COIN 22: буквы влетают слева направо с размытием, стопка строк, ~3–5 с."""

    def __init__(self, t, lines, dur=3.6, pos=(0.5, 0.5), size=150):
        self.t, self.lines, self.dur, self.pos, self.size = t, lines, dur, pos, size  # lines: [(text, delay_s)]
        self.f = F_BIG(size)
        self.f2 = F_BIG(int(size * 0.72))

    def active(self, t):
        return self.t <= t < self.t + self.dur

    def draw(self, img, t):
        u = t - self.t
        fade = 1 - ease((u - (self.dur - 0.25)) / 0.25)
        # притемнение фона
        dark = Image.new("RGBA", (W, H), (0, 0, 0, int(95 * ease(u / 0.25) * fade)))
        img.alpha_composite(dark)
        n = len(self.lines)
        ys = []
        for i, (txt, dl) in enumerate(self.lines):
            newest = max(j for j, (_, d) in enumerate(self.lines) if u >= d) if any(u >= d for _, d in self.lines) else -1
            if u < dl:
                continue
            # последняя появившаяся строка — крупная сверху, прежние — меньше под ней (как у COIN 22)
            big = (i == newest)
            f = self.f if big else self.f2
            rank = newest - i  # 0 — верхняя
            lu = u - dl
            self._line(img, txt, f, lu, rank, fade, big, newest)

    def _line(self, img, txt, f, lu, rank, fade, big, newest):
        letters = list(txt)
        total_w = f.getlength(txt)
        cx, cy = self.pos[0] * W, self.pos[1] * H
        line_h = self.size * 1.05
        y = cy - line_h * 0.5 + rank * line_h * 0.95 - (newest * line_h * 0.45)
        x = cx - total_w / 2
        per = 0.30 / max(1, len(letters))
        for k, ch in enumerate(letters):
            p = ease_out((lu - k * per) / 0.16)
            if p <= 0:
                x += f.getlength(ch); continue
            lay = text_layer(ch, f, ref=txt) if ch.strip() else None
            if lay is not None:
                blur = (1 - p) * 10
                if blur > 0.5:
                    lay = lay.filter(ImageFilter.GaussianBlur(blur))
                dx = (1 - p) * 60
                paste_rgba(img, lay, x - 40 + dx, y - 40, alpha=p * fade)
            x += f.getlength(ch)


class Chapter:
    """Заставка главы как у «Ленивого инвестора»: тёмный фон, диагонали, шеврон, 2 строки (белая + акцент)."""

    def __init__(self, t, top, bottom, dur=1.8):
        self.t, self.top, self.bottom, self.dur = t, top, bottom, dur
        bg = Image.new("RGB", (W, H), (14, 13, 18))
        d = ImageDraw.Draw(bg)
        for x in range(-H, W, 46):
            d.line((x, H, x + H, 0), fill=(24, 22, 30), width=2)
        g = Image.new("L", (W, H), 0)
        ImageDraw.Draw(g).ellipse((W * 0.15, H * 0.1, W * 0.85, H * 0.9), fill=120)
        g = g.filter(ImageFilter.GaussianBlur(160))
        bg = Image.composite(Image.new("RGB", (W, H), (40, 30, 60)), bg, g)
        d = ImageDraw.Draw(bg)
        d.line((W * 0.12, H * 0.44, W * 0.16, H * 0.5, W * 0.12, H * 0.56), fill=(70, 60, 90), width=6)
        self.bg = bg.convert("RGBA")
        self.l1 = text_layer(top, F_CH(92))
        self.l2 = text_layer(bottom, F_CH(124), fill=ACCENT)

    def active(self, t):
        return self.t <= t < self.t + self.dur

    def draw(self, img, t):
        u = t - self.t
        img.alpha_composite(self.bg)
        for i, lay in enumerate((self.l1, self.l2)):
            p = ease_out((u - 0.06 * i) / 0.42)
            s = 0.35 + 0.65 * p
            l2 = lay.resize((max(1, int(lay.width * s)), max(1, int(lay.height * s))), Image.BILINEAR)
            if p < 1:
                l2 = l2.rotate((1 - p) * -14, resample=Image.BILINEAR, expand=True)
                l2 = l2.filter(ImageFilter.GaussianBlur((1 - p) * 9))
            y = H * 0.5 + (-70 if i == 0 else 62) - l2.height / 2
            paste_rgba(img, l2, W / 2 - l2.width / 2, y, alpha=min(1, p * 1.4))


class Sting:
    """Заставка канала после хука: белая вспышка → логотип «ТРЕЙД ВОРКЕР» → оранжевая засветка → дальше."""

    def __init__(self, t, dur=3.2):
        self.t, self.dur = t, dur
        self.logo1 = text_layer("ТРЕЙД", F_CH(150))
        self.logo2 = text_layer("ВОРКЕР", F_CH(150), fill=ACCENT)

    def active(self, t):
        return self.t <= t < self.t + self.dur

    def draw(self, img, t):
        u = t - self.t
        bg = Image.new("RGBA", (W, H), (12, 11, 16, 255))
        img.alpha_composite(bg)
        p = ease_out((u - 0.15) / 0.5)
        w1, w2, gap = self.logo1.width - 80, self.logo2.width - 80, 44
        x1 = W / 2 - (w1 + w2 + gap) / 2
        paste_rgba(img, self.logo1, x1 - 40 - (1 - p) * 300, H / 2 - self.logo1.height / 2, alpha=p)
        paste_rgba(img, self.logo2, x1 + w1 + gap - 40 + (1 - p) * 300, H / 2 - self.logo2.height / 2, alpha=p)
        # вспышка в начале
        fl = max(0, 1 - u / 0.22)
        if fl > 0:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * fl))))
        # засветка в конце: тёплое пятно проходит слева направо
        q = (u - (self.dur - 0.7)) / 0.7
        if 0 < q < 1:
            leak = Image.new("L", (W, H), 0)
            cx = -W * 0.3 + q * W * 1.6
            ImageDraw.Draw(leak).ellipse((cx - W * 0.45, -H * 0.3, cx + W * 0.45, H * 1.3), fill=int(255 * math.sin(q * math.pi)))
            leak = leak.filter(ImageFilter.GaussianBlur(120))
            col = Image.new("RGBA", (W, H), (255, 120, 40, 255)); col.putalpha(leak)
            img.alpha_composite(col)


class TGPlate:
    def __init__(self, text="ПОДПИСЫВАЙСЯ НА TELEGRAM", nick="ТРЕЙД ВОРКЕР"):
        f1, f2 = F_UI(22), F_UI(22)
        w = int(max(f1.getlength(text), f2.getlength(nick)) + 90)
        im = Image.new("RGBA", (w + 20, 92), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w, 84), 14, fill=(0, 0, 0, 120))
        d.polygon([(18, 44), (56, 26), (48, 62), (40, 50)], fill=(80, 170, 255))  # самолётик
        d.text((70, 14), text, font=f1, fill=WHITE)
        d.text((70, 46), nick, font=f2, fill=ACCENT)
        self.im = im

    def draw(self, img):
        img.alpha_composite(self.im, (36, 32))


# ---------------------------------------------------------------- новости
class News:
    """Статья целиком: page — склеенная длинная картинка страницы (ширина = ширине колонки в px),
    marks — [(x, y, w, h), ...] в px картинки, порядок появления; t0..t1 — выходное время показа."""

    def __init__(self, t0, t1, page, marked, marks, view_h_ratio=0.56):
        self.t0, self.t1 = t0, t1
        self.page = Image.open(page).convert("RGB")
        self.marked = Image.open(marked).convert("RGB")
        self.marks = marks
        self.vw = self.page.width
        self.vh = int(self.vw * H / W)
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        e = np.clip((d - 0.78) / 0.55, 0, 1) ** 1.6
        self.edge = Image.fromarray((e * 255).astype(np.uint8))
        self.dark = Image.fromarray((e * 0.6 * 255).astype(np.uint8))

    def active(self, t):
        return self.t0 <= t < self.t1

    def frame(self, t):
        D = self.t1 - self.t0
        u = (t - self.t0) / D
        maxy = max(0, self.page.height - self.vh)
        # прокрутка: 12% стоим на шапке, дальше плавно до конца, последние 10% — стоим
        sy = maxy * ease((u - 0.12) / 0.78)
        img = self.page.copy()
        # маркер: каждая фраза «прокатывается», когда до неё доходит прокрутка
        for i, (x, y, w, h) in enumerate(self.marks):
            on_screen_t = (y - self.vh * 0.62) / max(1, maxy) if maxy else 0
            start = 0.12 + 0.78 * min(max(on_screen_t, 0), 1) if y > self.vh * 0.62 else 0.06 + 0.05 * i
            p = (u - start) / 0.07
            rev = int(w * min(max(p, 0), 1))
            if rev > 0:
                box = (x, y, x + rev, y + h)
                img.paste(self.marked.crop(box), box)
        z = 1 + 0.06 * ease(u)
        cw, ch = self.vw / z, self.vh / z
        x0 = (self.vw - cw) / 2
        y0 = sy + (self.vh - ch) / 2
        fr = img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
        bl = fr.filter(ImageFilter.GaussianBlur(7))
        fr = Image.composite(bl, fr, self.edge)
        fr = Image.composite(Image.new("RGB", (W, H), (10, 10, 14)), fr, self.dark)
        return fr


# ---------------------------------------------------------------- глитч / провалы
def glitch(img, k, rng):
    """k 0..1 — сила разрыва: полосы сдвигаются, RGB расслаивается, строки «тянутся»."""
    a = np.asarray(img.convert("RGB")).copy()
    if k <= 0:
        return img
    n = int(6 + 18 * k)
    for _ in range(n):
        y = rng.integers(0, H - 8); h = rng.integers(4, int(20 + 80 * k))
        dx = int(rng.normal(0, 90 * k))
        a[y:y + h] = np.roll(a[y:y + h], dx, axis=1)
    s = int(14 * k)
    if s:
        a[..., 0] = np.roll(a[..., 0], s, axis=1); a[..., 2] = np.roll(a[..., 2], -s, axis=1)
    if k > 0.5:  # вертикальное «растяжение» пикселей
        x = rng.integers(0, W - 200); w = rng.integers(60, 300)
        a[:, x:x + w] = a[rng.integers(0, H), x:x + w][None]
    return Image.fromarray(a)


# ---------------------------------------------------------------- рендер
class Edit:
    def __init__(self, screen_cut, host, timemap, crop_label="ГРАФИК: BTC/USD • 1Д"):
        self.screen_cut = screen_cut          # mp4 1920×1080 30 к/с уже в ВЫХОДНОМ времени (паузы вырезаны)
        self.host = host
        self.tm = timemap
        self.segs = []                        # (o0, o1, kind, params) в выходном времени
        self.over = []
        self.glitches, self.dips = [], []
        self.label = crop_label
        self.tg = TGPlate()
        pw = int(W * 0.22); ph = int(pw * 9 / 16)
        self.pip_wh = (pw, ph)
        self.pip_mask = rounded_mask(pw, ph, 22)
        self.pip_glow, self.pip_pad = glow_frame(pw, ph, 22)
        self.lab = None

    # монтажный лист: время — ИСХОДНОЙ записи
    def seg(self, s0, s1, kind, **p):
        self.segs.append((self.tm.o(s0), self.tm.o(s1), kind, p))

    def add(self, ov):
        self.over.append(ov)

    def set_label(self, text):
        self.label = text

    def frame(self, t, screen_frame, rng):
        kind, p, o0, o1 = "chart", {}, 0, 1
        for a, b, k, pp in self.segs:
            if a <= t < b:
                kind, p, o0, o1 = k, pp, a, b
                break
        u = (t - o0) / max(1e-6, o1 - o0)
        if kind == "host":
            img = self.host.frame(p.get("plan", "wide"), u).convert("RGBA")
            self.tg.draw(img)
        elif kind == "news":
            img = p["news"].frame(t).convert("RGBA")
        elif kind == "clip":
            img = p["clip"].frame(t).convert("RGBA")
        else:  # chart
            fr = screen_frame
            z = p.get("zoom")
            if z:  # наезд на зону: (z_end, cx, cy)
                ze, cx, cy = z
                fr = zoom_frame(fr, 1 + (ze - 1) * ease(u / 0.6), cx, cy)
            img = fr.convert("RGBA")
            if p.get("pip", True):
                pw, ph = self.pip_wh
                x, y = 34, H - ph - 34
                img.alpha_composite(self.pip_glow, (x - self.pip_pad, y - self.pip_pad))
                img.paste(self.host.pip(pw, ph, u), (x, y), self.pip_mask)
            lab_txt = p.get("label", self.label)
            if lab_txt:
                if not self.lab or self.lab[0] != lab_txt:
                    self.lab = (lab_txt, text_layer(lab_txt, F_BIG(46), fill=ACCENT))
                L = self.lab[1]
                img.alpha_composite(L, (int(W / 2 - L.width / 2), H - L.height + 6))
        for ov in self.over:
            if ov.active(t):
                ov.draw(img, t)
        out = img.convert("RGB")
        for g0, g1 in self.glitches:
            if g0 <= t < g1:
                k = math.sin(math.pi * (t - g0) / (g1 - g0))
                out = glitch(out, k, rng)
        for d0, d1 in self.dips:
            if d0 <= t < d1:
                out = Image.new("RGB", (W, H), (0, 0, 0))
        return out

    def render(self, out_mp4, audio_wav, t_from=0.0, t_to=None, preview=False):
        t_to = t_to or self.tm.dur
        n0, n1 = int(t_from * FPS), int(t_to * FPS)
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t_from:.3f}", "-i", self.screen_cut, "-f", "rawvideo",
                                "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-"], stdout=subprocess.PIPE)
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-ss", f"{t_from:.3f}", "-t", f"{t_to - t_from:.3f}", "-i", audio_wav,
                                "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
                                "-crf", "26" if preview else "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k",
                                "-shortest", "-movflags", "+faststart", out_mp4], stdin=subprocess.PIPE)
        rng = np.random.default_rng(7)
        last = Image.new("RGB", (W, H))
        for i in range(n0, n1):
            raw = dec.stdout.read(W * H * 3)
            if len(raw) == W * H * 3:
                last = Image.frombuffer("RGB", (W, H), raw)
            fr = self.frame(i / FPS, last, rng)
            enc.stdin.write(fr.tobytes())
        enc.stdin.close(); enc.wait(); dec.kill()

    def still(self, t, path):
        """Отдельный кадр (для проверки)."""
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", self.screen_cut, "-frames:v", "1", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        sf = Image.frombuffer("RGB", (W, H), raw) if len(raw) == W * H * 3 else Image.new("RGB", (W, H))
        self.frame(t, sf, np.random.default_rng(7)).save(path)


# ---------------------------------------------------------------- звук
def read_audio(path, a=None, b=None):
    args = ["ffmpeg", "-v", "error"]
    if a is not None:
        args += ["-ss", str(a)]
    args += ["-i", path]
    if b is not None:
        args += ["-t", str(b - (a or 0))]
    raw = subprocess.run(args + ["-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def cut_audio(x, keep, fade=0.008):
    parts = []
    nf = int(fade * SR)
    for a, b in keep:
        if a == "gap":
            parts.append(np.zeros((int(b * SR), 2), np.float32)); continue
        seg = x[int(a * SR):int(b * SR)].copy()
        if len(seg) > 2 * nf:
            r = np.linspace(0, 1, nf)[:, None]
            seg[:nf] *= r; seg[-nf:] *= r[::-1]
        parts.append(seg)
    return np.concatenate(parts)


def lufs(x):
    p = "/tmp/_tw_lufs.wav"
    write_wav(p, x)
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", p, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    v = [l for l in r.splitlines() if l.strip().startswith("I:")]
    return float(v[-1].split()[1]) if v else -70.0


def write_wav(p, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s16le", p],
                   input=np.asarray(x, np.float32).tobytes(), check=True)


def stutter(v, t0, t1, rng):
    """Голос «заикается» на глитче: куски по 40–70 мс, между ними провалы в тишину, один кусок повторяется."""
    a, b = int(t0 * SR), int(t1 * SR)
    seg = v[a:b].copy()
    out = np.zeros_like(seg)
    pos = 0
    src = 0
    while pos < len(seg):
        L = int(rng.uniform(0.04, 0.07) * SR)
        gap = int(rng.uniform(0.02, 0.05) * SR)
        if rng.random() < 0.35 and src > L:
            src -= L  # повтор куска
        chunk = seg[src:src + L]
        e = min(len(chunk), len(seg) - pos)
        out[pos:pos + e] = chunk[:e]
        pos += e + gap; src += L
    v[a:b] = out
    return v


def mix(voice, music, hook_end, sting=None, dips=(), glitches=(), seed=5):
    rng = np.random.default_rng(seed)
    v = voice.copy()
    for g0, g1 in glitches:
        v = stutter(v, g0, g1, rng)
    lv = lufs(v)
    v *= 10 ** ((-14.5 - lv) / 20)
    n = len(v)
    m = music[:n] if len(music) >= n else np.pad(music, ((0, n - len(music)), (0, 0)))
    lm = lufs(m)
    m = m * 10 ** ((-14.5 - 27 - lm) / 20)
    # громкость подложки во времени: хук тише голоса на 18 LU, заставка — громко, дальше −27 LU
    g = np.ones(n, np.float32)
    he = int(hook_end * SR)
    g[:he] = 10 ** (9 / 20)
    if sting:
        s0, s1 = int(sting[0] * SR), int(sting[1] * SR)
        g[s0:s1] = 10 ** (20 / 20)
    k = int(0.4 * SR)
    g = np.convolve(g, np.ones(k) / k, "same")
    m = m * g[:, None]
    out = v + m
    for d0, d1 in dips:
        out[int(d0 * SR):int(d1 * SR)] = 0
    lo = lufs(out)
    out *= 10 ** ((-14 - lo) / 20)
    pk = np.abs(out).max()
    if pk > 0.89:
        out = np.tanh(out / 0.89 * 0.9) * 0.89
    return out.astype(np.float32)


def cut_screen(src, keep, out, fps=FPS):
    """Нарезка записи экрана по интервалам (вставки — чёрный кадр) → mp4 в выходном времени."""
    import tempfile
    parts, tmp = [], tempfile.mkdtemp()
    for i, k in enumerate(keep):
        p = os.path.join(tmp, f"p{i:03d}.mp4")
        if k[0] == "gap":
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s={W}x{H}:r={fps}", "-frames:v", str(round(k[1] * fps)),
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", p], check=True)
        else:
            a, b = k
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", src, "-frames:v", str(round((b - a) * fps)), "-an",
                            "-vf", f"fps={fps}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", p], check=True)
        parts.append(p)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)


def news_column(page_png, meta, out_prefix, margin=70, max_h=9000):
    """Из снимка статьи (news_shot.py, масштаб 2×) — колонка статьи от шапки до конца текста
    + вариант с маркером (жёлто-оранжевый, режим «умножение» — текст остаётся тёмным) + прямоугольники маркера."""
    im = Image.open(page_png).convert("RGB")
    boxes = [b for b in [meta.get("h1"), meta.get("lede"), meta.get("date")] + (meta.get("paras") or []) if b]
    x0 = max(0, int(min(b["x"] for b in boxes)) - margin)
    x1 = min(im.width, int(max(b["x"] + b["w"] for b in boxes)) + margin)
    tops = [b["y"] for b in [meta.get("h1"), meta.get("date")] if b]
    lg = meta.get("logo")
    if lg and lg["x"] >= x0 - 150 and lg["y"] < min(tops):          # шапка сайта с логотипом — тоже в кадр
        tops.append(lg["y"])
    y0 = max(0, int(min(tops)) - 3 * margin)
    y1 = min(im.height, int(max(b["y"] + b["h"] for b in boxes)) + margin)
    mk = meta.get("marks") or []
    if y1 - y0 > max_h and mk:      # очень длинная статья: листаем до последней фразы под маркером и ещё пару абзацев
        y1 = min(y1, int(max(m["y"] + m["h"] for m in mk)) + 900)
    # ширина кадра не уже 16:9 от высоты окна — иначе слишком крупно
    plain = im.crop((x0, y0, x1, y1))
    a = np.asarray(plain).astype(np.float32)
    marks = []
    tint = np.array([255, 196, 92], np.float32) / 255
    b = a.copy()
    for m in sorted(meta.get("marks") or [], key=lambda r: (r["y"], r["x"])):
        rx, ry, rw, rh = int(m["x"] - x0) - 6, int(m["y"] - y0) - 3, int(m["w"]) + 12, int(m["h"]) + 6
        if rw <= 0 or ry < 0 or ry + rh > a.shape[0]:
            continue
        b[ry:ry + rh, max(0, rx):rx + rw] *= tint
        marks.append((max(0, rx), ry, rw, rh))
    marked = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8))
    p1, p2 = out_prefix + "_plain.png", out_prefix + "_marked.png"
    plain.save(p1); marked.save(p2)
    return {"plain": p1, "marked": p2, "marks": marks}
