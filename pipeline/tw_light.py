#!/usr/bin/env python3
"""Трейд Воркер — ЛЁГКИЙ монтаж в качестве записи (паспорт docs/channels/tradeworker.md).

    python3 pipeline/tw_light.py episodes/tw02/edit.json <workdir> <out.mp4> [--still t out.jpg] [--only a b]

Что делает (и ничего больше):
- 0..intro_end — ведущий HeyGen на весь экран; morph — плавный уход в окно справа снизу (кроп CROP, чёрная обводка);
- дальше запись экрана владельца как есть + окно ведущего до конца;
- zooms [t0, t1, z, L, T] — приближение (окно 1/z, левый верх L,T в долях кадра), разгон/торможение ramp;
- cards — вставки на весь экран (сейчас: fear_greed — реальная карточка CoinMarketCap) с короткими переходами;
- звук — дорожка записи КОПИЕЙ (без обработки); видео — x264 CRF (по умолчанию 16), размер и к/с как у записи.
Обычные куски собирает ffmpeg (запись + окно ведущего), особые (переход, приближения, вставки) — Python/OpenCV;
куски — сырой H.264 без B-кадров, склейка байтами, затем один mux со звуком записи.
"""
import json, os, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
X264 = ["-c:v", "libx264", "-preset", "veryfast", "-bf", "0", "-g", "120", "-pix_fmt", "yuv420p"]


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out); s = j["streams"][0]
    num, den = map(int, s["r_frame_rate"].split("/"))
    return dict(w=s["width"], h=s["height"], fps=num / den, nb=int(s.get("nb_frames") or 0), dur=float(j["format"]["duration"]))


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def rounded(w, h, r, ss=4):
    """Сглаженная маска скруглённого прямоугольника (0..255)."""
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), max(0, r) * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def reader(path, start, n, vf, w, h):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(start, 0):.6f}", "-i", path, "-vf", vf, "-frames:v", str(n),
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=w * h * 3 * 4)
    last = None
    for _ in range(n):
        b = p.stdout.read(w * h * 3)
        if len(b) == w * h * 3:
            last = np.frombuffer(b, np.uint8).reshape(h, w, 3)
        yield last          # если источник кончился раньше — держим последний кадр
    p.stdout.close(); p.wait()


class Light:
    def __init__(self, cfg, wd):
        self.cfg, self.wd = cfg, wd
        self.src = cfg["src"]; self.hey = cfg["heygen"]
        si = probe(self.src); hi = probe(self.hey)
        self.W, self.H, self.fps = si["w"], si["h"], si["fps"]
        self.N = si["nb"] or round(si["dur"] * self.fps)
        self.hw, self.hh = hi["w"], hi["h"]
        self.off = float(cfg.get("heygen_offset", 0.0))
        k = self.H / 1080
        self.k = k
        self.PW, self.PH = round(448 * k), round(320 * k)
        self.M, self.B, self.R = round(36 * k), round(6 * k), round(26 * k)
        self.PX, self.PY = self.W - self.PW - self.M, self.H - self.PH - self.M
        self.crop = cfg.get("crop", [0.212, 0.0, 0.806, 0.753])
        self.ie, self.morph = float(cfg.get("intro_end", 10.0)), float(cfg.get("morph", 0.7))
        self.ramp = float(cfg.get("ramp", 0.6))
        self.crf = str(cfg.get("crf", 16))
        os.makedirs(wd, exist_ok=True)
        m = rounded(self.PW, self.PH, self.R)
        m.save(os.path.join(wd, "pip_mask.png"))
        self.mask = (np.asarray(m, np.float32) / 255.0)[..., None]
        bw, bh = self.PW + 2 * self.B, self.PH + 2 * self.B
        bm = rounded(bw, bh, self.R + self.B)
        Image.merge("RGBA", [Image.new("L", (bw, bh), 0)] * 3 + [bm]).save(os.path.join(wd, "pip_border.png"))
        self.bmask = (np.asarray(bm, np.float32) / 255.0)[..., None]
        cx0, cy0, cx1, cy1 = self.crop
        self.pip_vf = (f"fps={self.fps:g},crop=iw*{cx1 - cx0:.4f}:ih*{cy1 - cy0:.4f}:iw*{cx0:.4f}:ih*{cy0:.4f},"
                       f"scale={self.PW}:{self.PH}:flags=lanczos")
        self.cards = [(FGRow if c.get("type") == "fear_greed_row" else Card)(c, self) for c in cfg.get("cards", [])]

    # ---------------------------------------------------------------- план кусков
    def segments(self):
        f = lambda t: int(round(t * self.fps))
        special = [(self.ie, self.ie + self.morph)] + [(z[0], z[1]) for z in self.cfg.get("zooms", [])] + \
                  [(c.t0 - c.fade, c.t1 + c.fade) for c in self.cards]
        special = sorted((f(a), f(b)) for a, b in special)
        merged = []
        for a, b in special:
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
            else:
                merged.append((a, b))
        segs, cur = [("intro", 0, f(self.ie))], f(self.ie)
        for a, b in merged:
            if a > cur:
                segs.append(("plain", cur, a))
            segs.append(("special", max(a, cur), b)); cur = b
        if cur < self.N:
            segs.append(("plain", cur, self.N))
        return segs

    # ---------------------------------------------------------------- куски через ffmpeg
    def run_ffmpeg(self, kind, a, b, out):
        n, t = b - a, (a + 0.25) / self.fps
        if kind == "intro":
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{max(t + self.off, 0):.6f}", "-i", self.hey,
                   "-vf", f"fps={self.fps:g},scale={self.W}:{self.H}:flags=lanczos,format=yuv420p", "-frames:v", str(n)]
        else:
            fc = (f"[1:v]{self.pip_vf},format=rgba[h];[2:v]format=gray[m];[h][m]alphamerge[hp];"
                  f"[0:v][3:v]overlay={self.PX - self.B}:{self.PY - self.B}[s1];[s1][hp]overlay={self.PX}:{self.PY},format=yuv420p[v]")
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{max(t, 0):.6f}", "-i", self.src,
                   "-ss", f"{max(t + self.off, 0):.6f}", "-i", self.hey,
                   "-framerate", f"{self.fps:g}", "-loop", "1", "-i", os.path.join(self.wd, "pip_mask.png"),
                   "-framerate", f"{self.fps:g}", "-loop", "1", "-i", os.path.join(self.wd, "pip_border.png"),
                   "-filter_complex", fc, "-map", "[v]", "-frames:v", str(n)]
        subprocess.run(cmd + X264 + ["-crf", self.crf, "-an", "-f", "h264", out], check=True)

    # ---------------------------------------------------------------- особые куски (кадр за кадром)
    def zoom_at(self, t):
        for t0, t1, z, L, T in self.cfg.get("zooms", []):
            if t0 <= t < t1:
                p = ease((t - t0) / self.ramp) * ease((t1 - t) / self.ramp)
                return 1 + (z - 1) * p, L, T, z
        return None

    def zoomed(self, fr, t):
        zz = self.zoom_at(t)
        if not zz:
            return fr
        zc, L, T, z = zz
        # окно 1/zc сжимается к якорю: ax = L/(1-1/z). L = 1-1/z → правый край кадра (шкала цен TradingView)
        # закреплён на всём разгоне — правило владельца 11.12.2026: правую часть с котировками не обрезаем
        span = 1 - 1 / z if z != 1 else 1
        ax, ay = min(max(L / span, 0), 1), min(max(T / span, 0), 1)
        w, h = self.W / zc, self.H / zc
        x0, y0 = ax * (self.W - w), ay * (self.H - h)
        M = np.float32([[zc, 0, -x0 * zc], [0, zc, -y0 * zc]])
        return cv2.warpAffine(fr, M, (self.W, self.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    def put_pip(self, img, pip):
        x, y, B = self.PX, self.PY, self.B
        reg = img[y - B:y + self.PH + B, x - B:x + self.PW + B].astype(np.float32)
        reg *= (1 - self.bmask)
        img[y - B:y + self.PH + B, x - B:x + self.PW + B] = reg.astype(np.uint8)
        reg = img[y:y + self.PH, x:x + self.PW].astype(np.float32)
        img[y:y + self.PH, x:x + self.PW] = (pip * self.mask + reg * (1 - self.mask)).astype(np.uint8)

    def morph_frame(self, base, full, t):
        p = ease((t - self.ie) / self.morph)
        z = 1.0
        f0 = (0.5 - 0.5 / z, 0.5 - 0.5 / z, 0.5 + 0.5 / z, 0.5 + 0.5 / z)
        fr = [f0[i] + (self.crop[i] - f0[i]) * p for i in range(4)]
        sx0, sy0, sx1, sy1 = (int(round(fr[0] * self.hw)), int(round(fr[1] * self.hh)),
                              int(round(fr[2] * self.hw)), int(round(fr[3] * self.hh)))
        x0, y0 = int(round(self.PX * p)), int(round(self.PY * p))
        w = max(2, int(round(self.W + (self.PW - self.W) * p))); h = max(2, int(round(self.H + (self.PH - self.H) * p)))
        sub = cv2.resize(full[sy0:sy1, sx0:sx1], (w, h), interpolation=cv2.INTER_AREA if w < sx1 - sx0 else cv2.INTER_CUBIC)
        r = int(self.R * p); B = int(round(self.B * p))
        img = base.copy()
        if B > 0:
            bm = (np.asarray(rounded(w + 2 * B, h + 2 * B, r + B), np.float32) / 255.0)[..., None]
            ya, xa = max(y0 - B, 0), max(x0 - B, 0)
            yb, xb = min(y0 + h + B, self.H), min(x0 + w + B, self.W)
            bm = bm[ya - (y0 - B):yb - (y0 - B), xa - (x0 - B):xb - (x0 - B)]
            img[ya:yb, xa:xb] = (img[ya:yb, xa:xb].astype(np.float32) * (1 - bm)).astype(np.uint8)
        m = (np.asarray(rounded(w, h, r), np.float32) / 255.0)[..., None]
        reg = img[y0:y0 + h, x0:x0 + w].astype(np.float32)
        img[y0:y0 + h, x0:x0 + w] = (sub * m + reg * (1 - m)).astype(np.uint8)
        return img

    def compose(self, t, scr, pip, full):
        img = self.zoomed(scr, t)
        for c in self.cards:
            a = c.alpha(t)
            if a > 0:
                cf = c.frame(t)
                img = cf if a >= 1 else cv2.addWeighted(cf, a, img, 1 - a, 0)
        if self.ie <= t < self.ie + self.morph:
            return self.morph_frame(img, full, t)
        if not img.flags.writeable:
            img = img.copy()
        self.put_pip(img, pip)
        return img

    def run_special(self, a, b, out):
        n, t = b - a, (a + 0.25) / self.fps
        scr = reader(self.src, t, n, "null", self.W, self.H)
        pip = reader(self.hey, t + self.off, n, self.pip_vf, self.PW, self.PH)
        need_full = (a / self.fps) < self.ie + self.morph and (b / self.fps) > self.ie
        full = reader(self.hey, t + self.off, n, f"fps={self.fps:g}", self.hw, self.hh) if need_full else iter(lambda: None, 1)
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{self.W}x{self.H}",
                                "-r", f"{self.fps:g}", "-i", "-"] + X264 + ["-crf", self.crf, "-f", "h264", out], stdin=subprocess.PIPE)
        for i, (s, p, fu) in enumerate(zip(scr, pip, full)):
            enc.stdin.write(self.compose((a + i) / self.fps, s, p, fu).tobytes())
        enc.stdin.close()
        if enc.wait():
            raise SystemExit("encode failed")

    def still(self, t, out):
        f = int(round(t * self.fps)); tt = (f + 0.25) / self.fps
        if t < self.ie:
            fr = next(reader(self.hey, tt + self.off, 1, f"fps={self.fps:g},scale={self.W}:{self.H}", self.W, self.H))
        else:
            s = next(reader(self.src, tt, 1, "null", self.W, self.H))
            p = next(reader(self.hey, tt + self.off, 1, self.pip_vf, self.PW, self.PH))
            fu = next(reader(self.hey, tt + self.off, 1, f"fps={self.fps:g}", self.hw, self.hh))
            fr = self.compose(f / self.fps, s, p, fu)
        cv2.imwrite(out, fr, [cv2.IMWRITE_JPEG_QUALITY, 92])

    def render(self, out, only=None):
        segs = self.segments()
        parts = []
        for i, (kind, a, b) in enumerate(segs):
            if b <= a:
                continue
            pth = os.path.join(self.wd, f"seg_{i:03d}_{kind}.h264")
            parts.append(pth)
            if only and not (a < only[1] * self.fps and b > only[0] * self.fps):
                continue
            if os.path.exists(pth + ".ok"):
                continue
            print(f"[{i + 1}/{len(segs)}] {kind} {a / self.fps:7.2f}–{b / self.fps:7.2f} с ({b - a} кадров)", flush=True)
            (self.run_special if kind == "special" else lambda a_, b_, o_: self.run_ffmpeg(kind, a_, b_, o_))(a, b, pth)
            open(pth + ".ok", "w").write("ok")
        if only:
            return
        allv = os.path.join(self.wd, "all.h264")
        with open(allv, "wb") as w:
            for pth in parts:
                with open(pth, "rb") as r:
                    while True:
                        chunk = r.read(1 << 24)
                        if not chunk:
                            break
                        w.write(chunk)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", f"{self.fps:g}", "-i", allv, "-i", self.src,
                        "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", out], check=True)
        os.remove(allv)


class Card:
    """fear_greed — реальная карточка CoinMarketCap «Максимум и минимум года» по центру на тёмном фоне,
    оранжевая обводка вокруг «Сильный страх — 2», лёгкий наезд к ней."""

    def __init__(self, c, L):
        self.t0, self.t1, self.fade = float(c["t0"]), float(c["t1"]), float(c.get("fade", 0.2))
        W, H, k = L.W, L.H, L.k
        self.W, self.H = W, H
        card = Image.open(os.path.join(ROOT, c["png"])).convert("RGB")
        cw = round(1180 * k); s = cw / card.width
        card = card.resize((cw, round(card.height * s)), Image.LANCZOS)
        badge = [v * s for v in c.get("badge", (396, 260, 694, 312))]
        q = 4
        bg = Image.new("RGB", (W // q, H // q), (11, 14, 22))
        g = Image.new("L", (W // q, H // q), 0)
        ImageDraw.Draw(g).ellipse((W * 0.2 / q, H * 0.05 / q, W * 0.8 / q, H * 0.95 / q), fill=110)
        g = g.filter(ImageFilter.GaussianBlur(220 * k / q))
        bg = Image.composite(Image.new("RGB", bg.size, (38, 28, 70)), bg, g).resize((W, H), Image.BICUBIC).convert("RGBA")
        cx, cy = (W - card.width) // 2, (H - card.height) // 2 - round(30 * k)
        sh = Image.new("RGBA", (W // q, H // q), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(((cx + 10 * k) / q, (cy + 24 * k) / q, (cx + card.width + 10 * k) / q,
                                              (cy + card.height + 34 * k) / q), 30 * k / q, fill=(0, 0, 0, 180))
        bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30 * k / q)).resize((W, H), Image.BICUBIC))
        bg.paste(card, (cx, cy))
        font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "InterDisplay-Medium.otf"), round(28 * k))
        txt = "coinmarketcap.com  •  Индекс страха и жадности"
        d = ImageDraw.Draw(bg)
        tw = d.textlength(txt, font=font)
        d.text(((W - tw) / 2, cy + card.height + 28 * k), txt, font=font, fill=(150, 156, 175))
        self.base = cv2.cvtColor(np.asarray(bg.convert("RGB")), cv2.COLOR_RGB2BGR)
        x0, y0, x1, y1 = badge
        x0 += cx - 14 * k; x1 += cx + 14 * k; y0 += cy - 12 * k; y1 += cy + 12 * k
        ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ring).rounded_rectangle((x0, y0, x1, y1), round(40 * k), outline=(255, 176, 46, 255), width=round(7 * k))
        gl = ring.filter(ImageFilter.GaussianBlur(10 * k))
        gl.alpha_composite(ring)
        ra = np.asarray(gl, np.float32)
        self.ring_rgb = cv2.cvtColor(ra[..., :3], cv2.COLOR_RGB2BGR)
        self.ring_a = ra[..., 3:] / 255.0
        self.bx, self.by = (x0 + x1) / 2 / W, (y0 + y1) / 2 / H
        self.full = None

    def alpha(self, t):
        if t < self.t0 - self.fade or t >= self.t1 + self.fade:
            return 0.0
        return min(ease((t - (self.t0 - self.fade)) / (2 * self.fade)), ease(((self.t1 + self.fade) - t) / (2 * self.fade)))

    def frame(self, t):
        p = ease((t - self.t0 - 0.9) / 0.5)
        if p >= 1 and self.full is not None:
            img = self.full
        else:
            a = self.ring_a * p
            img = (self.base * (1 - a) + self.ring_rgb * a).astype(np.uint8)
            if p >= 1:
                self.full = img
        u = ease((t - self.t0) / (self.t1 - self.t0))
        z = 1 + 0.10 * u
        cx, cy = 0.5 + (self.bx - 0.5) * u, 0.5 + (self.by - 0.5) * u
        w, h = self.W / z, self.H / z
        x0 = min(max(cx * self.W - w / 2, 0), self.W - w); y0 = min(max(cy * self.H - h / 2, 0), self.H - h)
        M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
        return cv2.warpAffine(img, M, (self.W, self.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


class FGRow:
    """fear_greed_row — три реальные карточки страницы CoinMarketCap (рус.) «Индекс страха и жадности» в ряд:
    шкала с текущим значением, «Исторические значения», «Максимум и минимум года». Карточки выезжают по очереди,
    затем оранжевые рамки на значениях, которые называет владелец (rings: [[карточка, x0, y0, x1, y1], ...] в px карточки),
    лёгкий наезд. Ряд — выше окна ведущего (справа снизу)."""

    def __init__(self, c, L):
        self.t0, self.t1, self.fade = float(c["t0"]), float(c["t1"]), float(c.get("fade", 0.2))
        W, H, k = L.W, L.H, L.k
        self.W, self.H, self.k = W, H, k
        q = 4
        bg = Image.new("RGB", (W // q, H // q), (11, 14, 22))
        g = Image.new("L", (W // q, H // q), 0)
        ImageDraw.Draw(g).ellipse((W * 0.15 / q, H * 0.0 / q, W * 0.85 / q, H * 0.85 / q), fill=110)
        g = g.filter(ImageFilter.GaussianBlur(220 * k / q))
        self.bg = cv2.cvtColor(np.asarray(Image.composite(Image.new("RGB", bg.size, (38, 28, 70)), bg, g)
                                          .resize((W, H), Image.BICUBIC)), cv2.COLOR_RGB2BGR)
        box = c.get("box", [9, 9, 755, 382])
        cards = [Image.open(os.path.join(ROOT, pth)).convert("RGB").crop(box) for pth in c["pngs"]]
        gap = round(30 * k)
        total = sum(im.width for im in cards) + gap * (len(cards) - 1)
        s = min(1.0, (W - 2 * round(60 * k)) / total) * float(c.get("scale", 1.0))
        cards = [im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS) for im in cards]
        total = sum(im.width for im in cards) + gap * (len(cards) - 1)
        x, y = (W - total) // 2, round(H * float(c.get("y", 0.40))) - cards[0].height // 2
        self.items = []
        rad = round(22 * s)
        for im in cards:
            m = rounded(im.width, im.height, rad)
            sh = Image.new("L", (im.width + 160, im.height + 160), 0)
            ImageDraw.Draw(sh).rounded_rectangle((80, 95, 80 + im.width, 95 + im.height), rad, fill=170)
            sh = sh.filter(ImageFilter.GaussianBlur(28 * k))
            self.items.append(dict(img=cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR), mask=(np.asarray(m, np.float32) / 255)[..., None],
                                   sh=(np.asarray(sh, np.float32) / 255)[..., None], x=x, y=y))
            x += im.width + gap
        self.rings = []
        for ci, x0, y0, x1, y1 in c.get("rings", []):
            it = self.items[ci]
            pad = 10 * s
            self.rings.append((it["x"] + x0 * s - pad, it["y"] + y0 * s - pad, it["x"] + x1 * s + pad, it["y"] + y1 * s + pad))
        ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for r in self.rings:
            ImageDraw.Draw(ring).rounded_rectangle(r, round((r[3] - r[1]) / 2), outline=(255, 176, 46, 255), width=round(6 * k))
        gl = ring.filter(ImageFilter.GaussianBlur(10 * k)); gl.alpha_composite(ring)
        ra = np.asarray(gl, np.float32)
        self.ring_rgb = cv2.cvtColor(ra[..., :3], cv2.COLOR_RGB2BGR); self.ring_a = ra[..., 3:] / 255.0
        font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "InterDisplay-Medium.otf"), round(26 * k))
        cap = Image.new("RGBA", (W, round(60 * k)), (0, 0, 0, 0))
        txt = "coinmarketcap.com  •  Индекс страха и жадности"
        d = ImageDraw.Draw(cap); tw = d.textlength(txt, font=font)
        d.text(((W - tw) / 2, 0), txt, font=font, fill=(150, 156, 175, 255))
        ca = np.asarray(cap, np.float32)
        self.cap_rgb, self.cap_a = cv2.cvtColor(ca[..., :3], cv2.COLOR_RGB2BGR), ca[..., 3:] / 255
        self.cap_y = self.items[0]["y"] + cards[0].height + round(40 * k)
        self.static = None

    alpha = Card.alpha

    def _paste(self, img, src, a, x, y):
        h, w = src.shape[:2]
        x, y = int(round(x)), int(round(y))
        xa, ya, xb, yb = max(x, 0), max(y, 0), min(x + w, self.W), min(y + h, self.H)
        if xb <= xa or yb <= ya:
            return
        s, aa = src[ya - y:yb - y, xa - x:xb - x], a[ya - y:yb - y, xa - x:xb - x]
        reg = img[ya:yb, xa:xb].astype(np.float32)
        img[ya:yb, xa:xb] = (s * aa + reg * (1 - aa)).astype(np.uint8)

    def frame(self, t):
        u = t - self.t0
        done = u > 1.9
        if done and self.static is not None:
            img = self.static
        else:
            img = self.bg.copy()
            for i, it in enumerate(self.items):
                p = ease((u - 0.25 * i) / 0.55)
                if p <= 0:
                    continue
                dy = (1 - p) * 60 * self.k
                sh = it["sh"] * p
                self._paste(img, np.zeros((sh.shape[0], sh.shape[1], 3), np.float32), sh, it["x"] - 80, it["y"] - 80 + dy)
                self._paste(img, it["img"], it["mask"] * p, it["x"], it["y"] + dy)
            pc = ease((u - 0.6) / 0.6)
            if pc > 0:
                self._paste(img, self.cap_rgb, self.cap_a * pc, 0, self.cap_y)
            pr = ease((u - 1.3) / 0.5)
            if pr > 0:
                a = self.ring_a * pr
                img = (img * (1 - a) + self.ring_rgb * a).astype(np.uint8)
            if done:
                self.static = img
        z = 1 + 0.05 * ease(u / (self.t1 - self.t0))
        w, h = self.W / z, self.H / z
        x0, y0 = (self.W - w) / 2, (self.H - h) * 0.4
        M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
        return cv2.warpAffine(img, M, (self.W, self.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def main():
    cfg = json.load(open(sys.argv[1]))
    for key in ("src", "heygen"):
        if not os.path.isabs(cfg[key]):
            cfg[key] = os.path.join(ROOT, cfg[key])
    L = Light(cfg, sys.argv[2])
    if "--still" in sys.argv:
        i = sys.argv.index("--still")
        L.still(float(sys.argv[i + 1]), sys.argv[i + 2]); return
    only = None
    if "--only" in sys.argv:
        i = sys.argv.index("--only"); only = (float(sys.argv[i + 1]), float(sys.argv[i + 2]))
    L.render(sys.argv[3], only)


if __name__ == "__main__":
    main()
