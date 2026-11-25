"""Сцена с НАСТОЯЩИМ графиком TradingView (снимок pipeline/tv_shot.py) и нашей анимацией поверх:
свечи «дорисовываются» слева направо → линия уровня → отметки максимума и текущей цены → стрелка с % падения → наезд.
Подпись/логотип TradingView остаётся в кадре (требование их правил).
    python3 pipeline/mk/tv_chart.py <out.mp4> <папка> <id>[,<id2>] [уровень=55000] [название_канала]"""
import os, sys, math, json, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
import brand_mock as B, brand_anim as A
from brand_mock import W, H, F, INK, YEL, RED, GRN, ease_back, ease_out
from brand_anim import ease_in, over, FPS

WHITE = (255, 255, 255)


class TV:
    def __init__(self, folder, cid):
        self.img = np.asarray(Image.open(os.path.join(folder, cid + ".png")).convert("RGB"))
        self.m = json.load(open(os.path.join(folder, cid + ".json"), encoding="utf-8"))
        self.dark = self.m.get("theme") == "dark"; S = self.m["scale"]
        x0, y0, x1, y1 = self.m["plot"]; y0 = max(y0, 76 * S)            # ниже строки легенды (там значок монеты и цифры)
        a = self.img.astype(int)[y0:y1, x0:x1]; r, g, b = a[..., 0], a[..., 1], a[..., 2]
        col = ((g > r + 40) & (g > 100) & (b > 60) & (b < g)) | ((r > g + 120) & (r > 150) & (b < 140) & (b > g - 40))   # без оранжевого
        cnt = col.sum(0); ok = cnt >= 5                                   # свеча — вертикальная; пунктир цены — нет
        xs = np.where(ok)[0]; self.mask = np.zeros(self.img.shape[:2], bool)
        cm = col & ok[None, :]; self.mask[y0:y1, x0:x1] = cv2.dilate(cm.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        ys_top = [np.where(col[:, x])[0].min() for x in xs]; ys_bot = [np.where(col[:, x])[0].max() for x in xs]
        i = int(np.argmin(ys_top)); self.high = (x0 + xs[i], y0 + ys_top[i])
        lx = xs.max(); lc = np.where(col[:, lx])[0]; self.last = (x0 + lx, y0 + int(np.median(lc)))
        self.x_first, self.x_last = x0 + xs.min(), x0 + lx
        pa = self.img[y0:y1, x0:x1].reshape(-1, 3); self.bg = np.median(pa, 0).astype(np.uint8)   # цвет фона графика (тема)
        mp = self.m["price_map"]; self.price = lambda y: mp["a"] * y + mp["b"]; self.y_of = lambda p: (p - mp["b"]) / mp["a"]

    def frame(self, reveal):
        """Снимок, где свечи правее доли reveal (0..1 от первой до последней свечи) ещё не нарисованы."""
        if reveal >= 1: return self.img
        xr = self.x_first + reveal * (self.x_last - self.x_first + 8)
        a = self.img.copy(); m = self.mask.copy(); m[:, :int(xr)] = False; a[m] = self.bg; return a


def pill(text, fill, fg=WHITE, size=34):
    f = F(size, 900); d = ImageDraw.Draw(Image.new("RGBA", (10, 10))); tw = d.textlength(text, font=f)
    p = Image.new("RGBA", (int(tw) + 36, size + 26), (0, 0, 0, 0)); ImageDraw.Draw(p).rounded_rectangle((0, 0, p.width - 1, p.height - 1), 12, fill=fill)
    ImageDraw.Draw(p).text((p.width / 2, p.height / 2 + 1), text, font=f, fill=fg, anchor="mm"); return p


def fmt(v): return "$" + f"{v:,.0f}".replace(",", " ")


def scene(name, tv, level=55000, T=9.0, width=1500):
    bg = B.background(name); S = tv.img.shape[1] / width                 # пикселей снимка на пиксель экрана
    hy, ly = tv.high[1], tv.last[1]; p_hi, p_last = tv.price(hy), tv.price(ly)
    p_hi_r = round(p_hi, -2); p_last_r = round(p_last, -2); drop = (p_last / p_hi - 1) * 100
    lvl_y = tv.y_of(level) if level else None
    for k in range(int(T * FPS)):
        t = k / FPS; im = bg.copy()
        rev = ease_out((t - 0.5) / 1.8) if t > 0.5 else 0.0
        shot = Image.fromarray(tv.frame(rev)).convert("RGBA")
        d = ImageDraw.Draw(shot); s = S                                  # рисуем в координатах снимка (2×), потом уменьшаем
        if lvl_y and t > 2.4:                                            # линия уровня рисуется слева направо
            u = ease_out((t - 2.4) / 0.8); x0, x1 = tv.m["plot"][0] + 10, tv.m["plot"][2] - 10; xe = x0 + (x1 - x0) * u; x = x0
            while x < xe: d.line((x, lvl_y, min(x + 34, xe), lvl_y), fill=RED + (255,), width=int(5 * s)); x += 58
            if u > 0.3:
                pl = pill(fmt(level), RED, size=int(34 * s)); shot.alpha_composite(pl, (int(x0 + 20), int(lvl_y - pl.height - 8)))
        hi_fill, hi_fg = ((255, 255, 255), INK) if tv.dark else (INK, WHITE)
        for (px, py), t0, txt, colr, fg in ((tv.high, 3.4, "МАКС " + fmt(p_hi_r), hi_fill, hi_fg), (tv.last, 4.2, "СЕЙЧАС " + fmt(p_last_r), RED, WHITE)):
            u = (t - t0) / 0.45
            if u <= 0: continue
            r = int(26 * s * (0.3 + 0.7 * ease_back(u)))
            d.ellipse((px - r, py - r, px + r, py + r), outline=YEL + (255,), width=int(7 * s))
            pl = pill(txt, colr, fg=fg, size=int(34 * s)); a = min(1, u * 3)
            if a < 1: pl.putalpha(pl.split()[3].point(lambda v: int(v * a)))
            dx = -pl.width - 40 if px > shot.width * 0.6 else 40
            shot.alpha_composite(pl, (int(px + dx), int(py - pl.height / 2 + (60 * s if px == tv.last[0] else -10 * s))))
        if t > 5.0:                                                      # стрелка от максимума к текущей цене + % падения
            u = ease_out((t - 5.0) / 0.9); (ax, ay), (bx, by) = tv.high, tv.last
            ex, ey = ax + (bx - ax) * u, ay + (by - ay) * u
            d.line((ax + 30 * s, ay + 30 * s, ex - 20 * s * u, ey - 30 * s * u), fill=RED + (255,), width=int(8 * s))
            if u > 0.95:
                ang = math.atan2(by - ay, bx - ax); hx, hy2 = ex - 20 * s, ey - 30 * s; L = 34 * s
                d.polygon([(hx, hy2), (hx - L * math.cos(ang - 0.45), hy2 - L * math.sin(ang - 0.45)), (hx - L * math.cos(ang + 0.45), hy2 - L * math.sin(ang + 0.45))], fill=RED + (255,))
            if u > 0.4:
                pl = pill(f"−{abs(drop):.0f}%", RED, size=int(46 * s)); mx, my = (ax + ex) / 2, (ay + ey) / 2
                sc = 0.5 + 0.5 * ease_back((t - 5.35) / 0.4); pl = pl.resize((max(1, int(pl.width * sc)), max(1, int(pl.height * sc))), Image.LANCZOS)
                shot.alpha_composite(pl, (int(mx + 30 * s), int(my - pl.height)))
        # окно целиком (логотип TradingView всегда в кадре — их правило); в конце окно чуть приближается
        z = 1 + 0.07 * (lambda v: v * v * (3 - 2 * v))(min(1, max(0, (t - 6.3) / 2.2)))
        vw = width; vh = int(shot.height * width / shot.width)
        u = t / 0.5; dy = 500 * (1 - ease_back(u))
        frame_paste(im, shot.resize((vw, vh), Image.LANCZOS), H / 2 + 8 + dy, z)
        yield im


def frame_paste(im, view, cy, z=1.0):
    """Окно браузера с адресом tradingview.com, внутри — снимок графика."""
    vw, vh = view.size; bar = 54; pad = 36
    win = Image.new("RGBA", (vw + 2 * pad, vh + bar + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", win.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 12, pad + vw, pad + vh + bar + 12), 20, fill=(0, 0, 0, 70))
    win.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    body = Image.new("RGBA", (vw, vh + bar), (0, 0, 0, 0)); d = ImageDraw.Draw(body)
    d.rounded_rectangle((0, 0, vw - 1, vh + bar - 1), 20, fill=(244, 244, 246, 255))
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))): d.ellipse((22 + i * 28, 19, 37 + i * 28, 34), fill=c)
    ub = (120, 11, 120 + 480, bar - 11); d.rounded_rectangle(ub, 15, fill=(255, 255, 255, 255))
    d.text((ub[0] + 20, (ub[1] + ub[3]) / 2), "tradingview.com", font=F(24, 700), fill=(70, 70, 78), anchor="lm")
    body.paste(view, (0, bar)); m = Image.new("L", body.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, vw - 1, vh + bar - 1), 20, fill=255); body.putalpha(m)
    win.alpha_composite(body, (pad, pad))
    sc = z * min(1.0, (H - 70) / win.height)
    if sc != 1: win = win.resize((int(win.width * sc), int(win.height * sc)), Image.LANCZOS)
    over(im, win, W / 2 - win.width / 2, cy - win.height / 2)


def main(out, folder, ids, level=55000, name="РЫНКИ"):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for cid in ids.split(","):
        for im in scene(name, TV(folder, cid), level=level): enc.stdin.write(im.convert("RGB").tobytes())
        print(cid, "ok", flush=True)
    enc.stdin.close(); enc.wait()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], *( [int(sys.argv[4])] if len(sys.argv) > 4 else []), *(sys.argv[5:6]))
