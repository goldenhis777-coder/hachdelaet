"""Shared scene art + render loop for «Протокол капитала» episodes."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from noir import *  # noqa

def make_paper(title):
    w, h = 820, 700
    rng = np.random.default_rng(5)
    arr = np.full((h, w, 3), PAPER, np.float32) + rng.normal(0, 6, (h, w, 1))
    arr *= (1 - .18 * ((np.linspace(-1, 1, w)[None, :, None]) ** 2 + (np.linspace(-1, 1, h)[:, None, None]) ** 2))
    p = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(p)
    for y in range(150, h - 40, 92): d.line([(50, y), (w - 50, y)], fill=(170, 150, 120, 120), width=2)
    d.line([(110, 30), (110, h - 30)], fill=(200, 90, 80, 110), width=2)
    d.text((140, 50), title, font=fs("BoldItalic", 54), fill=INK)
    return p

def stamp(text, col):
    sp = spr(text, inter("Black", 44), col, tr=6)
    w, h = sp.width - 40, sp.height - 50
    s = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle([12, 12, w + 28, h + 28], 10, outline=col + (255,), width=6)
    s.alpha_composite(sp, ((s.width - sp.width) // 2, (s.height - sp.height) // 2))
    return s

STAMP_RED, STAMP_GOLD = (186, 40, 30), (150, 100, 30)

def ledger(img, t, lt, a, paper, rows):
    """rows: [(t_appear, key, value, stamp_text, stamp_col)] — the signature 'paper ledger'."""
    q = ease(lt / .6) * a
    pap = paper.copy(); d = ImageDraw.Draw(pap)
    stamps = []
    for i, (tk, k_, v, st_txt, st_col) in enumerate(rows):
        if t < tk: continue
        y = [186, 370, 554][i]
        d.text((140, y), k_, font=fs("Italic", 46), fill=INK); d.text((385, y + 4), v, font=fs("Italic", 40), fill=INK)
        if st_txt and t > tk + .9: stamps.append((stamp(st_txt, st_col), 712, y + 32, t - tk - .9, -6 + 4 * i))
    for st, x, y, lt2, rot in stamps:
        sc = (1.5 - .5 * eio(lt2 / .25)) * .72
        s2 = st.resize((int(st.width * sc), int(st.height * sc)), Image.BICUBIC).rotate(rot, Image.BICUBIC, expand=True)
        pap.alpha_composite(s2, (int(x - s2.width / 2), int(y - s2.height / 2)))
    shadow = Image.new("RGBA", (pap.width + 80, pap.height + 80), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle([40, 50, pap.width + 40, pap.height + 50], fill=(0, 0, 0, 160))
    shadow = shadow.filter(ImageFilter.GaussianBlur(20)); shadow.alpha_composite(pap, (40, 40))
    put(img, shadow, W / 2, 790, q, 40 * (1 - q), 1., -2.2)

PERSON = Image.new("RGBA", (22, 34), (0, 0, 0, 0)); _d = ImageDraw.Draw(PERSON)
_d.ellipse([6, 0, 16, 10], fill=(232, 192, 116, 255)); _d.rounded_rectangle([3, 12, 19, 34], 7, fill=(232, 192, 116, 255))

def chart_line(img, pts, col, a, width=6, glow=True):
    if len(pts) < 2 or a <= 0: return
    if glow:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(g).line(pts, fill=col + (int(200 * a),), width=24, joint="curve")
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(o).line(pts, fill=col + (int(255 * a),), width=width, joint="curve")
    img.alpha_composite(o)

def headline(img, y, kicker, line1, line2, q, kcol=(226, 120, 100)):
    card(img, (110, y - 120, 970, y + 120), q, border=LINE)
    put(img, SMALL(kicker, kcol), W / 2, y - 70, q)
    put(img, spr(line1, fs("Bold", 58), CREAM), W / 2, y - 5, q)
    put(img, spr(line2, fs("Italic", 44), (220, 200, 170)), W / 2, y + 62, q)

def news(img, lt, a, title, sub, foot, kicker="СРОЧНО", stamp_txt="NEWSWIRE"):
    card(img, (110, 470, 970, 1140), a * ease(lt / .4), border=(200, 80, 60))
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    if int(lt * 2.5) % 2 == 0: d.rounded_rectangle([170, 520, 380, 580], 10, fill=(196, 52, 40, int(255 * a)))
    img.alpha_composite(o)
    put(img, spr(kicker, inter("Black", 34), (255, 236, 220), tr=8), 275, 550, a)
    put(img, SMALL(stamp_txt), 760, 550, a)
    rise(img, spr(title, fs("Bold", 84), CREAM), W / 2, 700, lt, .6, a=a)
    rise(img, spr(sub, fs("Italic", 66), (236, 180, 160)), W / 2, 815, lt, 1.1, a=a)
    rule(img, W / 2, 935, 300, ease((lt - 1.7) / .8) * a)
    rise(img, SMALL(foot), W / 2, 1005, lt, 1.9, a=a)

def phone(img, lt, a, clock, date, msg=None, msg_t=None, t=0., button=None, button_t=None):
    q = ease(lt / .6) * a
    ph = Image.new("RGBA", (560, 900), (0, 0, 0, 0)); d = ImageDraw.Draw(ph)
    d.rounded_rectangle([0, 0, 559, 899], 70, fill=(18, 16, 14, 255), outline=(120, 100, 70, 255), width=4)
    d.rounded_rectangle([200, 26, 360, 52], 13, fill=(6, 6, 6, 255))
    put(ph, spr(clock, inter("Light", 120), (236, 226, 204)), 280, 200)
    put(ph, spr(date, inter("Regular", 28), (180, 166, 140)), 280, 300)
    if msg and t > msg_t:
        m = ease((t - msg_t) / .4)
        d.rounded_rectangle([34, 400, 526, 640], 30, fill=(60, 52, 42, int(235 * m)))
        put(ph, spr(msg[0], inter("Medium", 24), (220, 190, 140), tr=4), 280, 440, m)
        for k_, ln in enumerate(msg[1:]): put(ph, spr(ln, inter("Medium", 32), CREAM), 280, 510 + 55 * k_, m)
    if button and t > button_t:
        m = ease((t - button_t) / .3); press = .94 if (t - button_t) % 1.4 < .2 else 1
        d.rounded_rectangle([90, 700, 470, 820], 60, fill=(button[1][0], button[1][1], button[1][2], int(255 * m)))
        put(ph, spr(button[0], inter("Black", 48), (20, 16, 10), tr=6), 280, 760, m, 0, press)
    put(img, ph, W / 2, 800, q, 60 * (1 - q))

def cta(img, lt, a, q1, q2, left, right, nxt):
    rise(img, ITAL(q1, 80), W / 2, 560, lt, 0, a=a)
    rise(img, ITAL(q2, 80), W / 2, 660, lt, .2, a=a)
    q = ease((lt - .8) / .6) * a
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.rounded_rectangle([150, 800, 520, 920], 60, outline=(226, 100, 80, int(255 * q)), width=3)
    d.rounded_rectangle([560, 800, 930, 920], 60, outline=LINE + (int(255 * q),), width=3)
    img.alpha_composite(o)
    put(img, spr(left, inter("Bold", 40), (236, 150, 130), tr=6), 335, 860, q)
    put(img, spr(right, inter("Bold", 40), (236, 210, 160), tr=6), 745, 860, q)
    rise(img, CAP("ПИШИТЕ В КОММЕНТАРИЯХ"), W / 2, 1010, lt, 1.2, a=a)
    rule(img, W / 2, 1090, 120, ease((lt - 1.6) / .8) * a)
    rise(img, spr(nxt, fs("BoldItalic", 66), gradient=GOLD_G), W / 2, 1170, lt, 2.6, a=a)

def render(here, S, SCN, stamps, tag, out, red_fn=lambda t: 0., audio=None, footer=("НЕ ИНВЕСТИЦИОННЫЙ СОВЕТ", "СОБЫТИЯ РЕАЛЬНЫ · ГЕРОЙ ВЫМЫШЛЕН")):
    T_ = Timing(os.path.join(here, "audio", "result_final.json"))
    DUR = T_.duration + 1.6; N = int(DUR * FPS)
    FR = os.environ.get("FRAMES", "/tmp/frames_" + os.path.basename(here)); os.makedirs(FR, exist_ok=True)
    bg = Backdrop(); caps = Captions(T_)
    starts = [s for s, _ in S] + [DUR]
    rng = os.environ.get("FRAME_RANGE")
    for i in (range(*map(int, rng.split(":"))) if rng else range(N)):
        t = i / FPS
        idx = max(k for k in range(len(S)) if starts[k] <= t)
        s0, name = S[idx]; s1 = starts[idx + 1]
        img = bg.get(i, t, red_fn(t))
        fi = 1 if idx == 0 else ease((t - s0) / .45)
        fo = 1 - ease((t - (s1 - .3)) / .3) if idx < len(S) - 1 else 1
        SCN[name](img, t - s0, t, fi * fo)
        caps.draw(img, t)
        st = stamps[0][1]
        for t0, v in stamps:
            if t >= t0: st = v
        hud(img, t, tag, st)
        put(img, spr(footer[0], inter("Regular", 24), (120, 108, 88), tr=6), W / 2, H - 128, 1)
        put(img, spr(footer[1], inter("Regular", 24), (120, 108, 88), tr=6), W / 2, H - 94, 1)
        z = 1 + .03 * (t - s0) / max(1, s1 - s0)
        if z > 1.001:
            cw, ch = int(W / z), int(H / z); img = img.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BICUBIC)
        img.alpha_composite(bg.frame)
        if t > DUR - .7: img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * ease((t - DUR + .7) / .7)))))
        img.convert("RGB").save(f"{FR}/{i:05d}.jpg", quality=90)
        if i % 300 == 0: print("frame", i, "/", N, flush=True)
    if not os.environ.get("SKIP_MUX"):
        mix_and_mux(f"{FR}/%05d.jpg", os.path.join(here, "audio", "voice_final.wav"), DUR, out, **(audio or {}))
    print("done", out)
