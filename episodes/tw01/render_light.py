"""Трейд Воркер №1 — ЛЁГКИЙ формат (решение владельца 09.12.2026, docs/channels/tradeworker.md «ФОРМАТ КАНАЛА — ЛЁГКИЙ»).
Запись владельца идёт как есть (без вырезов, звук — оригинальная дорожка копией, без обработки).
Ведущий на весь экран на входе в ролик → дальше всё время в квадрате слева снизу.
Поверх — только: 2 приближения в нужных местах и 3 вставки (2 важные новости + индекс страха и жадности).
    python3 episodes/tw01/render_light.py <рабочая папка> <запись.mp4> <out.mp4> [--to 238.3] [--still t out.jpg]
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import tw_edit as E

W, H = 1920, 1080
FPS = 60                       # как в записи владельца
WD, SRC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
END = float(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else 238.30

INTRO_END, MORPH = 10.0, 0.7   # ВО ВСЕХ РОЛИКАХ: ведущий на весь экран ~10 с (до «…к ней вернёмся чуть позже.» 9.88 с), дальше квадрат
# окно ведущего после 10 с — кроп как показал владелец 11.12.2026: голова и верх худи, по бокам кусок стеллажей.
# Доли исходного кадра ведущего 16:9 (x0, y0, x1, y1); окно 1.4:1
CROP = (0.212, 0.0, 0.806, 0.753)
PIP_W, PIP_H = 448, 320
PX, PY = W - PIP_W - 36, H - PIP_H - 36   # окно СПРАВА снизу (владелец 11.12.2026)
host = E.Host(os.path.join(WD, "host.jpg"), face=(0.50, 0.27))


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


# ---------------- окно ведущего (фото до HeyGen): кроп CROP, скругление, чёрная обводка (владелец 11.12.2026)
def host_full():
    return host.src   # позже — кадр видео HeyGen в момент t


def crop_rect(img, fr):
    return tuple(round(v) for v in (fr[0] * img.width, fr[1] * img.height, fr[2] * img.width, fr[3] * img.height))


PIP_FACE = host_full().crop(crop_rect(host_full(), CROP)).resize((PIP_W, PIP_H), Image.LANCZOS)
PIP_MASK = E.rounded_mask(PIP_W, PIP_H, 26)
BORDER = 6


def border_layer(w, h, r, a=255):
    b = Image.new("RGBA", (w + 2 * BORDER, h + 2 * BORDER), (0, 0, 0, 0))
    ImageDraw.Draw(b).rounded_rectangle((0, 0, w + 2 * BORDER - 1, h + 2 * BORDER - 1), r + BORDER, fill=(0, 0, 0, a))
    return b


PIP_BORDER = border_layer(PIP_W, PIP_H, 26)


def draw_pip(img):
    img.alpha_composite(PIP_BORDER, (PX - BORDER, PY - BORDER))
    img.paste(PIP_FACE, (PX, PY), PIP_MASK)


# ---------------- вставки
def news(id_, t0, t1):
    d = os.path.join(ROOT, "samples", "news", "tw01")
    m = json.load(open(os.path.join(d, id_ + ".json")))
    col = E.news_column(os.path.join(d, id_ + ".png"), m, os.path.join(WD, f"news_{id_}"))
    # статью сдвигаем влево (поле справа цветом страницы), чтобы квадрат ведущего слева снизу не закрывал текст
    out = []
    for k in ("plain", "marked"):
        im = Image.open(col[k]).convert("RGB")
        P = round(im.width * 0.36)
        pad = Image.new("RGB", (im.width + P, im.height), im.getpixel((im.width - 3, im.height // 2)))
        pad.paste(im, (0, 0))   # поле справа: окно ведущего справа снизу
        fn = col[k].replace(".png", "_pad.png"); pad.save(fn); out.append(fn)
    marks = col["marks"]
    return E.News(t0, t1, out[0], out[1], marks)


class FearGreed:
    """Реальная карточка CoinMarketCap «Максимум и минимум года»: минимум 2 (04.12.2026) — по центру на тёмном фоне,
    лёгкий наезд, оранжевая обводка вокруг «Сильный страх — 2»."""
    def __init__(self, t0, t1, card):
        self.t0, self.t1 = t0, t1
        c = Image.open(card).convert("RGB")
        s = 1180 / c.width
        self.card = c.resize((1180, round(c.height * s)), Image.LANCZOS)
        self.badge = [round(v * s) for v in (396, 260, 694, 312)]
        bg = Image.new("RGB", (W, H), (11, 14, 22))
        g = Image.new("L", (W, H), 0)
        ImageDraw.Draw(g).ellipse((W * 0.2, H * 0.05, W * 0.8, H * 0.95), fill=110)
        g = g.filter(ImageFilter.GaussianBlur(220))
        self.bg = Image.composite(Image.new("RGB", (W, H), (38, 28, 70)), bg, g)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cx, cy = (W - self.card.width) // 2, (H - self.card.height) // 2 - 30
        ImageDraw.Draw(sh).rounded_rectangle((cx + 10, cy + 24, cx + self.card.width + 10, cy + self.card.height + 34), 30, fill=(0, 0, 0, 180))
        self.sh = sh.filter(ImageFilter.GaussianBlur(30))
        self.pos = (cx, cy)
        self.cap = E.text_layer("coinmarketcap.com  •  Индекс страха и жадности", E.F_UI(28), fill=(150, 156, 175), shadow=False)

    def frame(self, t):
        u = (t - self.t0) / (self.t1 - self.t0)
        img = self.bg.convert("RGBA")
        img.alpha_composite(self.sh)
        img.paste(self.card, self.pos)
        img.alpha_composite(self.cap, (int(W / 2 - self.cap.width / 2), self.pos[1] + self.card.height + 28))
        p = ease((t - self.t0 - 0.9) / 0.5)
        if p > 0:   # обводка вокруг «Сильный страх — 2»
            x0, y0, x1, y1 = self.badge
            x0 += self.pos[0] - 14; x1 += self.pos[0] + 14; y0 += self.pos[1] - 12; y1 += self.pos[1] + 12
            ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ring)
            d.rounded_rectangle((x0, y0, x1, y1), 40, outline=(255, 176, 46, int(255 * p)), width=7)
            gl = ring.filter(ImageFilter.GaussianBlur(10))
            img.alpha_composite(gl); img.alpha_composite(ring)
        rgb = img.convert("RGB")
        bx = (self.pos[0] + (self.badge[0] + self.badge[2]) / 2) / W
        by = (self.pos[1] + (self.badge[1] + self.badge[3]) / 2) / H
        z = 1 + 0.10 * ease(u)
        return E.zoom_frame(rgb, z, 0.5 + (bx - 0.5) * ease(u), 0.5 + (by - 0.5) * ease(u))


INSERTS = [
    (107.90, 118.11, "ai"),            # «нейронки нашли огромные дыры … связано со всем интернетом»
    (123.75, 129.30, "fg"),            # «индекс страха и жадности был два»
]
OBJ = {"ai": news("ai_crash", 107.90, 118.11),
       "fg": FearGreed(123.75, 129.30, os.path.join(ROOT, "samples", "news", "tw01", "fear_greed_cmc_card.png"))}
# приближения — только в самых нужных местах (доли кадра записи 2560×1440)
ZOOMS = [
    (168.40, 182.30, 1.55, 0.44, 0.52),   # «огромный кластер поддержки» — зона у текущей цены
    (197.40, 205.40, 1.40, 0.36, 0.80),   # «…и вот текущая позиция» — блок позиции на Bybit (вход, цена, P&L)
]
FADE = 0.22


def base_zoom(fr, t):
    for t0, t1, z, cx, cy in ZOOMS:
        if t0 <= t < t1:
            k = ease((t - t0) / 0.7) * (1 - ease((t - (t1 - 0.7)) / 0.7))
            return E.zoom_frame(fr, 1 + (z - 1) * k, 0.5 + (cx - 0.5) * k, 0.5 + (cy - 0.5) * k)
    return fr


def frame(t, fr):
    fr = base_zoom(fr, t)
    for t0, t1, k in INSERTS:
        if t0 - FADE <= t < t1 + FADE:
            ins = OBJ[k].frame(min(max(t, t0), t1 - 1e-3))
            a = ease((t - (t0 - FADE)) / FADE) * (1 - ease((t - t1) / FADE))
            fr = Image.blend(fr, ins, a) if a < 1 else ins
            break
    img = fr.convert("RGBA")
    if t < INTRO_END:
        return host.frame("wide", t / INTRO_END).convert("RGB")
    if t < INTRO_END + MORPH:   # ведущий «уезжает» с полного экрана в окно: кадр и кроп плавно сходятся к CROP
        p = ease((t - INTRO_END) / MORPH)
        z = 1.035                                      # где закончился наезд вступления
        f0 = (0.5 - 0.5 / z, 0.5 - 0.5 / z, 0.5 + 0.5 / z, 0.5 + 0.5 / z)
        fr_ = [f0[i] + (CROP[i] - f0[i]) * p for i in range(4)]
        x0, y0 = PX * p, PY * p
        w = W + (PIP_W - W) * p; h = H + (PIP_H - H) * p
        src = host_full()
        crop = src.crop(crop_rect(src, fr_)).resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)
        m = E.rounded_mask(crop.width, crop.height, int(26 * p))
        img.alpha_composite(border_layer(crop.width, crop.height, int(26 * p), int(255 * p)), (int(x0) - BORDER, int(y0) - BORDER))
        img.paste(crop, (int(x0), int(y0)), m)
        return img.convert("RGB")
    draw_pip(img)
    return img.convert("RGB")


def main():
    if "--still" in sys.argv:
        t = float(sys.argv[sys.argv.index("--still") + 1]); outp = sys.argv[sys.argv.index("--still") + 2]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", SRC, "-frames:v", "1", "-vf", f"scale={W}:{H}:flags=lanczos",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        frame(t, Image.frombuffer("RGB", (W, H), raw)).save(outp); return
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-t", f"{END:.3f}", "-an", "-vf", f"scale={W}:{H}:flags=lanczos",
                            "-r", str(FPS), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    vtmp = OUT + ".video.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", vtmp], stdin=subprocess.PIPE)
    n = int(round(END * FPS))
    for i in range(n):
        raw = dec.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        enc.stdin.write(frame(i / FPS, Image.frombuffer("RGB", (W, H), raw)).tobytes())
    enc.stdin.close(); enc.wait(); dec.kill()
    # звук — оригинальная дорожка записи как есть (копией, без перекодирования и обработки)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vtmp, "-t", f"{END:.3f}", "-i", SRC, "-map", "0:v", "-map", "1:a",
                    "-c", "copy", "-shortest", "-movflags", "+faststart", OUT], check=True)
    os.remove(vtmp)


if __name__ == "__main__":
    main()
