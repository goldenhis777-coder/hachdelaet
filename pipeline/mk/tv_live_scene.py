"""Монтаж живого графика TradingView (запись pipeline/tv_live.py): крупное окно с адресом tradingview.com, появляется НА МЕСТЕ
(чуть «растягивается», без выезда снизу), поверх — курсор мыши с нажатиями. Тёмная тема, логотип TradingView в кадре.
    python3 pipeline/mk/tv_live_scene.py <out.mp4> <rec.mp4> <rec.json> [название_канала]"""
import os, sys, json, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
import brand_mock as B, brand_anim as A
from brand_mock import W, H, F, YEL, ease_back, ease_out
from brand_anim import over

FPS = 30


def cursor_sprite(h=34):
    s = 4; pts = [(0, 0), (0, 25), (6, 19), (10, 29), (14, 27), (10, 18), (18, 18)]
    im = Image.new("RGBA", (24 * s, 34 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = [(x * s + 2 * s, y * s + 2 * s) for x, y in pts]; d.polygon(P, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=int(1.6 * s))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).polygon([(x + 3 * s, y + 4 * s) for x, y in P], fill=(0, 0, 0, 110))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2 * s))); out.alpha_composite(im)
    return out.resize((int(out.width * h / out.height), h), Image.LANCZOS)


def window(view, bar=48):
    vw, vh = view.size; pad = 34
    win = Image.new("RGBA", (vw + 2 * pad, vh + bar + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", win.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 12, pad + vw, pad + vh + bar + 12), 18, fill=(0, 0, 0, 90))
    win.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    body = Image.new("RGBA", (vw, vh + bar), (0, 0, 0, 0)); d = ImageDraw.Draw(body)
    d.rounded_rectangle((0, 0, vw - 1, vh + bar - 1), 18, fill=(30, 32, 38, 255))
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))): d.ellipse((20 + i * 26, bar / 2 - 7, 34 + i * 26, bar / 2 + 7), fill=c)
    ub = (112, 10, 112 + 460, bar - 10); d.rounded_rectangle(ub, 14, fill=(52, 54, 62, 255))
    d.text((ub[0] + 18, (ub[1] + ub[3]) / 2), "tradingview.com", font=F(22, 700), fill=(200, 202, 210), anchor="lm")
    body.paste(view, (0, bar)); m = Image.new("L", body.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, vw - 1, vh + bar - 1), 18, fill=255)
    body.putalpha(m); win.alpha_composite(body, (pad, pad)); return win, pad, bar


def main(out, rec, meta_path, name="РЫНКИ", width=1760):
    meta = json.load(open(meta_path, encoding="utf-8")); cur = meta["cursor"]; clip = meta["clip_css"]
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", rec],
                          capture_output=True, text=True).stdout.strip().split(","); rw, rh = int(info[0]), int(info[1])
    vh = int(rh * width / rw)
    if vh + 48 + 68 > H - 20: width = int((H - 20 - 48 - 68) * rw / rh); vh = int(rh * width / rw)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", rec, "-vf", f"scale={width}:{vh}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    bg = B.background(name); cs = cursor_sprite(46); k = width / clip["width"]; n = 0; ripple = []
    while True:
        raw = dec.stdout.read(width * vh * 3)
        if len(raw) < width * vh * 3: break
        t = n / FPS; view = Image.frombytes("RGB", (width, vh), raw).convert("RGBA")
        if n < len(cur):                                              # курсор + «круги» от нажатий
            cx, cy, dn = cur[n]; px, py = cx * k, cy * k
            if dn and (n == 0 or not cur[n - 1][2]): ripple.append([px, py, n])
            dv = ImageDraw.Draw(view)
            for rx, ry, n0 in ripple:
                u = (n - n0) / 12
                if 0 <= u <= 1: r = 10 + 26 * u; dv.ellipse((rx - r, ry - r, rx + r, ry + r), outline=YEL + (int(230 * (1 - u)),), width=4)
            c = cs if not dn else cs.resize((int(cs.width * 0.88), int(cs.height * 0.88)), Image.LANCZOS)
            view.alpha_composite(c, (int(px), int(py)))
        win, pad, bar = window(view)
        u = t / 0.45; sc = 0.94 + 0.06 * ease_back(u); al = min(1.0, t / 0.25)      # появляется на месте, чуть «растягиваясь»
        im = bg.copy(); w2 = win.resize((int(win.width * sc), int(win.height * sc)), Image.LANCZOS) if sc != 1 else win
        if al < 1: w2.putalpha(w2.split()[3].point(lambda v: int(v * al)))
        over(im, w2, W / 2 - w2.width / 2, H / 2 - w2.height / 2)
        enc.stdin.write(im.convert("RGB").tobytes()); n += 1
    enc.stdin.close(); enc.wait(); dec.wait(); print(out, n, "кадров")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], *(sys.argv[4:5]))
