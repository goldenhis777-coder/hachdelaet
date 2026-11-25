"""Вставки «новость с сайта»: настоящий скриншот статьи (pipeline/news_shot.py) в окне браузера с адресом сайта,
жёлтый маркер проводится по ключевой фразе, карточка красиво выезжает. Без служебных подписей.
    python3 pipeline/mk/news_card.py <out.mp4> <папка со скриншотами> [название_канала]"""
import os, sys, math, json, glob, subprocess
from urllib.parse import urlparse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
import brand_mock as B, brand_anim as A
from brand_mock import W, H, F, INK, YEL, GREY, ease_back, ease_out
from brand_anim import ease_in, over, FPS

MARK = np.array([255, 221, 0], np.float32) / 255           # цвет маркера (умножение — текст под ним остаётся чёрным)


class News:
    def __init__(self, folder, nid, logo=True, top=50, side=50):
        self.img = Image.open(os.path.join(folder, nid + ".png")).convert("RGB")
        self.m = json.load(open(os.path.join(folder, nid + ".json"), encoding="utf-8"))
        self.domain = urlparse(self.m["url"]).netloc.replace("www.", "")
        S = self.m["scale"]; h1, ld, lg, dt = self.m["h1"], self.m["lede"], self.m["logo"], self.m.get("date")
        paras = self.m.get("paras") or ([ld] if ld else [])
        col = [h1] + paras
        x0 = min(b["x"] for b in col) - side * S; x1 = max(b["x"] + b["w"] for b in col) + side * S
        y0 = h1["y"] - top * S; y1 = max(b["y"] + b["h"] for b in col) + 30 * S          # top — запас над заголовком (меньше — не цеплять рекламу)
        if dt and abs(dt["y"] - h1["y"]) < 700 * S:                         # дата/время публикации — обязательно в кадре
            y0 = min(y0, dt["y"] - 24 * S); y1 = max(y1, dt["y"] + dt["h"] + 24 * S); x0 = min(x0, dt["x"] - 30 * S)
        if logo and lg and lg["y"] < h1["y"] and h1["y"] - lg["y"] < 420 * S and lg["x"] > x0 - 500 * S:   # логотип сайта близко — берём в кадр
            y0 = min(y0, lg["y"] - 24 * S); x0 = min(x0, lg["x"] - 30 * S)
        w = self.img.width; x0, x1 = max(0, int(x0)), min(w, int(x1)); y0, y1 = max(0, int(y0)), min(self.img.height, int(y1))
        mb = [r["y"] + r["h"] for r in self.m["marks"] if r["y"] > h1["y"] + h1["h"]]
        if mb: y1 = max(y1, int(max(mb) + 90 * S))                           # фраза из текста статьи должна попасть в кадр
        elif not paras: y1 = min(y1, int(h1["y"] + h1["h"] + 16 * S))      # без текста — не цеплять обрезанную строку ниже
        y1 = min(self.img.height, y1)
        g = np.asarray(self.img.convert("L").crop((x0, y0, x1, min(y1, y0 + 90 * S)))).mean(1)
        if len(g) and g[:6].mean() < 110:                                  # сверху тёмная полоса (тикер/меню) — отрезать
            light = np.where(g > 200)[0]; y0 += int(light[0]) + 6 if len(light) else 0
        self.box = (x0, y0, x1, y1)
        self.crop = np.asarray(self.img.crop(self.box)).astype(np.float32) / 255
        order = []
        for r in self.m["marks"]:
            if r["phrase"] not in order: order.append(r["phrase"])
        self.marks = sorted([(r["y"] - y0, r["x"] - x0, r["w"], r["h"], order.index(r["phrase"])) for r in self.m["marks"]], key=lambda r: (r[4], round(r[0] / 20), r[1]))
        self.groups = len(order)

    def page(self, p):
        """Скриншот с маркером. p — доля (0..1) для каждой фразы по порядку: [заголовок, текст, ...]; число — для всех сразу."""
        a = self.crop.copy(); ps = p if isinstance(p, (list, tuple)) else [p] * max(1, self.groups)
        for g in range(self.groups):
            mk = [r for r in self.marks if r[4] == g]; tot = sum(r[2] for r in mk) or 1
            left = (ps[g] if g < len(ps) else 0) * tot
            for y, x, w, h, _ in mk:
                if left <= 0: break
                ww = min(w, left); left -= w
                ya, yb = int(y + h * 0.10), int(y + h * 0.98); xa, xb = int(x - 6), int(x + ww + 6)
                ya, xa = max(0, ya), max(0, xa); seg = a[ya:yb, xa:xb]
                seg[:] = seg * (1 - 0.92 * (1 - MARK))
        return Image.fromarray((a * 255).clip(0, 255).astype(np.uint8))

    def group_y(self, g):
        mk = [r for r in self.marks if r[4] == g]
        return float(np.mean([r[0] + r[3] / 2 for r in mk])) if mk else 0.0

    def mark_center(self):
        if not self.marks: return (self.crop.shape[1] / 2, self.crop.shape[0] / 2)
        xs = [r[1] + r[2] / 2 for r in self.marks]; ys = [r[0] + r[3] / 2 for r in self.marks]
        return (float(np.mean(xs)), float(np.mean(ys)))


def window(news, p, width, view_h=780, scroll=0.0):
    """Окно браузера: полоска с адресом сайта + страница по ширине окна; если страница выше окна — видна часть,
    scroll (0..1) прокручивает вниз. Возвращает (RGBA, масштаб, отступ страницы, макс. прокрутка в px)."""
    pg = news.page(p); k = width / pg.width
    pg = pg.resize((int(pg.width * k), int(pg.height * k)), Image.LANCZOS)
    mx = max(0, pg.height - view_h)
    if mx: oy = int(scroll * mx); pg = pg.crop((0, oy, pg.width, oy + view_h))
    bar = 58; pad = 40; ww, hh = pg.width, pg.height + bar
    win = Image.new("RGBA", (ww + 2 * pad, hh + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", win.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 12, pad + ww, pad + hh + 12), 22, fill=(0, 0, 0, 70))
    win.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    body = Image.new("RGBA", (ww, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(body)
    d.rounded_rectangle((0, 0, ww - 1, hh - 1), 22, fill=(255, 255, 255, 255)); d.rectangle((0, 40, ww, bar), fill=(244, 244, 246, 255))
    d.rounded_rectangle((0, 0, ww - 1, bar), 22, fill=(244, 244, 246, 255))
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))): d.ellipse((24 + i * 30, 21, 40 + i * 30, 37), fill=c)
    ub = (130, 12, min(ww - 24, 130 + 520), bar - 12); d.rounded_rectangle(ub, 16, fill=(255, 255, 255, 255))
    d.text((ub[0] + 22, (ub[1] + ub[3]) / 2), "🔒  " if False else news.domain, font=F(26, 700), fill=(70, 70, 78), anchor="lm")
    m = Image.new("L", (ww, hh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, ww - 1, hh - 1), 22, fill=255)
    body.paste(pg, (0, bar)); body.putalpha(m)
    win.alpha_composite(body, (pad, pad))
    return win, k, (pad, pad + bar), mx


def put_win(im, win, cx, cy, rot=0.0, scale=1.0, alpha=1.0):
    w = win
    if scale != 1.0: w = w.resize((max(1, int(w.width * scale)), max(1, int(w.height * scale))), Image.LANCZOS)
    if abs(rot) > 0.05: w = w.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1: w.putalpha(w.split()[3].point(lambda v: int(v * alpha)))
    over(im, w, cx - w.width / 2, cy - w.height / 2)


def scroll_to(news, g, width, view_h):
    """Доля прокрутки, при которой фраза g оказывается чуть выше середины окна."""
    k = width / news.crop.shape[1]; full = news.crop.shape[0] * k; mx = max(1, full - view_h)
    return float(np.clip((news.group_y(g) * k - view_h * 0.45) / mx, 0, 1)) if full > view_h else 0.0


# ---------- сцены ----------
def s_single(name, news, T=7.0, width=1400, view_h=800):
    """Новость крупно: выезжает (видны сайт, дата, заголовок) → маркер по заголовку → плавная прокрутка к тексту →
    маркер по главной фразе события → лёгкий наезд."""
    bg = B.background(name); sc_to = scroll_to(news, 1, width, view_h) if news.groups > 1 else 0.0
    for k in range(int(T * FPS)):
        t = k / FPS; im = bg.copy()
        p = [ease_out((t - 0.75) / 0.8), ease_out((t - 3.7) / 0.9)]
        sc = sc_to * (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (t - 1.9) / 1.6)))
        win, _, _, _ = window(news, p, width, view_h, sc)
        u = t / 0.55; dy = 700 * (1 - ease_back(u)); rot = -4 * (1 - ease_out(u)) + 0.6
        put_win(im, win, W / 2, H / 2 + 10 + dy, rot=rot, scale=1 + 0.04 * ease_out(max(0, t - 0.6) / (T - 0.6)))
        yield im


def s_stack(name, items, T=6.0):
    """«Об этом пишут все»: 2–3 статьи с разных сайтов прилетают стопкой, по заголовку каждой проходит маркер."""
    bg = B.background(name)
    dirs = [(-1400, 200), (1400, -100), (0, 900)]
    for k in range(int(T * FPS)):
        t = k / FPS; im = bg.copy()
        for i, news in enumerate(items):
            t0 = 0.15 + i * 1.3; u = (t - t0) / 0.55
            if u <= 0: continue
            win, _, _, _ = window(news, [ease_out((t - t0 - 0.6) / 0.7), 0], 1180, 640, 0)
            fx, fy = dirs[i]; e = ease_back(u)
            cx = W / 2 + [-260, 230, 0][i] + fx * (1 - e); cy = H / 2 + [-150, -20, 140][i] + fy * (1 - e)
            rot = [-5, 4, -1.5][i] + 10 * (1 - ease_out(u)) * (1 if i % 2 else -1)
            put_win(im, win, cx, cy, rot=rot, scale=0.74)
        yield im


def s_host(clip, news, seg, T=6.5, width=700, view_h=520):
    """Новость у плеча ведущего: карточка выпрыгивает слева (чуть за плечом), маркер по заголовку, прокрутка к тексту."""
    frs = A.clip_frames(clip, 0.3, T + 0.2); sc_to = scroll_to(news, 1, width, view_h) if news.groups > 1 else 0.0
    for k in range(int(T * FPS)):
        t = k / FPS; host = A.host_frame(frs[min(len(frs) - 1, int(t * 24))], push=0.03 * t / T); m = seg(host)
        im = Image.fromarray(host).convert("RGBA"); u = (t - 0.3) / 0.5
        if u > 0:
            p = [ease_out((t - 1.0) / 0.8), ease_out((t - 3.9) / 0.9)]
            sc = sc_to * (lambda v: v * v * (3 - 2 * v))(min(1, max(0, (t - 2.1) / 1.5)))
            win, _, _, _ = window(news, p, width, view_h, sc)
            put_win(im, win, 410, 500 + 6 * math.sin(2 * math.pi * 0.35 * t), rot=-3 + 6 * (1 - ease_out(u)), scale=0.25 + 0.75 * ease_back(u))
        A.with_fg(im, host, m); B.tg(im); yield im


def main(out, folder, name="РЫНКИ"):
    have = {os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(folder, "*.png"))}
    get = lambda *ids: [News(folder, i) for i in ids if i in have]
    parts = []; seg = A.Seg()
    if "bfm_btc_low" in have: parts.append(s_single(name, News(folder, "bfm_btc_low")))                       # крах — крупно
    if "rbc_trump" in have: parts.append(s_host("samples/royal/markets_01_host/h04.mp4", News(folder, "rbc_trump"), seg))  # у плеча
    if "kommersant_cbr" in have: parts.append(s_single(name, News(folder, "kommersant_cbr")))          # ЦБ — крупно
    st = get("bfm_btc_low", "ppt_cbr", "kommersant_cbr")
    if len(st) >= 2: parts.append(s_stack(name, st[:3]))                                                     # «пишут все»
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = 0
    for gen in parts:
        seg.prev = None; s0 = n
        for im in gen: enc.stdin.write(im.convert("RGB").tobytes()); n += 1
        print(f"{s0 / FPS:5.1f}s ok", flush=True)
    seg.close(); enc.stdin.close(); enc.wait()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *(sys.argv[3:4]))
