"""Lux v2 for «Истории денег»: CapCut-Pro style captions, camera layer with drift, punchy
transitions with light leaks + whooshes, bloom/grade/film grain, high-quality parallel encode.
Builds on noir.py / episode.py; older episodes keep using episode.render() untouched.

Episode usage:
    from lux import *
    render2(HERE, S, SCN, STAMPS, "ИСТОРИИ ДЕНЕГ  ·  №8", OUT, emph=[("phrase", "gold"|"red"), ...],
            audio=dict(booms=[...], pings=[...]))
"""
import math, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noir import *  # noqa
from noir import _C
from episode import *  # noqa

# ======================= CapCut-Pro style captions =======================
CAP_FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
WHITE = (252, 247, 236)
STROKE = (14, 9, 5)
BOX_GOLD = ((255, 226, 150), (222, 156, 56))
BOX_RED = ((236, 86, 64), (176, 34, 24))
TXT_DARK = (24, 15, 6)


def _grad_fill(w, h, top, bot):
    return grad((w, h), top, bot)


def word_sprite(text, size, style):
    """style: plain | gold | red | box_gold | box_red. Returns RGBA sprite centred on the glyphs."""
    key = ("cw", text, size, style)
    if key in _C: return _C[key]
    f = ImageFont.truetype(CAP_FONT, size)
    sw = max(5, size // 11)                       # thick outline like CapCut "Pro" presets
    l, t, r, b = f.getbbox(text, stroke_width=sw)
    pad = 40 + sw
    w, h = r - l + pad * 2, b - t + pad * 2
    org = (pad - l, pad - t)
    fill_m = Image.new("L", (w, h)); ImageDraw.Draw(fill_m).text(org, text, font=f, fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    boxed = style.startswith("box")
    if boxed:
        # rounded highlight box behind the active word (no stroke on text, dark ink)
        bx = Image.new("L", (w, h)); bd = ImageDraw.Draw(bx)
        gl, gt, gr, gb = f.getbbox(text)
        ex, ey = int(size * .16), int(size * .12)
        box = [org[0] + gl - ex, org[1] + gt - ey, org[0] + gr + ex, org[1] + gb + ey]
        bd.rounded_rectangle(box, radius=int(size * .24), fill=255)
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sh.putalpha(bx.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .7)))
        out.alpha_composite(sh, (0, 10))
        cols = BOX_GOLD if style == "box_gold" else BOX_RED
        glow = Image.new("RGBA", (w, h), cols[1] + (0,)); glow.putalpha(bx.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * .55)))
        out.alpha_composite(glow)
        bf = _grad_fill(w, h, *cols); bf.putalpha(bx); out.alpha_composite(bf)
        ink = TXT_DARK if style == "box_gold" else WHITE
        tf = Image.new("RGBA", (w, h), ink + (255,)); tf.putalpha(fill_m); out.alpha_composite(tf)
    else:
        st_m = Image.new("L", (w, h)); ImageDraw.Draw(st_m).text(org, text, font=f, fill=255, stroke_width=sw, stroke_fill=255)
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sh.putalpha(st_m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .8)))
        out.alpha_composite(sh, (0, 9))
        if style in ("gold", "red"):
            gc = (210, 150, 50) if style == "gold" else (200, 50, 30)
            g = Image.new("RGBA", (w, h), gc + (0,)); g.putalpha(fill_m.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .6)))
            out.alpha_composite(g)
        so = Image.new("RGBA", (w, h), STROKE + (255,)); so.putalpha(st_m); out.alpha_composite(so)
        if style == "gold": ff = _grad_fill(w, h, (255, 236, 170), (226, 158, 50))
        elif style == "red": ff = _grad_fill(w, h, (255, 120, 96), (214, 44, 30))
        else: ff = _grad_fill(w, h, (255, 252, 244), (236, 226, 206))
        ff.putalpha(fill_m); out.alpha_composite(ff)
    out.info["pad"] = pad
    _C[key] = out
    return out


def _wnorm(s): return norm(s)


class ProCaptions:
    """Word-by-word reveal, pop-in with overshoot, highlight box on the spoken word,
    colour emphasis on key words. Groups of <=3 words, <=2 lines, kept inside Shorts safe zone."""

    def __init__(self, timing, emph=(), y=1300, size=88, max_words=4, max_chars=26, max_w=840):
        self.y, self.size, self.max_w = y, size, max_w
        words = []
        for w in timing.raw:
            txt = w["word"].strip()
            if not txt: continue
            if txt in ("—", "–", "-"):
                if words: words[-1]["brk"] = True  # dash = pause: a natural caption break
                continue
            words.append(dict(w, word=txt))
        self.words = words
        # emphasis: mark word indices covered by each phrase occurrence
        nw = [_wnorm(w["word"]) for w in words]
        self.style = ["plain"] * len(words)
        for phrase, st in emph:
            p = [_wnorm(x) for x in phrase.split() if _wnorm(x)]
            hit = False
            for i in range(len(nw) - len(p) + 1):
                if nw[i:i + len(p)] == p:
                    for k in range(i, i + len(p)): self.style[k] = st
                    hit = True
            if not hit: raise KeyError(f"emphasis phrase not found: {phrase!r}")
        # grouping: DP per sentence -> 1..3 words, <=max_chars; avoid ending on a function word
        # and avoid splitting number phrases ("две тысячи второго")
        self.groups = []
        sent = []
        for i, w in enumerate(words):
            sent.append(i)
            if re.search(r"[.!?:;…,»]$", w["word"]) or w.get("brk") or i == len(words) - 1:
                self.groups += self._split(sent, words, max_words, max_chars); sent = []
        self.spans = []
        for gi, g in enumerate(self.groups):
            s = words[g[0]]["start"]; e = words[g[-1]]["end"]
            nxt = words[self.groups[gi + 1][0]]["start"] if gi + 1 < len(self.groups) else e + .8
            self.spans.append((s - .06, min(nxt - .06, e + .7)))
        self._layout = {}

    FUNC = set("и в во из за у с со к ко о об не но а что то же на по от до бы ли".split())
    NUM = set(("ноль один одна две два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать "
               "четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать двадцать тридцать сорок пятьдесят "
               "шестьдесят семьдесят восемьдесят девяносто сто двести триста четыреста пятьсот шестьсот семьсот восемьсот "
               "девятьсот тысяча тысячи тысяч миллион миллиона миллионов миллиард миллиарда миллиардов полтора полторы "
               "второго третьего седьмого четырехсот четырёхсот").split())

    def _split(self, idx, words, max_words, max_chars):
        nw = [_wnorm(words[k]["word"]) for k in idx]; n = len(idx)
        best = [0.] + [1e9] * n; prev = [0] * (n + 1)
        for j in range(1, n + 1):
            for i in range(max(0, j - max_words), j):
                chars = sum(len(nw[k]) for k in range(i, j)) + (j - i - 1)
                if j - i > 1 and chars > max_chars: continue
                c = 1. + (.3 if chars > 15 else 0) + (.5 if j - i > 3 else 0)
                if j < n and nw[j - 1] in self.FUNC: c += 3
                if j < n and nw[j - 1] in self.NUM and nw[j] in self.NUM: c += 3
                if j - i == 1 and n > 1: c += 1.2
                if best[i] + c < best[j]: best[j] = best[i] + c; prev[j] = i
        out, j = [], n
        while j > 0: out.append(idx[prev[j]:j]); j = prev[j]
        return out[::-1]

    @staticmethod
    def _clean(t):
        t = t.upper().replace("«", "").replace("»", "").replace("\"", "")
        return t.rstrip(".,:;…")

    def layout(self, gi):
        if gi in self._layout: return self._layout[gi]
        g = self.groups[gi]; sz = self.size
        sprites = [word_sprite(self._clean(self.words[k]["word"]), sz, "plain") for k in g]
        pads = [s.info["pad"] for s in sprites]
        widths = [s.width - 2 * p for s, p in zip(sprites, pads)]
        gap = int(sz * .38)
        while sum(widths) + gap * (len(g) - 1) > self.max_w * 2 and sz > 56:  # very long group: shrink
            sz -= 6; sprites = [word_sprite(self._clean(self.words[k]["word"]), sz, "plain") for k in g]
            pads = [s.info["pad"] for s in sprites]; widths = [s.width - 2 * p for s, p in zip(sprites, pads)]
        lines, cur, cw = [], [], 0
        for j, wd in enumerate(widths):
            add = wd + (gap if cur else 0)
            if cur and cw + add > self.max_w: lines.append(cur); cur, cw = [], 0; add = wd
            cur.append(j); cw += add
        lines.append(cur)
        lh = int(sz * 1.18)
        pos = {}
        y0 = self.y - (len(lines) - 1) * lh / 2
        for li, ln in enumerate(lines):
            tw = sum(widths[j] for j in ln) + gap * (len(ln) - 1); x = W / 2 - tw / 2
            for j in ln:
                pos[j] = (x + widths[j] / 2, y0 + li * lh); x += widths[j] + gap
        self._layout[gi] = (pos, sz)
        return self._layout[gi]

    def draw(self, img, t):
        for gi, ((s, e), g) in enumerate(zip(self.spans, self.groups)):
            if not (s <= t < e): continue
            pos, sz = self.layout(gi)
            active = None
            for j, k in enumerate(g):
                if self.words[k]["start"] - .04 <= t: active = j
            if active is not None and t > self.words[g[active]]["end"] + .35: active = None
            lt = t - s
            fade = 1 - ease((t - (e - .1)) / .1) if e - t < .1 else 1.
            # whole group pops in (0.6 -> 1.08 -> 1.0), then the highlight box hops word to word
            gsc = .6 + .48 * eio(lt / .16) if lt < .16 else 1.08 - .08 * ease((lt - .16) / .12)
            ga = min(1., lt / .06) * fade
            for j, k in enumerate(g):
                st = self.style[k]; w = self.words[k]
                is_act = j == active
                style = ("box_red" if st == "red" else "box_gold") if is_act else st
                sp = word_sprite(self._clean(w["word"]), sz, style)
                sc = gsc
                if is_act:
                    al = t - (w["start"] - .04)
                    sc *= 1 + .06 * (1 - eio(al / .16)) + .02
                a = ga if (is_act or self.words[k]["start"] - .04 <= t) else ga * .82
                cx, cy = pos[j]
                put(img, sp, W / 2 + (cx - W / 2) * gsc, cy + 12 * (1 - eio(min(1, lt / .16))), a, 0, sc)
            return


# ======================= light, grade, grain =======================
class Look:
    def __init__(self, seed=11):
        rng = np.random.default_rng(seed)
        self.grain = [rng.normal(0, 1, (H, W, 1)).astype(np.float32) for _ in range(8)]
        self.dither = rng.normal(0, 1, (H, W, 1)).astype(np.float32)  # static: kills banding, costs ~no bitrate
        # light rays from above the frame
        yy, xx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
        ox, oy = W / 4, -140 / 2
        ang = np.arctan2(yy - oy, xx - ox); dist = np.hypot(xx - ox, yy - oy)
        self.rays = []
        for ph in (0., 1.7):
            beams = (.5 + .5 * np.sin(ang * 23 + ph)) ** 6 + .6 * (.5 + .5 * np.sin(ang * 9 - ph * 1.3)) ** 8
            fall = np.exp(-dist / 520.) * np.exp(-((xx - ox) / 300.) ** 2 * .25)
            a = np.clip(beams * fall * 38, 0, 255).astype(np.uint8)
            im = Image.new("RGBA", (W // 2, H // 2), (255, 214, 150, 0)); im.putalpha(Image.fromarray(a))
            self.rays.append(im.resize((W, H), Image.BICUBIC))
        # filmic LUT: gentle S-curve, warm highlights, slightly cool lifted shadows
        x = np.arange(256) / 255.
        s = x + .18 * (x - .5) * (1 - np.abs(2 * x - 1))  # mild S-curve
        s = np.clip(s, 0, 1)
        r = np.clip(s * 1.02 + .006, 0, 1); gch = s; b = np.clip(s * .96 + .022 * (1 - x) ** 3, 0, 1)
        self.lut = list((r * 255).astype(int)) + list((gch * 255).astype(int)) + list((b * 255).astype(int))

    def rays_on(self, img, t, k=1.):
        m = .5 + .5 * math.sin(t * .35)
        for im, a in ((self.rays[0], m), (self.rays[1], 1 - m)):
            a *= k
            if a < .03: continue
            o = im.copy(); o.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
            img.alpha_composite(o)

    def finish(self, img, i):
        """RGBA -> graded RGB uint8 array with bloom and grain."""
        rgb = img.convert("RGB")
        small = rgb.resize((W // 4, H // 4), Image.BILINEAR)
        sa = np.asarray(small).astype(np.float32)
        lum = sa.max(axis=2, keepdims=True)
        bright = np.clip((lum - 150) / 105, 0, 1) ** 1.5 * sa
        bl = Image.fromarray(np.clip(bright, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))
        bl2 = bl.filter(ImageFilter.GaussianBlur(22))
        bloom = (np.asarray(bl.resize((W, H), Image.BILINEAR)).astype(np.float32) * .55 +
                 np.asarray(bl2.resize((W, H), Image.BILINEAR)).astype(np.float32) * .45)
        a = np.asarray(rgb.point(self.lut)).astype(np.float32)
        out = 255 - (255 - a) * (255 - bloom * .62) / 255          # screen blend
        lum2 = out.mean(axis=2, keepdims=True)
        shade = 1 - lum2 / 255
        out += self.dither * (DITHER_AMP[0] + DITHER_AMP[1] * shade)
        if GRAIN_AMP[0] + GRAIN_AMP[1] > 0:
            out += self.grain[i % 8] * (GRAIN_AMP[0] + GRAIN_AMP[1] * shade)   # light moving film grain
        return np.clip(out, 0, 255).astype(np.uint8)


class LuxBackdrop(Backdrop):
    """Same look as noir.Backdrop but with finer background noise (Look adds the film grain)."""
    def __init__(self, seed=3, sigma=None):
        super().__init__(seed)
        sigma = float(os.environ.get("BG_SIGMA", 3.5)) if sigma is None else sigma
        yy, xx = np.mgrid[0:H, 0:W]
        spot = np.exp(-(((xx - W / 2) / 560.) ** 2 + ((yy - 700) / 820.) ** 2))
        vig = (1 - .5 * (((xx - W / 2) / (W * .8)) ** 2 + ((yy - H / 2) / (H * .72)) ** 2)).clip(.3, 1)
        base = np.stack([7 + 66 * spot, 6 + 50 * spot, 5 + 30 * spot], -1) * vig[..., None]
        rng = np.random.default_rng(seed)
        self.frames = [Image.fromarray(np.clip(base + rng.normal(0, sigma, (H, W, 1)), 0, 255).astype(np.uint8)).convert("RGBA") for _ in range(6)]


def light_leak(img, k, warm=True):
    if k <= .01: return
    key = ("leak", warm)
    if key not in _C:
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
        d = np.exp(-(((xx - W / 4 * .85) / (W / 4 * .55)) ** 2 + ((yy - H / 4 * .2) / (H / 4 * .5)) ** 2))
        d2 = np.exp(-(((xx - W / 4 * .1) / (W / 4 * .4)) ** 2 + ((yy - H / 4 * .9) / (H / 4 * .35)) ** 2))
        a = np.clip((d * .9 + d2 * .5) * 255, 0, 255).astype(np.uint8)
        col = (255, 170, 80) if warm else (255, 60, 40)
        im = Image.new("RGBA", (W // 4, H // 4), col + (0,)); im.putalpha(Image.fromarray(a))
        _C[key] = im.resize((W, H), Image.BICUBIC)
    im = _C[key].copy(); im.putalpha(_C[key].getchannel("A").point(lambda v: int(v * k)))
    img.alpha_composite(im)


# ======================= audio =======================
def sfx_bed(dur, sr, whooshes=(), hits=()):
    tt = np.arange(int(dur * sr)) / sr; out = np.zeros_like(tt); rg = np.random.default_rng(5)
    for t0 in whooshes:  # filtered-noise swoosh peaking at t0
        a, b = t0 - .38, t0 + .22
        m = (tt >= a) & (tt < b)
        if not m.any(): continue
        x = (tt[m] - a) / (b - a)
        n = rg.standard_normal(m.sum())
        k = max(3, int(sr / 2600)); n = np.convolve(n, np.ones(k) / k, "same")
        n = n - np.convolve(n, np.ones(k * 6) / (k * 6), "same")
        env = np.sin(np.pi * np.clip(x, 0, 1)) ** 2 * (x < .64) + (x >= .64) * np.exp(-(x - .64) * 9) * .8
        out[m] += .55 * n * env
    for t0 in hits:  # soft cinematic hit
        m = (tt >= t0) & (tt < t0 + 1.6); x = tt[m] - t0
        out[m] += .5 * np.sin(2 * np.pi * (52 + 60 * np.exp(-x * 9)) * x) * np.exp(-x * 2.6)
    return out


def mix_audio(voice_path, dur, outwav, sr=48000, music_gain=.15, whooshes=(), hits=(), **bed):
    v = load_wav(voice_path, sr); n = int(dur * sr)
    voice = np.zeros(n, np.float32); voice[:min(n, len(v))] = v[:n]
    m = music_bed(dur, sr, **bed)
    env = np.convolve(np.abs(voice), np.ones(sr // 10) / (sr // 10), "same")
    duck = 1 - .55 * np.clip(env / (env.max() * .25 + 1e-6), 0, 1)
    m = m / (np.max(np.abs(m)) + 1e-6) * music_gain * duck
    fx = sfx_bed(dur, sr, whooshes, hits); fx = fx / (np.max(np.abs(fx)) + 1e-6) * .2
    tt = np.arange(n) / sr; fade = np.clip((dur - tt) / 1.5, 0, 1)
    mix = voice * .95 + (m + fx) * fade
    mix = mix / max(1, np.max(np.abs(mix)) / .97)
    with wave.open(outwav, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((mix * 32767).astype(np.int16).tobytes())


def _lufs(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args, capture_output=True, text=True).stderr
    import re as _re
    return float(_re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


def master_mux(concat_list, wav, out, target=-14.):
    """Voice-over master: pre-gain -> gentle compressor -> makeup to target -> limiter (-1.5 dBTP).
    Lands on -14 LUFS without loudnorm's dynamic fallback (mono voice has a high crest factor)."""
    st = "aformat=channel_layouts=stereo"
    i0 = _lufs(["-i", wav, "-af", st + ",ebur128", "-f", "null", "-"])
    g1 = (target - .7) - i0
    comp = f"{st},volume={g1:.2f}dB,acompressor=threshold=-18dB:ratio=3:attack=6:release=120:knee=4:makeup=1"
    i1 = _lufs(["-i", wav, "-af", comp + ",ebur128", "-f", "null", "-"])
    chain = f"{comp},volume={target - i1 + .1:.2f}dB,alimiter=limit=0.79:attack=1.5:release=60:level=false"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_list, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", chain, "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", out], check=True)
    print(f"audio master: {i0:.1f} -> {_lufs(['-i', out, '-af', 'ebur128', '-f', 'null', '-']):.1f} LUFS")


# ======================= render =======================
GRAIN_STEP = 3                 # moving grain refreshes at 10 fps (filmic, cheap to encode)
GRAIN_AMP = (.5, .7)           # moving grain (mid, extra in shadows)
DITHER_AMP = (1.4, 1.6)        # static dither (mid, extra in shadows)
BG_STATIC = True               # background noise frame does not change per frame
X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", os.environ.get("CRF", "16"), "-tune", "film", "-profile:v", "high",
        "-x264-params", "aq-mode=3:aq-strength=0.9:deblock=-1,-1", "-pix_fmt", "yuv420p", "-g", "60"]


def _frame(ctx, i):
    S, SCN, starts, stamps, tag, bg, caps, look, red_fn, footer, DUR, fps = ctx
    t = i / fps
    idx = max(k for k in range(len(S)) if starts[k] <= t)
    s0, name = S[idx]; s1 = starts[idx + 1]
    gi = i // GRAIN_STEP
    img = bg.get(0 if BG_STATIC else gi, t, red_fn(t))
    look.rays_on(img, t, 1 - .7 * red_fn(t))
    # ---- scene content on its own layer (camera moves it, captions stay put)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    TIN, TOUT = .32, .26
    fi = 1 if idx == 0 else ease((t - s0) / TIN)
    fo = 1 - ease((t - (s1 - TOUT)) / TOUT) if idx < len(S) - 1 else 1
    SCN[name](L, t - s0, t, 1.)
    prog = (t - s0) / max(1, s1 - s0)
    z = 1 + .035 * prog
    z *= 1 + .07 * (1 - eio(fi)) if idx else 1          # incoming: settle from slightly larger
    z *= 1 + .05 * (1 - fo)                               # outgoing: push in
    dx = 7 * math.sin(t * .63) + 3 * math.sin(t * 1.7 + 1); dy = 6 * math.sin(t * .51 + 2) + 2 * math.sin(t * 1.3)
    ia = 1 / z
    L = L.transform((W, H), Image.AFFINE, (ia, 0, W / 2 - ia * (W / 2 + dx), 0, ia, H / 2 - ia * (H / 2 + dy)), Image.BICUBIC)
    tr = min(fi, fo)
    if tr < .98:
        L = L.filter(ImageFilter.GaussianBlur(10 * (1 - tr)))
    if tr < .999:
        L.putalpha(L.getchannel("A").point(lambda v: int(v * tr)))
    img.alpha_composite(L)
    # transition light leak around each cut
    for b in starts[1:-1]:
        d = abs(t - b)
        if d < .5: light_leak(img, .42 * (1 - d / .5) ** 2, warm=red_fn(b) < .5)
    # ---- overlays
    caps.draw(img, t)
    st = stamps[0][1]
    for t0, v in stamps:
        if t >= t0: st = v
    hud(img, t, tag, st)
    put(img, spr(footer[0], inter("Regular", 24), (120, 108, 88), tr=6), W / 2, H - 128, 1)
    put(img, spr(footer[1], inter("Regular", 24), (120, 108, 88), tr=6), W / 2, H - 94, 1)
    img.alpha_composite(bg.frame)
    if t > DUR - .7: img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * ease((t - DUR + .7) / .7)))))
    return look.finish(img, gi)


def _worker(args):
    ctx_builder, lo, hi, seg = args
    ctx = ctx_builder()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(ctx[-1]), "-i", "-"] + X264 + [seg], stdin=subprocess.PIPE)
    for i in range(lo, hi):
        p.stdin.write(_frame(ctx, i).tobytes())
        if (i - lo) % 150 == 0: print(f"  [{os.path.basename(seg)}] {i - lo}/{hi - lo}", flush=True)
    p.stdin.close(); p.wait()
    return seg


def render2(here, S, SCN, stamps, tag, out, emph=(), audio=None, red_fn=lambda t: 0., fps=30,
            footer=("НЕ ИНВЕСТИЦИОННЫЙ СОВЕТ", "РЕАЛЬНАЯ ИСТОРИЯ"), cap_kw=None, procs=None):
    T_ = Timing(os.path.join(here, "audio", "result_final.json"))
    DUR = T_.duration + 1.6; N = int(DUR * fps)
    starts = [s for s, _ in S] + [DUR]

    def build():
        return (S, SCN, starts, stamps, tag, LuxBackdrop(), ProCaptions(T_, emph, **(cap_kw or {})), Look(), red_fn, footer, DUR, fps)

    rng = os.environ.get("FRAME_RANGE")  # preview mode: "a:b" -> jpg stills
    if rng:
        ctx = build(); FR = os.environ.get("FRAMES", "/tmp/frames_" + os.path.basename(here)); os.makedirs(FR, exist_ok=True)
        a, b, *st = map(int, rng.split(":")); st = st[0] if st else 1
        for i in range(a, min(b, N), st):
            Image.fromarray(_frame(ctx, i)).save(f"{FR}/{i:05d}.jpg", quality=92)
        print("stills ->", FR); return
    procs = procs or os.cpu_count() or 2
    tmp = os.path.splitext(out)[0] + "_parts"; os.makedirs(tmp, exist_ok=True)
    bounds = [N * k // procs for k in range(procs + 1)]
    jobs = [(build, bounds[k], bounds[k + 1], os.path.join(tmp, f"seg{k}.mp4")) for k in range(procs)]
    import multiprocessing as mp
    ctxm = mp.get_context("fork")  # fork: workers inherit the closure, nothing is pickled
    ps = [ctxm.Process(target=_worker, args=(j,)) for j in jobs]
    for p in ps: p.start()
    for p in ps:
        p.join()
        if p.exitcode: raise SystemExit(f"render worker failed ({p.exitcode})")
    segs = [j[3] for j in jobs]
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(s)}'\n" for s in segs))
    wav = os.path.join(tmp, "mix.wav")
    mix_audio(os.path.join(here, "audio", "voice_final.wav"), DUR, wav, **(audio or {}))
    master_mux(lst, wav, out)
    print("done", out)
