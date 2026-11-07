"""Flat-формат («бежевый объяснялка», как у референса): светлый тёплый фон, ведущий в разных позах внизу,
сверху иконка/предмет по теме, субтитр — одно слово чёрным над персонажем, водяной знак внизу.

Сцена: dict(t=<начало>, pose="<имя позы>", shot="full"|"close"|"left"|"right", icon=<fn(img, lt, t)> или None)
Позы: assets/poses/<имя>.png (персонаж на белом/прозрачном фоне); нет файла — берётся assets/hero.png.
"""
import json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noir import W, H, Timing, put, ease, eio, back, norm, _C
from lux import mix_audio, master_mux, X264

BG = (235, 232, 220)            # как у референса
INK = (26, 24, 22)
SUB_FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
ROOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MONTSERRAT = os.path.join(ROOT_DIR, "assets", "fonts", "Montserrat-VF.ttf")
ICON_K = 1.3                    # иконки крупнее (у референса 400–600 px по высоте)


def mont(size, weight=600):
    key = ("mont", size, weight)
    if key not in _C:
        f = ImageFont.truetype(MONTSERRAT, size)
        names = {400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}
        f.set_variation_by_name(names.get(weight, "SemiBold"))
        _C[key] = f
    return _C[key]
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
        self.who = "B" if sub.endswith("_b") else "A"

    def pose(self, name):
        if name not in self.src:
            p = os.path.join(self.dir, name + ".png")
            if not os.path.exists(p):
                alts = sorted(f for f in os.listdir(self.dir) if f.endswith(".png")) if os.path.isdir(self.dir) else []
                p = os.path.join(self.dir, alts[0]) if alts else self.default
            self.src[name] = cut_white(Image.open(p))
        return self.src[name]

    def sprite(self, name, h, flip=False, blink=False, mouth=0):
        f = FACE.get(self.who, {}).get(name) or {}
        if not f.get("eyes"): blink = False
        if not f.get("mouth"): mouth = 0
        key = (name, int(h), flip, blink, mouth)
        if key not in self.cache:
            s = self.pose(name)
            if blink or mouth: s = face_edit(s, f, blink, mouth)
            sp = s.resize((max(1, int(s.width * h / s.height)), int(h)), Image.LANCZOS)
            if flip: sp = sp.transpose(Image.FLIP_LEFT_RIGHT)
            self.cache[key] = sp
        return self.cache[key]


FACE = json.load(open(os.path.join(ROOT_DIR, "assets", "face.json"))) if os.path.exists(
    os.path.join(ROOT_DIR, "assets", "face.json")) else {}
MOUTH_LEVELS = 4


def face_edit(src, f, blink, mouth):
    """Моргание: глаз закрашивается цветом лица, поверх — дуга века. Рот: тёмный овал поверх линии рта."""
    im = src.copy(); a = np.asarray(src)
    d = ImageDraw.Draw(im); K = 4
    def skin(cx, cy, r):
        y0, y1, x0, x1 = int(cy - r), int(cy + r), int(cx - r), int(cx + r)
        p = a[max(0, y0):y1, max(0, x0):x1].reshape(-1, 4)
        p = p[(p[:, 3] > 200) & (p[:, :3].min(1) > 200)]
        return tuple(int(v) for v in np.median(p[:, :3], 0)) + (255,) if len(p) else (250, 250, 252, 255)
    big = f.get("ex", 1.35)                                   # у A стираем вместе с контуром глаза
    if blink:
        for cx, cy, w, h in f["eyes"]:
            c = skin(cx, cy, max(w, h) * 1.1)
            ew, eh = w * big, h * (big + .1)
            d.ellipse((cx - ew / 2, cy - eh / 2, cx + ew / 2, cy + eh / 2), fill=c)
            lw = max(3, int(w * .2))
            d.arc((cx - w * .55, cy - h * .55, cx + w * .55, cy + h * .25), 20, 160, fill=(25, 25, 30, 255), width=lw)
    if mouth:
        mx, my, mw, mh = f["mouth"]; k = mouth / MOUTH_LEVELS
        c = skin(mx, my, mw * .7)
        d.ellipse((mx - mw / 2, my - mh / 2, mx + mw / 2, my + mh / 2), fill=c)  # стираем нарисованный рот
        if f.get("shape") == "smile":                              # ухмылка: открытый рот «полумесяцем»
            ow, oh = mw * (.6 + .1 * k), max(5, mw * (.1 + .32 * k))
            d.chord((mx - ow / 2, my - oh, mx + ow / 2, my + oh), 0, 180, fill=(52, 24, 30, 255), outline=(22, 20, 24, 255), width=3)
            if k > .4:
                tw, th = ow * .45, oh * .45
                d.chord((mx - tw / 2, my + oh - th * 2 - 3, mx + tw / 2, my + oh - 3), 0, 180, fill=(214, 92, 104, 255))
            return im
        ow, oh = mw * (.38 + .12 * k), max(4, mw * (.08 + .3 * k))
        d.ellipse((mx - ow / 2, my - oh / 2, mx + ow / 2, my + oh / 2), fill=(52, 24, 30, 255), outline=(22, 20, 24, 255), width=3)
        if k > .4:
            tw, th = ow * .55, oh * .4
            d.ellipse((mx - tw / 2, my + oh / 2 - th - 2, mx + tw / 2, my + oh / 2 - 2), fill=(214, 92, 104, 255))
    return im


def blink_on(who, t):
    per, off = (3.9, .7) if who == "A" else (4.6, 2.3)
    ph = (t + off) % per
    return ph < .13 or (int((t + off) / per) % 3 == 2 and .3 < ph < .42)   # иногда двойное моргание


def floor_shadow(img, cx, y, w, a=1.):
    key = ("fsh", int(w))
    if key not in _C:
        o = Image.new("RGBA", (int(w * 1.4), 120), (0, 0, 0, 0))     # ровный светло-серый эллипс, как у референса
        ImageDraw.Draw(o).ellipse([w * .22, 38, w * 1.18, 82], fill=(196, 196, 200, 255))
        _C[key] = o.filter(ImageFilter.GaussianBlur(1.5))
    put(img, _C[key], cx, y, a)


def word_img(text, size=86):
    """Слово субтитра (Montserrat SemiBold). Картинка выровнена так, что базовая линия — ровно посередине по высоте."""
    key = ("fw", text, size)
    if key not in _C:
        f = mont(size, 600)
        asc, desc = f.getmetrics(); w = int(f.getlength(text)) + 40
        o = Image.new("RGBA", (w, 2 * asc + 20), (0, 0, 0, 0))
        ImageDraw.Draw(o).text((20, 10 + asc), text, font=f, fill=((255, 255, 255) if BG_STYLE == "night" else INK) + (255,), anchor="ls")
        _C[key] = o
    return _C[key]


def label(text, size=86, col=INK):
    key = ("flab", text, size, col)
    if key not in _C:
        f = mont(size, 800)
        l, t, r, b = f.getbbox(text)
        o = Image.new("RGBA", (r - l + 40, b - t + 40), (0, 0, 0, 0))
        ImageDraw.Draw(o).text((20 - l, 20 - t), text, font=f, fill=col + (255,))
        o.info["label"] = True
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


def sticker(sp, border=14):
    """Иконка-наклейка как у референса: толстая белая обводка по контуру + мягкая тень."""
    key = ("stk", id(sp), border)
    if key in _C: return _C[key]
    pad = border + 4
    a = Image.new("L", (sp.width + pad * 2, sp.height + pad * 2)); a.paste(sp.getchannel("A"), (pad, pad))
    a = a.point(lambda v: 255 if v > 40 else 0)
    grown = a.filter(ImageFilter.MaxFilter(border * 2 + 1)).filter(ImageFilter.GaussianBlur(1.2))
    o = Image.new("RGBA", a.size, (255, 255, 255, 0)); o.putalpha(grown)
    edge = Image.new("RGBA", a.size, (210, 205, 195, 0)); edge.putalpha(grown.point(lambda v: int(v * .9)))
    out = Image.new("RGBA", a.size, (0, 0, 0, 0))
    out.alpha_composite(edge, (0, 2)); out.alpha_composite(o); out.alpha_composite(sp, (pad, pad))
    out.info["sticker"] = True
    _C[key] = out
    return out


STICKERS = True
BG_STYLE = os.environ.get("BG_STYLE", "sky")


def bg_image(style=None):
    """Фон кадра. Варианты: beige (как у референса), paper, peach, notebook, sky, mint, studio, night."""
    style = style or BG_STYLE
    key = ("bg", style)
    if key in _C: return _C[key].copy()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    def grad(top, bot):
        k = (yy / H)[..., None]
        return np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k
    rng = np.random.default_rng(4)
    if style == "paper":
        a = np.ones((H, W, 3), np.float32) * np.array(BG, np.float32)
        a += rng.normal(0, 3.2, (H, W, 1)); vig = 1 - .10 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2)[..., None] * 4
        a *= vig
    elif style == "peach":
        a = grad((252, 236, 214), (246, 206, 184))
    elif style == "notebook":
        a = np.ones((H, W, 3), np.float32) * np.array((246, 244, 236), np.float32)
        g = ((xx % 54) < 2) | ((yy % 54) < 2); a[g] = (214, 222, 232)
        a[(xx > 96) & (xx < 100)] = (236, 170, 170)
    elif style == "sky":
        a = grad((214, 234, 250), (246, 240, 228))
    elif style == "mint":
        a = grad((222, 240, 226), (200, 228, 208))
    elif style == "studio":
        a = grad((236, 228, 214), (222, 212, 196)); fl = yy > 1560
        a[fl] = grad((206, 192, 172), (190, 174, 152))[fl]
        a[(yy > 1556) & (yy < 1562)] = (180, 166, 146)
    elif style == "night":
        a = grad((30, 36, 60), (16, 18, 30))
        spot = np.exp(-(((xx - W / 2) / 520) ** 2 + ((yy - 1250) / 700) ** 2))[..., None]
        a += spot * np.array((70, 64, 50), np.float32)
    else:
        a = np.ones((H, W, 3), np.float32) * np.array(BG, np.float32)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    if style == "mint":   # еле заметные значки $
        d = ImageDraw.Draw(im); f = mont(90, 800)
        for yy0 in range(40, H, 220):
            for xx0 in range((yy0 // 220) % 2 * 110 - 60, W, 220): d.text((xx0, yy0), "$", font=f, fill=(186, 214, 192, 255))
    _C[key] = im
    return im.copy()


def icon_pop(img, sp, cx, cy, lt, t0=0., sc=1., rot=0., a=1.):
    """Иконка «выпрыгивает» (как стикер) и слегка покачивается."""
    if lt < t0: return
    k = (lt - t0)
    if not sp.info.get("label"):
        sc *= ICON_K
        sc = min(sc, 520 / sp.height, 900 / sp.width)       # иконка не выше 520 и не шире 900 px — не залезает на край и субтитры
    else:
        sc = min(sc, 960 / sp.width)                         # длинная надпись — не шире кадра
    s = sc * (back(k / .35, 2.2) if k < .35 else 1.) * (1 + .012 * math.sin(k * 2.2))
    if STICKERS and not sp.info.get("label"): sp = sticker(sp, max(8, int(12 / max(sc, .3))))
    put(img, soft_shadow(sp), cx, cy + 4 * math.sin(k * 1.7), min(1, k / .12) * a, 0, s, rot)


class OneWord:
    """Субтитр по одному слову (как у референса): слово появляется в момент произнесения."""
    def __init__(self, timing, y=880, size=86):
        self.y, self.size = y, size
        self.words = [w for w in timing.raw if norm(w["word"].strip())]

    def draw(self, img, t, x=W / 2, y=None):
        cur = None
        for i, w in enumerate(self.words):
            if w["start"] - .03 <= t:
                nxt = self.words[i + 1]["start"] if i + 1 < len(self.words) else w["end"] + .6
                if t < max(nxt, w["start"] + .12) and t < w["end"] + .7: cur = w
            else: break
        if not cur: return
        txt = re.sub(r"^[«\"(]+|[»\"),;:.…]+$", "", cur["word"].strip()).rstrip("—").strip()
        if not txt: return
        k = t - cur["start"]
        sp = word_img(txt, self.size)
        x = min(max(x, sp.width / 2 + 40), W - sp.width / 2 - 40)        # не вылезать за край кадра
        put(img, sp, x, self.y if y is None else y, min(1, (k + .03) / .06), 0, 1 + .04 * (1 - eio(k / .12)))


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
try:
    FACING = json.load(open(os.path.join(ROOT_DIR, "assets", "facing.json")))
except Exception:
    FACING = {"A": {}, "B": {}}


def face_flip(who, pose):
    """Зеркалить ли позу, чтобы персонаж смотрел на собеседника (A слева → вправо, B справа → влево)."""
    v = FACING.get(who, {}).get(pose)
    return v["flip"] if v else (who == "B")


ALT = {"A": {"crossed": "crossed_b", "crossed_b": "crossed", "think": "think_b", "think_b": "think"},
       "B": {"think": "think_2", "think_2": "think"}}


def alt_pose(who, pose, cast):
    """Вторая версия той же позы (для смены жеста на новом предложении)."""
    a = ALT[who].get(pose)
    if not a:
        a = pose[:-2] if pose.endswith("_2") else pose + "_2"
    return a if os.path.exists(os.path.join(cast.dir, a + ".png")) else pose
DUO = {"A": W * .27, "B": W * .745}               # замеры кадра референса
DUO_FLOOR, DUO_H, SOLO_H, CLOSE_H = 1668, 715, 820, 1150
SUB_Y, SUB_Y_CLOSE, CLOSE_TOP = 880, 783, 830
SOLO_FLOOR, SOLO_H2, SUB_Y_SOLO = 1745, 915, 760     # одиночный план в начале (как у референса: вопрос, затем ответ)


class DuoWord(OneWord):
    def __init__(self, timing, y=880, size=86):
        super().__init__(timing, y, size)

    def speaker(self, t):
        cur = None
        for w in self.words:
            if w["start"] - .03 <= t: cur = w
            else: break
        return cur.get("spk", "A") if cur else "A"

    def active(self, t, spk):
        return any(w.get("spk") == spk and w["start"] <= t <= w["end"] + .05 for w in self.words)

    def word_kick(self, t, spk):
        """Сколько секунд прошло с начала текущего слова говорящего (для «пульса» речи); None — молчит."""
        for w in self.words:
            if w.get("spk") == spk and w["start"] <= t <= w["end"] + .05: return t - w["start"]
        return None

    def mouth(self, t, spk):
        for w in self.words:
            if w.get("spk") == spk and w["start"] <= t <= w["end"]:
                n = max(1, len(re.findall(r"[аеёиоуыэюяaeiouy]", w["word"].lower())))
                u = (t - w["start"]) / max(.05, w["end"] - w["start"])
                v = abs(math.sin(math.pi * n * u))
                return int(round(v * MOUTH_LEVELS))
        return 0

    def sentence(self, t):
        """Номер предложения внутри текущей реплики (меняем жест на каждом новом предложении)."""
        cur, n, line = None, 0, None
        for w in self.words:
            if w["start"] - .03 > t: break
            if w.get("line") != line: line, n = w.get("line"), 0
            elif cur is not None and re.search(r"[.!?…]$", cur["word"].strip()): n += 1
            cur = w
        return n


def _put_char(img, sp, cx, fy, t, lt, k, talking, a=1., kick=None, lean=0.):
    """Спокойно, как у референса: персонаж стоит, еле заметно дышит; при смене позы — мягкое появление.
    Никаких подёргиваний и наклонов."""
    bounce = 1 + .012 * (1 - eio(min(1., lt / .3))) if k else 1.
    breath = 1 + .004 * math.sin(t * 1.6 + cx * .01)
    if fy < H: floor_shadow(img, cx, fy + 10, sp.width * .8)
    sc = bounce * breath
    put(img, sp, cx, fy - sp.height * sc / 2, a, 0, sc, 0)


XFADE = .18   # плавное перетекание одной позы в другую (вместо резкой смены картинки)


def _cast_layout(ctx, t):
    """Кто в кадре и в какой позе в момент t: shot, [(who, cast, pose, flip, h, cx, fy)]."""
    scenes, starts, castA, castB, sub = ctx[:5]
    k = max(j for j in range(len(scenes)) if starts[j] <= t)
    sc = scenes[k]; shot = sc.get("shot", "two"); spk = sub.speaker(t); sent = sub.sentence(t)
    def pose_of(who, cast):
        p = sc[who.lower()]
        return alt_pose(who, p, cast) if (who == spk and sent % 2 == 1) else p
    out = []
    if shot == "two":
        for who, cast in (("A", castA), ("B", castB)):
            p = pose_of(who, cast); out.append((who, cast, p, face_flip(who, p), DUO_H, DUO[who], DUO_FLOOR))
    else:
        who = shot[-1]; cast = castA if who == "A" else castB; close = shot.startswith("close")
        h = CLOSE_H if close else SOLO_H2; p = pose_of(who, cast)
        out.append((who, cast, p, face_flip(who, p), h, W / 2, (CLOSE_TOP + h) if close else SOLO_FLOOR))
    return k, sc, shot, spk, out


def _blend_sprites(old, new, a):
    """Перетекание двух поз: обе выравниваются по низу и центру, смешиваются в premultiplied-альфе
    (общие части — туловище, ноги — остаются непрозрачными, двигается только то, что меняется)."""
    w, h = max(old.width, new.width), max(old.height, new.height)
    def lay(sp):
        c = np.zeros((h, w, 4), np.float32)
        x0, y0 = (w - sp.width) // 2, h - sp.height
        c[y0:y0 + sp.height, x0:x0 + sp.width] = np.asarray(sp, np.float32) / 255.
        c[..., :3] *= c[..., 3:]
        return c
    m = lay(old) * (1 - a) + lay(new) * a
    al = m[..., 3:]; rgb = np.where(al > 1e-4, m[..., :3] / np.maximum(al, 1e-4), 0)
    return Image.fromarray((np.concatenate([rgb, al], -1) * 255 + .5).clip(0, 255).astype(np.uint8), "RGBA")


def duo_frame(ctx, i):
    scenes, starts, castA, castB, sub, tag, DUR, fps = ctx
    t = i / fps
    k, sc, shot, spk, chars = _cast_layout(ctx, t)
    lt = t - sc["t"]
    img = bg_image()
    # момент последней смены позы (в пределах XFADE) — для перетекания; при смене плана (камеры) — обычная склейка
    prev = None
    for n in range(1, int(XFADE * fps) + 1):
        tp = t - n / fps
        if tp < 0: break
        _, _, shot_p, _, chars_p = _cast_layout(ctx, tp)
        if shot_p != shot: break
        if [(c[2], c[3]) for c in chars_p] != [(c[2], c[3]) for c in chars]:
            prev = (n / fps, chars_p); break
    for j, (who, cast, p, fl, h, cx, fy) in enumerate(chars):
        bl, mo = blink_on(who, t), sub.mouth(t, who)
        sp = cast.sprite(p, h, fl, bl, mo)
        if prev:
            d, cp = prev; ow = cp[j]
            if (ow[2], ow[3]) != (p, fl):
                a = eio(min(1., (d - .5 / fps) / XFADE))
                sp = _blend_sprites(cast.sprite(ow[2], h, ow[3], bl, 0), sp, a)
        _put_char(img, sp, cx, fy, t, lt, k, sub.active(t, who), kick=sub.word_kick(t, who), lean=(-1 if who == "A" else 1))
    sx = DUO[spk] if shot == "two" else W / 2
    if sc.get("icon"): sc["icon"](img, lt, t)
    sub.draw(img, t, sx, SUB_Y_CLOSE if shot.startswith("close") else (SUB_Y_SOLO if shot in ("A", "B") else SUB_Y))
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


def render_duo(audio_home, scenes, tag, out, audio=None, fps=30, sub_y=880, b_dir="poses_b"):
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
