"""Видео-фрагменты новых приёмов монтажа (по мотивам КриптоБоша), на живом ведущем:
  1) текст за ведущим — слова выезжают из-за головы;  2) знак выпрыгивает из-за плеча;
  3) печатная машинка (план выпуска);  4) заставка главы;  5) счётчики и полоса прогресса.
    python3 pipeline/mk/brand_anim.py <out.mp4> [название_канала]
Ведущий для демо — клип Veo (samples/royal/markets_01_host/*.mp4); в выпуске будет HeyGen. Маска человека — MediaPipe."""
import os, sys, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import brand_mock as B
from brand_mock import W, H, F, INK, YEL, RED, GREY, ease_back, ease_out

FPS = 30
WHITE = (255, 255, 255)
_tl = {}


def tl(text, size, color):
    k = (text, size, color)
    if k not in _tl: _tl[k] = B.text_layer(text, size, color)
    return _tl[k]


def ease_in(u):
    u = min(max(u, 0), 1); return u ** 3


# ---------- ведущий ----------
_grad = (np.clip((np.arange(H) - H * 0.72) / (H * 0.28), 0, 1) * 140 / 255).astype(np.float32)[:, None, None]


def clip_frames(path, start=0.0, dur=6.0):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", path, "-an", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    w, h = 1920, 1080
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def host_frame(fr, push=0.0):
    """Тот же кадр, что host_center(): зум 1.25, ведущий по центру; push — медленный наезд камеры."""
    z = 1.25 * (1 + push)
    big = cv2.resize(fr, (int(W * z), int(H * z)), interpolation=cv2.INTER_LINEAR)
    cx, cy = int(0.17 * W * 1.25) + W // 2, int(0.02 * H * 1.25) + H // 2       # центр кадра при z=1.25
    cx, cy = int(cx * (1 + push)), int(cy * (1 + push))
    a = big[cy - H // 2: cy + H // 2, cx - W // 2: cx + W // 2].astype(np.float32)
    a = a * (1 - _grad)
    return a.clip(0, 255).astype(np.uint8)


class Seg:
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks import python as mpt
        from mediapipe.tasks.python import vision
        self.mp = mp
        opts = vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path="models/selfie_multiclass_256x256.tflite"),
                                            output_confidence_masks=True)
        self.seg = vision.ImageSegmenter.create_from_options(opts); self.prev = None

    def __call__(self, rgb):
        r = self.seg.segment(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
        m = 1 - np.array(r.confidence_masks[0].numpy_view())
        if m.ndim == 3: m = m[..., 0]
        if m.shape != (H, W): m = cv2.resize(m, (W, H))
        m = np.clip((m - 0.35) / 0.3, 0, 1).astype(np.float32)
        if self.prev is not None: m = 0.6 * m + 0.4 * self.prev       # без дрожания края между кадрами
        self.prev = m
        return cv2.GaussianBlur(m, (0, 0), 2)

    def close(self): self.seg.close()


def over(base, lay, x, y):
    """alpha_composite с отрицательными координатами."""
    x, y = int(x), int(y)
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + lay.width), min(H, y + lay.height)
    if x1 <= x0 or y1 <= y0: return
    base.alpha_composite(lay.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def with_fg(im, host, m):
    """Вернуть человека поверх всего, что нарисовано за ним."""
    fg = Image.fromarray(host).convert("RGBA"); fg.putalpha(Image.fromarray((m * 255).astype(np.uint8))); im.alpha_composite(fg)


def tg(im): B.tg(im)


# ---------- 1. текст за ведущим ----------
def seg_text_behind(clip, seg, T=4.4, left="ГДЕ", right="ДНО?"):
    frs = clip_frames(clip, 0.4, T + 0.2)
    a, b = tl(left, 250, WHITE), tl(right, 250, YEL)
    ax, bx, y = 800 - a.width + 60, 1060, 400 - a.height // 2
    rows = slice(y + 40, y + a.height - 40)
    for k in range(int(T * FPS)):
        t = k / FPS; host = host_frame(frs[min(len(frs) - 1, int(t * 24))], push=0.035 * t / T); m = seg(host)
        im = Image.fromarray(host).convert("RGBA")
        # левый и правый край силуэта в строках текста: слово видно только снаружи головы
        on = m[rows] > 0.5; xs = np.arange(W)
        le = np.where(on.any(1), np.where(on, xs, W).min(1), 900); re = np.where(on.any(1), np.where(on, xs, 0).max(1), 1150)
        for word, x_fin, sgn, t0, edge in ((a, ax, +1, 0.45, le), (b, bx, -1, 0.7, re)):
            u_in, u_out = (t - t0) / 0.5, (t - (T - 0.75 + (t0 - 0.45) * 0.5)) / 0.35
            if u_in <= 0: continue
            off = 430 * (1 - ease_back(u_in)) + 430 * ease_in(u_out)
            x = x_fin + sgn * off
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); over(lay, word, x, y)
            al = np.asarray(lay.split()[3]).copy(); cols = xs[None, :]
            e = edge[:, None]; seg_rows = al[rows]
            seg_rows[(cols > e + 25) if sgn > 0 else (cols < e - 25)] = 0; al[rows] = seg_rows
            lay.putalpha(Image.fromarray(al)); im.alpha_composite(lay)
        with_fg(im, host, m); tg(im); yield im


# ---------- 2. знак из-за плеча ----------
def sign_sprite():
    s = Image.new("RGBA", (760, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    tri = [(380, 30), (730, 650), (30, 650)]
    d.polygon([(p[0] + 10, p[1] + 16) for p in tri], fill=(0, 0, 0, 110))
    d.polygon(tri, fill=RED); d.polygon([(380, 110), (650, 600), (110, 600)], fill=WHITE)
    d.text((380, 430), "−56%", font=F(150, 900), fill=INK, anchor="mm"); d.text((380, 545), "ОТ РЕКОРДА", font=F(46, 900), fill=RED, anchor="mm")
    return s.resize((600, 553), Image.LANCZOS)


def seg_sign(clip, seg, T=4.0):
    frs = clip_frames(clip, 0.3, T + 0.2); s = sign_sprite(); cx, cy = 400, 610
    for k in range(int(T * FPS)):
        t = k / FPS; host = host_frame(frs[min(len(frs) - 1, int(t * 24))], push=0.03 * t / T); m = seg(host)
        im = Image.fromarray(host).convert("RGBA")
        u = (t - 0.35) / 0.55
        if u > 0:
            w = max(0.0, t - 0.35)
            ang = -8 + 16 * math.exp(-4.5 * w) * math.cos(10 * w)               # качнулся и успокоился
            dy = 700 * (1 - ease_back(u)) + 7 * math.sin(2 * math.pi * 0.6 * w) + 760 * ease_in((t - (T - 0.5)) / 0.4)
            r = s.rotate(ang, resample=Image.BICUBIC, expand=True)
            over(im, r, cx - r.width / 2, cy - r.height / 2 + dy)
        with_fg(im, host, m); tg(im); yield im


# ---------- 3. печатная машинка ----------
def seg_typewriter(clip, T=5.0):
    frs = clip_frames(clip, 0.2, T + 0.2)
    lines = ["1. ПОЧЕМУ ОН УПАЛ", "2. ТАКОЕ УЖЕ БЫЛО?", "3. ГДЕ ДНО"]
    times, t = [], 0.35
    for ln in lines: times.append(t); t += len(ln) * 0.045 + 0.3
    for k in range(int(T * FPS)):
        t = k / FPS; im = Image.fromarray(host_frame(frs[min(len(frs) - 1, int(t * 24))], push=0.03 * t / T)).convert("RGBA")
        y, cur = 760, None
        for i, (ln, t0) in enumerate(zip(lines, times)):
            n = int((t - t0) / 0.045) + 1 if t >= t0 else 0
            if n <= 0: break
            n = min(n, len(ln)); typing = n < len(ln) or (i == len(lines) - 1)
            last = i == len(lines) - 1 or t < times[i + 1]
            col = YEL if last else WHITE
            over(im, tl(ln[:n], 52, col), 60, y - 60); cur = (ln[:n], y, col); y += 78
        if cur and (int(t * 2.6) % 2 == 0 or t < times[-1] + len(lines[-1]) * 0.045):
            d0 = ImageDraw.Draw(im); wpx = d0.textlength(cur[0], font=F(52, 900))
            d0.rounded_rectangle((60 + 60 + wpx + 8, cur[1] - 26, 60 + 60 + wpx + 16, cur[1] + 30), 3, fill=cur[2])
        tg(im); yield im


# ---------- 4. заставка главы ----------
def seg_chapter(n=None, text="ТАКОЕ УЖЕ БЫЛО", T=3.4):
    """Заставка темы. Номер главы («ГЛАВА №N») НЕ пишем (владелец 25.11.2026) — n оставлен только для совместимости."""
    title = tl(text, 120, WHITE); badge = Image.new("RGBA", (360, 110), (0, 0, 0, 0)); d = ImageDraw.Draw(badge)
    d.rounded_rectangle((10, 10, 350, 100), 18, fill=YEL); d.text((180, 55), f"ГЛАВА №{n}", font=F(48, 900), fill=INK, anchor="mm")
    I, J = np.meshgrid(np.arange(70) / 69, np.arange(40) / 39, indexing="ij")
    for k in range(int(T * FPS)):
        t = k / FPS; ph = t * 1.3; fade = ease_out(t / 0.5) * (1 - ease_in((t - (T - 0.3)) / 0.3))
        z = np.sin(I * 7 + J * 3 + ph) * 0.5 + np.sin(I * 3 - J * 5 - ph * 0.7) * 0.5
        sc = 1 + 0.04 * t / T
        X = W / 2 + (80 + I * 1500 + J * 260 - W / 2) * sc; Y = H / 2 + (200 + J * 820 - z * 90 * (0.4 + J) - H / 2) * sc
        R = (1.2 + 2.6 * J) * sc; C = (70 + 120 * J) * fade
        a = np.full((H, W, 3), (10, 10, 12), np.uint8)
        for x, y_, r, c in zip(X.ravel(), Y.ravel(), R.ravel(), C.ravel()):
            cv2.circle(a, (int(x * 16), int(y_ * 16)), int(r * 16), (int(c), int(c), int(c) + 8), -1, cv2.LINE_AA, shift=4)
        im = Image.fromarray(a).convert("RGBA")
        ub = (t - 0.25) / 0.45
        if n and ub > 0: over(im, badge, 1450 + 520 * (1 - ease_back(ub)) + 600 * ease_in((t - (T - 0.35)) / 0.3), 80)
        ut = (t - 0.5) / 0.4
        if ut > 0:
            al = min(1, ut * 3) * (1 - ease_in((t - (T - 0.3)) / 0.25))
            B.put(im, title, W / 2, H / 2 + 20, scale=0.6 + 0.4 * ease_back(ut), alpha=al)
        yield im


# ---------- 5. счётчики и прогресс ----------
def card_sprite(w, h, radius=34, fill=WHITE):
    pad = 60; s = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    B.card(s, (pad, pad, pad + w, pad + h), radius, fill=fill); return s, pad


def coin(r=34):
    s = Image.new("RGBA", (2 * r + 8, 2 * r + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.ellipse((4, 4, 4 + 2 * r, 4 + 2 * r), fill=YEL, outline=INK, width=4); d.text((r + 4, r + 6), "₿", font=F(40, 900), fill=INK, anchor="mm")
    return s


def seg_counters(name, T=5.2):
    bg = B.background(name); cs, pad = card_sprite(480, 330); big, _ = card_sprite(1540, 260); cn = coin()
    head = tl("ЧТО СЛУЧИЛОСЬ ЗА НОЯБРЬ", 72, INK)
    cards = [("за ноябрь", 0, -29, lambda v: f"−{abs(v):.0f}%", RED), ("от рекорда", 0, -56, lambda v: f"−{abs(v):.0f}%", RED),
             ("сейчас", 126198, 60200, lambda v: "$" + f"{v:,.0f}".replace(",", " "), INK)]
    for k in range(int(T * FPS)):
        t = k / FPS; im = bg.copy(); d = None
        uh = t / 0.4; B.put(im, head, W / 2, 95, alpha=min(1, uh * 2), dy=-50 * (1 - ease_out(uh)))
        for i, (lab, st, en, fmt, col) in enumerate(cards):
            t0 = 0.25 + i * 0.15; u = (t - t0) / 0.45
            if u <= 0: continue
            x, y = 190 + i * 530, 230 + 140 * (1 - ease_back(u))
            c = cs.copy(); c.putalpha(c.split()[3].point(lambda v, a=min(1, u * 3): int(v * a))); over(im, c, x - pad, y - pad)
            d = ImageDraw.Draw(im); v = st + (en - st) * ease_out((t - t0 - 0.2) / 1.0)
            d.text((x + 240, y + 70), lab, font=F(38, 700), fill=GREY, anchor="mm"); d.text((x + 240, y + 210), fmt(v), font=F(110, 900), fill=col, anchor="mm")
        u = (t - 0.9) / 0.45
        if u > 0:
            y = 640 + 140 * (1 - ease_back(u)); over(im, big, 190 - pad, y - pad); d = ImageDraw.Draw(im)
            d.text((260, y + 65), "Путь от рекорда $126 198 до дна", font=F(40, 800), fill=INK, anchor="lm")
            d.rounded_rectangle((260, y + 140, 1660, y + 180), 20, fill=(236, 236, 240))
            p = 0.56 * ease_out((t - 1.4) / 1.5); bx = 260 + int(1400 * p)
            if p > 0.01: d.rounded_rectangle((260, y + 140, max(300, bx), y + 180), 20, fill=RED)
            rc = cn.rotate(-math.degrees(1400 * p / 34), resample=Image.BICUBIC)       # монетка катится
            over(im, rc, bx - rc.width / 2, y + 160 - rc.height / 2)
            d = ImageDraw.Draw(im); d.text((bx, y + 222), f"{p * 100:.0f}%", font=F(34, 900), fill=RED, anchor="mm")
        yield im


def main(out, name="РЫНКИ"):
    hc = "samples/royal/markets_01_host"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                           stdin=subprocess.PIPE)
    seg = Seg(); marks, n = [], 0
    parts = [("Текст за ведущим", seg_text_behind(f"{hc}/h04.mp4", seg)), ("Знак из-за плеча", seg_sign(f"{hc}/h12.mp4", seg)),
             ("Печатная машинка", seg_typewriter(f"{hc}/h22.mp4")), ("Заставка главы", seg_chapter()), ("Счётчики", seg_counters(name))]
    for label, gen in parts:
        marks.append((label, n / FPS)); seg.prev = None
        for im in gen: enc.stdin.write(im.convert("RGB").tobytes()); n += 1
        print(label, "ok", flush=True)
    seg.close(); enc.stdin.close(); enc.wait()
    for label, s in marks: print(f"{int(s // 60)}:{s % 60:04.1f}  {label}")


if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:3]))
