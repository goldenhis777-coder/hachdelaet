"""Проба 3D-объектов в монтаже: Veo-персонаж на хромакее, настоящее 3D из Blender, объекты Nano Banana с анимацией,
бесплатный набор 3dicons. Каждая сцена подписана источником (для выбора владельцем).
    python3 pipeline/mk/fx_demo.py <out.mp4> [название_канала]"""
import os, sys, math, glob, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fx"))
import brand_mock as B, brand_anim as A
from brand_mock import W, H, F, INK, YEL, RED, GRN, GREY, ease_back, ease_out
from brand_anim import ease_in, over, tl, FPS

WHITE = (255, 255, 255)
FX = "assets/fx"
WORK = os.environ.get("FX_WORK", "/home/claude/w_mk/fx")       # вырезанные кадры Veo (большие, в git не кладём)


# ---------- спрайты ----------
class Seq:
    """Последовательность кадров RGBA (Blender/Veo); общий кроп по всем кадрам; кэш масштабированных кадров."""
    def __init__(self, folder, height, fps=24, loop=True, crop=True, gamma=1.0):
        self.paths = sorted(glob.glob(os.path.join(folder, "f_*.png"))); self.h = height; self.fps = fps; self.loop = loop; self.cache = {}
        self.gamma = gamma
        self.box = None
        if crop:
            acc = None
            for p in self.paths[:: max(1, len(self.paths) // 24)]:
                a = np.asarray(Image.open(p))[..., 3] > 8; acc = a if acc is None else acc | a
            ys, xs = np.where(acc); pad = 12
            self.box = (max(0, xs.min() - pad), max(0, ys.min() - pad), min(acc.shape[1], xs.max() + pad), min(acc.shape[0], ys.max() + pad))

    def frame(self, t):
        i = int(t * self.fps); n = len(self.paths)
        i = i % n if self.loop else min(max(i, 0), n - 1)
        if i not in self.cache:
            im = Image.open(self.paths[i]).convert("RGBA")
            if self.box: im = im.crop(self.box)
            if self.gamma != 1.0:                                    # цвет поглубже (рендер Blender светлее, чем нужно)
                a = np.asarray(im).astype(np.float32); a[..., :3] = 255 * (a[..., :3] / 255) ** self.gamma; im = Image.fromarray(a.astype(np.uint8))
            self.cache[i] = im.resize((int(im.width * self.h / im.height), self.h), Image.LANCZOS)
        return self.cache[i]


def still(path, height):
    im = Image.open(path).convert("RGBA")
    if im.getextrema()[3][0] == 255:                         # без прозрачности → хромакей
        from chroma import auto_key, trim
        im = Image.fromarray(trim(auto_key(np.asarray(im.convert("RGB")))))
    else:
        a = np.asarray(im); ys, xs = np.where(a[..., 3] > 8); im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    return im.resize((int(im.width * height / im.height), height), Image.LANCZOS)


def glint(spr, u):
    """Блик пробегает по объекту по диагонали (u 0→1)."""
    if u <= 0 or u >= 1: return spr
    a = np.asarray(spr).astype(np.float32); h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]; c = -0.3 * w + u * 1.6 * (w + 0.5 * h)
    band = np.exp(-(((xx + 0.5 * yy) - c) / (0.07 * w)) ** 2) * 0.55 * (a[..., 3] / 255)
    a[..., :3] = a[..., :3] + (255 - a[..., :3]) * band[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def pop_pose(t, t0, t_out=None, amp=10, rot0=-14):
    """Выпрыгнул с отскоком → «дышит» (плавает, чуть качается) → исчез."""
    u = (t - t0) / 0.5
    if u <= 0: return None
    w = t - t0; s = 0.15 + 0.85 * ease_back(u)
    rot = rot0 * (1 - ease_out(u)) + 2.5 * math.sin(2 * math.pi * 0.35 * w)
    dy = -amp * math.sin(2 * math.pi * 0.45 * w) * min(1, w / 0.6)
    if t_out is not None and t > t_out: s *= 1 - ease_in((t - t_out) / 0.3)
    return (s, rot, dy) if s > 0.01 else None


def draw_obj(im, spr, cx, cy, pose, shadow_y=None, gl=None):
    if pose is None: return
    s, rot, dy = pose
    o = spr if gl is None else glint(spr, gl)
    o = o.resize((max(1, int(o.width * s)), max(1, int(o.height * s))), Image.LANCZOS)
    if abs(rot) > 0.2: o = o.rotate(rot, resample=Image.BICUBIC, expand=True)
    if shadow_y is not None:                                   # мягкая тень на светлом фоне
        sw = int(spr.width * 0.62 * s * (1 + dy / 300)); sh = max(6, int(sw * 0.16))
        sl = Image.new("RGBA", (sw + 80, sh + 80), (0, 0, 0, 0)); ImageDraw.Draw(sl).ellipse((40, 40, 40 + sw, 40 + sh), fill=(0, 0, 0, 70))
        over(im, sl.filter(ImageFilter.GaussianBlur(14)), cx - sl.width / 2, shadow_y - sl.height / 2)
    over(im, o, cx - o.width / 2, cy - o.height / 2 + dy)


def label(im, text, bottom=False):
    f = F(30, 800); d = ImageDraw.Draw(im); tw = d.textlength(text, font=f)
    pill = Image.new("RGBA", (int(tw) + 44, 58), (0, 0, 0, 0)); ImageDraw.Draw(pill).rounded_rectangle((0, 0, pill.width - 1, 57), 14, fill=(20, 20, 24, 200))
    ImageDraw.Draw(pill).text((22, 29), text, font=f, fill=WHITE, anchor="lm"); over(im, pill, 40, H - 96 if bottom else 36)


# ---------- сцены с ведущим ----------
def host_scene(clip, seg, T, draw, behind=True, push=0.03):
    frs = A.clip_frames(clip, 0.3, T + 0.2)
    for k in range(int(T * FPS)):
        t = k / FPS; host = A.host_frame(frs[min(len(frs) - 1, int(t * 24))], push=push * t / T)
        im = Image.fromarray(host).convert("RGBA")
        m = seg(host) if behind else None
        draw(im, t, "back")
        if m is not None: A.with_fg(im, host, m)
        draw(im, t, "front"); B.tg(im); yield im


def s_bear_veo(seg, clip, bear, T=4.6):
    def draw(im, t, layer):
        if layer == "back":
            u = (t - 0.3) / 0.6
            if u > 0:
                fr = bear.frame(t - 0.3); dy = 520 * (1 - ease_back(u)) + 700 * ease_in((t - (T - 0.45)) / 0.4)
                over(im, fr, 360 - fr.width / 2, 1080 - fr.height + 40 + dy)
        else:
            B.kinetic_line(t - 0.7, [("МЕДВЕЖИЙ", WHITE, 0.0), ("РЫНОК", YEL, 0.35)], base=im, tag=False)
            label(im, "Veo: живой 3D-персонаж на хромакее")
    yield from host_scene(clip, seg, T, draw)


def s_bull_veo(seg, clip, bull, T=4.4):
    def draw(im, t, layer):
        if layer == "back":
            u = (t - 0.3) / 0.6
            if u > 0:
                fr = bull.frame(t - 0.3); dy = 520 * (1 - ease_back(u)) + 700 * ease_in((t - (T - 0.45)) / 0.4)
                over(im, fr, 380 - fr.width / 2, 1080 - fr.height + 10 + dy)
        else:
            B.kinetic_line(t - 0.7, [("БЫКИ", WHITE, 0.0), ("ВЕРНУТСЯ?", YEL, 0.35)], base=im, tag=False)
            label(im, "Veo: живой 3D-персонаж на хромакее")
    yield from host_scene(clip, seg, T, draw)


def s_coin_blender(seg, clip, coin, T=4.2):
    def draw(im, t, layer):
        if layer == "front":
            p = pop_pose(t, 0.35, T - 0.4, amp=14, rot0=0)
            if p: draw_obj(im, coin.frame(t * 0.8), 1530, 430, p)
            B.kinetic_line(t - 0.6, [("БИТКОИН", WHITE, 0.0), ("$60 200", YEL, 0.35)], base=im, tag=False)
            label(im, "Blender: настоящее 3D, монета крутится")
    yield from host_scene(clip, seg, T, draw, behind=False)


# ---------- белые экраны ----------
def s_crash_blender(name, crash, T=4.4):
    bg = B.background(name); cs, pad = A.card_sprite(560, 420)
    for k in range(int(T * FPS)):
        t = k / FPS; im = bg.copy()
        B.put(im, tl("ОТ РЕКОРДА — МИНУС ПОЛОВИНА", 64, INK), W / 2, 110, alpha=min(1, t * 4), dy=-40 * (1 - ease_out(t / 0.4)))
        u = (t - 0.2) / 0.45
        if u > 0:
            y = 330 + 140 * (1 - ease_back(u)); over(im, cs, 170 - pad, y - pad); d = ImageDraw.Draw(im)
            d.text((450, y + 90), "BTC от рекорда", font=F(40, 700), fill=GREY, anchor="mm")
            v = -56 * ease_out((t - 0.5) / 1.3); d.text((450, y + 250), f"−{abs(v):.0f}%", font=F(170, 900), fill=RED, anchor="mm")
        if t > 0.45:
            fr = crash.frame(t - 0.45); fy = -8 * math.sin(2 * math.pi * 0.4 * max(0, t - 2)) if t > 2 else 0
            over(im, fr, 1300 - fr.width / 2, 560 - fr.height / 2 + fy)
        label(im, "Blender: 3D-линия обвала рисуется сама", bottom=True); yield im


def s_cards_nb(name, objs, T=4.8):
    bg = B.background(name); cs, pad = A.card_sprite(480, 560)
    for k in range(int(T * FPS)):
        t = k / FPS; im = bg.copy()
        B.put(im, tl("КТО ПРОДАЁТ БИТКОИН", 72, INK), W / 2, 110, alpha=min(1, t * 4), dy=-40 * (1 - ease_out(t / 0.4)))
        for i, (spr, cap) in enumerate(objs):
            t0 = 0.2 + i * 0.25; u = (t - t0) / 0.45
            if u <= 0: continue
            x = 190 + i * 530; y = 300 + 160 * (1 - ease_back(u)); over(im, cs, x - pad, y - pad)
            d = ImageDraw.Draw(im); d.text((x + 240, y + 470), cap, font=F(52, 900), fill=INK, anchor="mm")
            p = pop_pose(t, t0 + 0.3, amp=8)
            draw_obj(im, spr, x + 240, y + 210, p, gl=(t - t0 - 0.9) / 0.6)
        label(im, "Nano Banana: картинка + анимация (выпрыгнул, дышит, блик)", bottom=True); yield im


def s_versus_nb(name, bull, bear, T=4.0):
    bg = B.background(name)
    for k in range(int(T * FPS)):
        t = k / FPS; im = bg.copy()
        B.put(im, tl("БЫКИ ПРОТИВ МЕДВЕДЕЙ", 72, INK), W / 2, 110, alpha=min(1, t * 4), dy=-40 * (1 - ease_out(t / 0.4)))
        draw_obj(im, bull, 540, 600, pop_pose(t, 0.3, amp=12, rot0=-18), shadow_y=885, gl=(t - 1.1) / 0.6)
        draw_obj(im, bear, 1390, 600, pop_pose(t, 0.55, amp=12, rot0=18), shadow_y=885, gl=(t - 1.35) / 0.6)
        u = (t - 0.9) / 0.35
        if u > 0: B.put(im, tl("VS", 150, RED), W / 2, 600, scale=0.5 + 0.5 * ease_back(u), alpha=min(1, u * 3))
        label(im, "Nano Banana: персонажи картинкой + анимация", bottom=True); yield im


def s_rules_3dicons(name, icons, T=4.8):
    bg = B.background(name); cs, pad = A.card_sprite(1320, 800)
    rows = [("lock", "Не берут плечо"), ("clock", "Не заходят всей суммой в один день"), ("wallet", "Только деньги, которые не нужны годами"),
            ("shield", "Помнят про риск биржи")]
    for k in range(int(T * FPS)):
        t = k / FPS; im = bg.copy(); u = t / 0.45
        over(im, cs, 300 - pad, 150 + 120 * (1 - ease_back(u)) - pad); d = ImageDraw.Draw(im)
        y0 = 150 + 120 * (1 - ease_back(u))
        d.text((380, y0 + 95), "Как действуют те, кто пережил не один обвал", font=F(46, 900), fill=INK, anchor="lm")
        for i, (ic, txt) in enumerate(rows):
            t0 = 0.5 + i * 0.4; y = y0 + 250 + i * 150
            p = pop_pose(t, t0, amp=5, rot0=-20)
            if p: draw_obj(im, icons[ic], 450, y, p, gl=(t - t0 - 0.5) / 0.6)
            v = (t - t0 - 0.15) / 0.35
            if v > 0: B.put(im, tl(txt, 46, INK), 560 + tl(txt, 46, INK).width / 2 - 60, y, alpha=min(1, v * 2.5), dy=0)
        label(im, "3dicons: бесплатный набор (CC0) + анимация", bottom=True); yield im


def main(out, name="РЫНКИ"):
    hc = "samples/royal/markets_01_host"; S = {}
    S["bear_veo"] = Seq(f"{WORK}/veo_bear", 640, fps=24) if glob.glob(f"{WORK}/veo_bear/f_*.png") else None
    S["bull_veo"] = Seq(f"{WORK}/veo_bull", 560, fps=24) if glob.glob(f"{WORK}/veo_bull/f_*.png") else None
    coin = Seq("samples/blender/coin_btc", 330, fps=24); crash = Seq("samples/blender/crash", 470, fps=24, loop=False, gamma=1.8)
    nb = {k: still(glob.glob(f"samples/royal/fx_objects/{k}.*")[0], h) for k, h in (("whale", 220), ("moneybag", 290), ("piggy", 240), ("bull", 500), ("bear2", 560))}
    ic = {k: still(glob.glob(f"{FX}/3dicons/{k}_color.*")[0], 120) for k in ("lock", "clock", "wallet", "shield")}
    seg = A.Seg()
    parts = []
    if S["bear_veo"]: parts.append(s_bear_veo(seg, f"{hc}/h04.mp4", S["bear_veo"]))
    parts.append(s_coin_blender(seg, f"{hc}/h12.mp4", coin))
    parts.append(s_crash_blender(name, crash))
    parts.append(s_cards_nb(name, [(nb["whale"], "КИТЫ"), (nb["moneybag"], "ФОНДЫ"), (nb["piggy"], "НОВИЧКИ")]))
    parts.append(s_versus_nb(name, nb["bull"], nb["bear2"]))
    parts.append(s_rules_3dicons(name, ic))
    if S["bull_veo"]: parts.append(s_bull_veo(seg, f"{hc}/h22.mp4", S["bull_veo"]))
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = 0
    for gen in parts:
        seg.prev = None; s0 = n
        for im in gen: enc.stdin.write(im.convert("RGB").tobytes()); n += 1
        print(f"{s0 / FPS:5.1f}s ok", flush=True)
    seg.close(); enc.stdin.close(); enc.wait()


if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:3]))
