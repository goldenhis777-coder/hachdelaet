"""Flat-формат («бежевый объяснялка», как у референса): светлый тёплый фон, ведущий в разных позах внизу,
сверху иконка/предмет по теме, субтитр — одно слово чёрным над персонажем, водяной знак внизу.

Сцена: dict(t=<начало>, pose="<имя позы>", shot="full"|"close"|"left"|"right", icon=<fn(img, lt, t)> или None)
Позы: assets/poses/<имя>.png (персонаж на белом/прозрачном фоне); нет файла — берётся assets/hero.png.
"""
import math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noir import W, H, Timing, put, ease, eio, back, norm, _C
from lux import mix_audio, master_mux, X264

BG = (236, 232, 222)
INK = (24, 22, 20)
SUB_FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def cut_white(im):
    """Белый фон, связанный с краями картинки → прозрачный (внутренние белые области — лицо, кроссовки — остаются)."""
    from scipy import ndimage
    im = im.convert("RGBA"); a = np.asarray(im).astype(np.int16)
    if a[..., 3].min() < 250: return im.crop(im.getbbox())          # уже с прозрачностью
    rgb = a[..., :3]; wh = (rgb.min(-1) > 185) & ((rgb.max(-1) - rgb.min(-1)) < 40)   # белый фон + серая тень-эллипс под ногами
    lab, _ = ndimage.label(wh)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    al = np.where(np.isin(lab, list(edge)), 0, 255).astype(np.uint8)
    lab2, n2 = ndimage.label(al > 0)                      # убрать мелкий мусор от соседних фигур на листе
    if n2 > 1:
        sizes = ndimage.sum(np.ones_like(lab2), lab2, range(1, n2 + 1))
        al[np.isin(lab2, [i + 1 for i, z in enumerate(sizes) if z < sizes.max() * .03])] = 0
    al = Image.fromarray(ndimage.grey_erosion(al, size=(2, 2))).filter(ImageFilter.GaussianBlur(1.1))
    im.putalpha(al)
    return im.crop(im.getbbox())


class Cast:
    def __init__(self, root=ROOT, sub="poses"):
        self.dir = os.path.join(root, "assets", sub)
        self.default = os.path.join(root, "assets", "hero.png")
        self.src, self.cache = {}, {}

    def pose(self, name):
        if name not in self.src:
            p = os.path.join(self.dir, name + ".png")
            if not os.path.exists(p):
                alts = sorted(f for f in os.listdir(self.dir) if f.endswith(".png")) if os.path.isdir(self.dir) else []
                p = os.path.join(self.dir, alts[0]) if alts else self.default
            self.src[name] = cut_white(Image.open(p))
        return self.src[name]

    def sprite(self, name, h, flip=False):
        key = (name, int(h), flip)
        if key not in self.cache:
            s = self.pose(name)
            sp = s.resize((max(1, int(s.width * h / s.height)), int(h)), Image.LANCZOS)
            if flip: sp = sp.transpose(Image.FLIP_LEFT_RIGHT)
            self.cache[key] = sp
        return self.cache[key]


def floor_shadow(img, cx, y, w, a=1.):
    key = ("fsh", int(w))
    if key not in _C:
        o = Image.new("RGBA", (int(w * 1.4), 120), (0, 0, 0, 0))
        ImageDraw.Draw(o).ellipse([w * .2, 30, w * 1.2, 90], fill=(60, 50, 40, 110))
        _C[key] = o.filter(ImageFilter.GaussianBlur(10))
    put(img, _C[key], cx, y, a)


def word_img(text, size=70):
    key = ("fw", text, size)
    if key not in _C:
        f = ImageFont.truetype(SUB_FONT, size)
        l, t, r, b = f.getbbox(text)
        o = Image.new("RGBA", (r - l + 40, b - t + 40), (0, 0, 0, 0))
        ImageDraw.Draw(o).text((20 - l, 20 - t), text, font=f, fill=INK + (255,))
        _C[key] = o
    return _C[key]


def label(text, size=86, col=INK):
    key = ("flab", text, size, col)
    if key not in _C:
        f = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", size)
        l, t, r, b = f.getbbox(text)
        o = Image.new("RGBA", (r - l + 40, b - t + 40), (0, 0, 0, 0))
        ImageDraw.Draw(o).text((20 - l, 20 - t), text, font=f, fill=col + (255,))
        _C[key] = o
    return _C[key]


def soft_shadow(sp, blur=16, off=12, alpha=.35):
    key = ("fss", id(sp), blur, off, alpha)
    if key in _C: return _C[key]
    pad = blur * 2 + off
    o = Image.new("RGBA", (sp.width + pad * 2, sp.height + pad * 2), (0, 0, 0, 0))
    m = Image.new("L", o.size); m.paste(sp.getchannel("A"), (pad, pad + off))
    sh = Image.new("RGBA", o.size, (70, 55, 40, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha)))
    o.alpha_composite(sh); o.alpha_composite(sp, (pad, pad))
    _C[key] = o
    return o


def icon_pop(img, sp, cx, cy, lt, t0=0., sc=1., rot=0., a=1.):
    """Иконка «выпрыгивает» (как стикер) и слегка покачивается."""
    if lt < t0: return
    k = (lt - t0)
    s = sc * (back(k / .35, 2.2) if k < .35 else 1.) * (1 + .012 * math.sin(k * 2.2))
    put(img, soft_shadow(sp), cx, cy + 4 * math.sin(k * 1.7), min(1, k / .12) * a, 0, s, rot)


class OneWord:
    """Субтитр по одному слову (как у референса): слово появляется в момент произнесения."""
    def __init__(self, timing, y=860, size=70):
        self.y, self.size = y, size
        self.words = [w for w in timing.raw if norm(w["word"].strip())]

    def draw(self, img, t, x=W / 2):
        cur = None
        for i, w in enumerate(self.words):
            if w["start"] - .03 <= t:
                nxt = self.words[i + 1]["start"] if i + 1 < len(self.words) else w["end"] + .6
                if t < max(nxt, w["start"] + .12) and t < w["end"] + .7: cur = w
            else: break
        if not cur: return
        txt = re.sub(r"^[«\"(]+|[»\"),;:]+$", "", cur["word"].strip()).rstrip("—").strip()
        if not txt: return
        k = t - cur["start"]
        put(img, word_img(txt, self.size), x, self.y, min(1, (k + .03) / .06), 0, 1 + .06 * (1 - eio(k / .12)))


SHOTS = {  # (центр x, линия пола y, высота персонажа)
    "full": (W / 2, 1700, 760),
    "left": (W * .32, 1700, 720),
    "right": (W * .68, 1700, 720),
    "close": (W / 2, 2560, 1500),     # крупный план: пояс уходит за низ кадра
}


def frame(ctx, i):
    scenes, starts, cast, sub, tag, DUR, fps = ctx
    t = i / fps
    k = max(j for j in range(len(scenes)) if starts[j] <= t)
    sc = scenes[k]; lt = t - sc["t"]
    img = Image.new("RGBA", (W, H), BG + (255,))
    # персонаж
    cx, fy, h = SHOTS[sc.get("shot", "full")]
    cx += sc.get("dx", 0)
    sp = cast.sprite(sc.get("pose", "hero"), h * sc.get("hscale", 1.), sc.get("flip", False))
    bounce = 1 + .035 * (1 - eio(lt / .22)) if k else 1.               # лёгкий «пружин» на смене позы
    breath = 1 + .006 * math.sin(t * 2.0)
    floor_shadow(img, cx, min(fy, H - 20) + 10, sp.width * .8, 1 if fy < H else 0)
    put(img, sp, cx, fy - sp.height * bounce * breath / 2, 1, 0, bounce * breath)
    # иконка и надписи сцены
    if sc.get("icon"): sc["icon"](img, lt, t)
    # субтитр: над персонажем (на крупном плане — выше)
    sub.draw(img, t, sc.get("sub_x", cx if sc.get("shot") in ("left", "right") else W / 2))
    put(img, word_img(tag, 26), W / 2, H - 70, .55)
    if t > DUR - .5: img.alpha_composite(Image.new("RGBA", (W, H), BG + (int(255 * ease((t - DUR + .5) / .5)),)))
    return np.asarray(img.convert("RGB"))


def _worker(args):
    build, lo, hi, seg = args
    ctx = build()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(ctx[-1]), "-i", "-"]
                         + X264 + [seg], stdin=subprocess.PIPE)
    for i in range(lo, hi):
        p.stdin.write(frame(ctx, i).tobytes())
        if (i - lo) % 300 == 0: print(f"  [{os.path.basename(seg)}] {i - lo}/{hi - lo}", flush=True)
    p.stdin.close(); p.wait()


def render_flat(audio_home, scenes, tag, out, audio=None, fps=30, sub_y=860):
    T = Timing(os.path.join(audio_home, "audio", "result_final.json"))
    DUR = T.duration + 1.2; N = int(DUR * fps)
    starts = [s["t"] for s in scenes]

    def build():
        return (scenes, starts, Cast(), OneWord(T, sub_y), tag, DUR, fps)

    rng = os.environ.get("FRAME_RANGE")
    if rng:
        ctx = build(); FR = os.environ.get("FRAMES", "/tmp/flat_frames"); os.makedirs(FR, exist_ok=True)
        a, b, *st = map(int, rng.split(":")); st = st[0] if st else 1
        for i in range(a, min(b, N), st): Image.fromarray(frame(ctx, i)).save(f"{FR}/{i:05d}.jpg", quality=90)
        print("stills ->", FR); return
    procs = os.cpu_count() or 2
    tmp = os.path.splitext(out)[0] + "_parts"; os.makedirs(tmp, exist_ok=True)
    bounds = [N * k // procs for k in range(procs + 1)]
    jobs = [(build, bounds[k], bounds[k + 1], os.path.join(tmp, f"seg{k}.mp4")) for k in range(procs)]
    import multiprocessing as mp
    ps = [mp.get_context("fork").Process(target=_worker, args=(j,)) for j in jobs]
    for p in ps: p.start()
    for p in ps:
        p.join()
        if p.exitcode: raise SystemExit("render worker failed")
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(j[3])}'\n" for j in jobs))
    wav = os.path.join(tmp, "mix.wav")
    mix_audio(os.path.join(audio_home, "audio", "voice_final.wav"), DUR, wav, **(audio or dict(music_gain=.08)))
    master_mux(lst, wav, out)
    print("done", out)


# ======================= диалог: двое в кадре =======================
DUO = {"A": W * .28, "B": W * .72}
DUO_FLOOR, DUO_H, SOLO_H, CLOSE_H = 1660, 700, 820, 1150


class DuoWord(OneWord):
    def __init__(self, timing, y=860, size=70):
        super().__init__(timing, y, size)

    def speaker(self, t):
        cur = None
        for w in self.words:
            if w["start"] - .03 <= t: cur = w
            else: break
        return cur.get("spk", "A") if cur else "A"

    def active(self, t, spk):
        return any(w.get("spk") == spk and w["start"] <= t <= w["end"] + .05 for w in self.words)


def _put_char(img, sp, cx, fy, t, lt, k, talking, a=1.):
    bounce = 1 + .035 * (1 - eio(lt / .22)) if k else 1.
    breath = 1 + .006 * math.sin(t * 2.0 + cx)
    bob = -6 * abs(math.sin(t * 9)) if talking else 0
    if fy < H: floor_shadow(img, cx, fy + 10, sp.width * .8)
    put(img, sp, cx, fy - sp.height * bounce * breath / 2 + bob, a, 0, bounce * breath)


def duo_frame(ctx, i):
    scenes, starts, castA, castB, sub, tag, DUR, fps = ctx
    t = i / fps
    k = max(j for j in range(len(scenes)) if starts[j] <= t)
    sc = scenes[k]; lt = t - sc["t"]
    img = Image.new("RGBA", (W, H), BG + (255,))
    shot = sc.get("shot", "two"); spk = sub.speaker(t)
    if shot == "two":
        for who, cast in (("A", castA), ("B", castB)):
            sp = cast.sprite(sc[who.lower()], DUO_H, who == "B" and sc.get("flipB", True) or who == "A" and sc.get("flipA", False))
            _put_char(img, sp, DUO[who], DUO_FLOOR, t, lt, k, sub.active(t, who))
        sx = DUO[spk]
    else:
        who = shot[-1]; cast = castA if who == "A" else castB
        close = shot.startswith("close")
        h = CLOSE_H if close else SOLO_H
        sp = cast.sprite(sc[who.lower()], h, sc.get("flip", who == "B"))
        _put_char(img, sp, W / 2, (1060 + h) if close else 1700, t, lt, k, sub.active(t, who))
        sx = W / 2
    if sc.get("icon"): sc["icon"](img, lt, t)
    sub.draw(img, t, min(max(sx, 230), W - 230))
    put(img, word_img(tag, 26), W / 2, H - 70, .55)
    if t > DUR - .5: img.alpha_composite(Image.new("RGBA", (W, H), BG + (int(255 * ease((t - DUR + .5) / .5)),)))
    return np.asarray(img.convert("RGB"))


def _duo_worker(args):
    build, lo, hi, seg = args
    ctx = build()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(ctx[-1]), "-i", "-"]
                         + X264 + [seg], stdin=subprocess.PIPE)
    for i in range(lo, hi):
        p.stdin.write(duo_frame(ctx, i).tobytes())
        if (i - lo) % 300 == 0: print(f"  [{os.path.basename(seg)}] {i - lo}/{hi - lo}", flush=True)
    p.stdin.close(); p.wait()


def render_duo(audio_home, scenes, tag, out, audio=None, fps=30, sub_y=860, b_dir="poses_b"):
    T = Timing(os.path.join(audio_home, "audio", "result_final.json"))
    DUR = T.duration + 1.0; N = int(DUR * fps)
    starts = [s["t"] for s in scenes]

    def build():
        return (scenes, starts, Cast(), Cast(sub=b_dir), DuoWord(T, sub_y), tag, DUR, fps)

    rng = os.environ.get("FRAME_RANGE")
    if rng:
        ctx = build(); FR = os.environ.get("FRAMES", "/tmp/duo_frames"); os.makedirs(FR, exist_ok=True)
        a, b, *st = map(int, rng.split(":")); st = st[0] if st else 1
        for i in range(a, min(b, N), st): Image.fromarray(duo_frame(ctx, i)).save(f"{FR}/{i:05d}.jpg", quality=90)
        print("stills ->", FR); return
    procs = os.cpu_count() or 2
    tmp = os.path.splitext(out)[0] + "_parts"; os.makedirs(tmp, exist_ok=True)
    bounds = [N * k // procs for k in range(procs + 1)]
    jobs = [(build, bounds[k], bounds[k + 1], os.path.join(tmp, f"seg{k}.mp4")) for k in range(procs)]
    import multiprocessing as mp
    ps = [mp.get_context("fork").Process(target=_duo_worker, args=(j,)) for j in jobs]
    for p in ps: p.start()
    for p in ps:
        p.join()
        if p.exitcode: raise SystemExit("render worker failed")
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(j[3])}'\n" for j in jobs))
    wav = os.path.join(tmp, "mix.wav")
    mix_audio(os.path.join(audio_home, "audio", "voice_final.wav"), DUR, wav, **(audio or dict(music_gain=.07)))
    master_mux(lst, wav, out)
    print("done", out)
