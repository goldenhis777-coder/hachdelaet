"""Noir/lux video engine: background, text sprites, word-synced captions, HUD, audio mix.
Scenes are defined per episode and keyed to the moment the narrator says a phrase."""
import json, math, os, random, re, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
INTER = "/usr/share/fonts/opentype/inter/"
def inter(w, s): return ImageFont.truetype(INTER + f"Inter{'Display' if s > 60 else ''}-{w}.otf", s)
def fs(style, s): return ImageFont.truetype(f"/usr/share/fonts/truetype/freefont/FreeSerif{style}.ttf", s)

GOLD_G = ((255, 234, 176), (178, 120, 42))
RED_G = ((255, 140, 110), (170, 40, 30))
CREAM, DIM, LINE, RED, INK, PAPER = (238, 226, 204), (156, 138, 110), (200, 162, 96), (226, 70, 56), (40, 30, 22), (236, 226, 204)

def ease(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)
def eio(t): t = max(0., min(1., t)); return 1 - (1 - t) ** 3
def back(t, s=1.6): t = max(0., min(1., t)) - 1; return 1 + t * t * ((s + 1) * t + s)

# ---------------- timing ----------------
def norm(w): return re.sub(r"[«»\"'.,!?:;—\-–()…]", "", w.lower()).replace("ё", "е")

class Timing:
    def __init__(self, result_json):
        r = json.load(open(result_json))
        self.words = [w for w in r["words"] if norm(w["word"])]
        self.raw = r["words"]; self.duration = r["duration_seconds"]
        self.n = [norm(w["word"]) for w in self.words]
    def at(self, phrase, after=0.0, end=False):
        p = [norm(x) for x in phrase.split() if norm(x)]
        for i in range(len(self.n) - len(p) + 1):
            if self.words[i]["start"] >= after and self.n[i:i + len(p)] == p:
                return self.words[i + len(p) - 1]["end"] if end else self.words[i]["start"]
        raise KeyError(f"phrase not found: {phrase!r} after {after}")

# ---------------- background ----------------
class Backdrop:
    def __init__(self, seed=3):
        yy, xx = np.mgrid[0:H, 0:W]
        spot = np.exp(-(((xx - W / 2) / 560.) ** 2 + ((yy - 700) / 820.) ** 2))
        vig = (1 - .5 * (((xx - W / 2) / (W * .8)) ** 2 + ((yy - H / 2) / (H * .72)) ** 2)).clip(.3, 1)
        base = np.stack([7 + 66 * spot, 6 + 50 * spot, 5 + 30 * spot], -1) * vig[..., None]
        rng = np.random.default_rng(seed)
        self.frames = [Image.fromarray(np.clip(base + rng.normal(0, 8, (H, W, 1)), 0, 255).astype(np.uint8)).convert("RGBA") for _ in range(6)]
        self.redframes = None
        dot = Image.new("RGBA", (24, 24), (0, 0, 0, 0)); ImageDraw.Draw(dot).ellipse([6, 6, 18, 18], fill=(255, 220, 160, 255))
        dot = dot.filter(ImageFilter.GaussianBlur(3))
        self.dots = {s: dot.resize((s, s)) for s in range(8, 30, 2)}
        random.seed(seed)
        self.motes = [(random.uniform(150, 930), random.uniform(0, H), random.uniform(8, 22), random.uniform(0, 6.28), random.choice(list(self.dots))) for _ in range(34)]
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
        for (x, y, sx, sy) in [(60, 60, 1, 1), (W - 60, 60, -1, 1), (60, H - 60, 1, -1), (W - 60, H - 60, -1, -1)]:
            d.line([(x, y), (x + 60 * sx, y)], fill=LINE + (200,), width=2); d.line([(x, y), (x, y + 60 * sy)], fill=LINE + (200,), width=2)
        self.frame = fr

    def get(self, i, t, red=0.0):
        img = self.frames[i % 6].copy()
        if red > 0:
            img.alpha_composite(Image.new("RGBA", (W, H), (120, 10, 10, int(70 * red))))
        for x, y, v, ph, s in self.motes:
            yy = (y - t * v) % H; xx = x + 18 * math.sin(t * .4 + ph)
            a = (.25 + .35 * (.5 + .5 * math.sin(t * 1.3 + ph))) * math.exp(-((xx - W / 2) / 600) ** 2 - ((yy - 760) / 900) ** 2)
            if a < .04: continue
            sp = self.dots[s]
            ov = sp.copy(); ov.putalpha(sp.getchannel("A").point(lambda q: int(q * a)))
            img.alpha_composite(ov, (int(xx), int(yy)))
        return img

# ---------------- sprites ----------------
_C = {}
def grad(size, top, bot):
    w, h = size; ys = np.linspace(0, 1, h)[:, None, None]
    return Image.fromarray(np.repeat(np.array(top) + (np.array(bot) - np.array(top)) * ys, w, 1).astype(np.uint8)).convert("RGBA")

def spr(s, font, fill=CREAM, gradient=None, tr=0, glow=None):
    key = (s, font.path, font.size, fill, gradient, tr, glow)
    if key in _C: return _C[key]
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    ws = [d0.textlength(ch, font=font) for ch in s]
    tw = sum(ws) + tr * max(0, len(s) - 1); asc, desc = font.getmetrics()
    pad = 44; w, h = int(tw + pad * 2), asc + desc + pad * 2
    m = Image.new("L", (w, h)); md = ImageDraw.Draw(m); x = pad
    for ch, cw in zip(s, ws): md.text((x, pad), ch, font=font, fill=255); x += cw + tr
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if glow:
        g = Image.new("RGBA", (w, h), glow + (0,)); g.putalpha(m.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * .8))); out.alpha_composite(g)
    f = grad((w, h), *gradient) if gradient else Image.new("RGBA", (w, h), fill + (255,))
    f.putalpha(m); out.alpha_composite(f)
    _C[key] = out; return out

def put(img, sp, cx, cy, a=1., dy=0., sc=1., rot=0.):
    if a <= .01 or sc <= .01: return
    if abs(sc - 1) > .003: sp = sp.resize((max(1, int(sp.width * sc)), max(1, int(sp.height * sc))), Image.BICUBIC)
    if rot: sp = sp.rotate(rot, Image.BICUBIC, expand=True)
    if a < .99: sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2 + dy)))

def rise(img, sp, cx, cy, lt, t0=0., d=.7, a=1.):
    if lt < t0: return
    put(img, sp, cx, cy, ease((lt - t0) / d) * a, 26 * (1 - eio((lt - t0) / d)))

def card(img, box, a, radius=34, border=LINE, fill=(14, 11, 8)):
    if a <= 0: return
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.rounded_rectangle(box, radius, fill=fill + (int(205 * a),), outline=border + (int(170 * a),), width=2)
    img.alpha_composite(o)

def rule(img, cx, y, half, a):
    if a <= 0: return
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(o).line([(cx - half * a, y), (cx + half * a, y)], fill=LINE + (int(220 * a),), width=2)
    img.alpha_composite(o)

CAP = lambda s, z=38, c=CREAM: spr(s, inter("Light", z), c, tr=12)
SMALL = lambda s, c=DIM: spr(s, inter("Regular", 28), c, tr=8)
ITAL = lambda s, z=64, c=CREAM: spr(s, fs("Italic", z), c)
GOLD = lambda s, z=170: spr(s, fs("Bold", z), gradient=GOLD_G, glow=(200, 140, 50))
REDN = lambda s, z=170: spr(s, fs("Bold", z), gradient=RED_G, glow=(190, 50, 30))

# ---------------- captions (word-synced) ----------------
class Captions:
    def __init__(self, timing, y=1450, size=78, max_words=3, max_chars=20):
        self.y = y; self.font = inter("ExtraBold", size)
        self.groups = []; cur = []
        for w in timing.raw:
            txt = w["word"].strip()
            if not txt: continue
            if txt in ("—", "–", "-") and cur:
                cur[-1] = dict(cur[-1], word=cur[-1]["word"] + " —"); continue
            cur.append(w)
            chars = sum(len(x["word"]) for x in cur)
            if len(cur) >= max_words or chars >= max_chars or re.search(r"[.!?:…]»?$", txt):
                self.groups.append(cur); cur = []
        if cur: self.groups.append(cur)
        self.spans = []
        for i, g in enumerate(self.groups):
            s, e = g[0]["start"], g[-1]["end"]
            nxt = self.groups[i + 1][0]["start"] if i + 1 < len(self.groups) else e + .6
            self.spans.append((s, min(nxt, e + .5)))

    def _line_sprite(self, words, active):
        key = ("cap", tuple(w["word"] for w in words), active)
        if key in _C: return _C[key]
        parts = [spr(w["word"].upper(), self.font, gradient=GOLD_G, glow=(200, 140, 50)) if i == active else
                 spr(w["word"].upper(), self.font, CREAM) for i, w in enumerate(words)]
        gap = -70
        lines, cur, cw = [], [], 0
        for p in parts:
            if cur and cw + p.width + gap > 1020: lines.append(cur); cur, cw = [], 0
            cur.append(p); cw += p.width + (gap if len(cur) > 1 else 0)
        lines.append(cur)
        lh = parts[0].height - 70
        out = Image.new("RGBA", (W, lh * len(lines) + 90), (0, 0, 0, 0))
        for li, ln in enumerate(lines):
            tw = sum(p.width for p in ln) + gap * (len(ln) - 1); x = (W - tw) // 2
            for p in ln: out.alpha_composite(p, (x, li * lh)); x += p.width + gap
        _C[key] = out; return out

    def draw(self, img, t):
        for (s, e), g in zip(self.spans, self.groups):
            if s - .05 <= t < e:
                active = max([i for i, w in enumerate(g) if w["start"] <= t + .03] or [0])
                sp = self._line_sprite(g, active)
                k = 1. if s <= .05 else ease((t - s + .05) / .15)
                # soft dark band for legibility
                band = Image.new("RGBA", (W, sp.height + 40), (0, 0, 0, 0))
                put(img, sp, W / 2, self.y + sp.height / 2 - 40, k, 14 * (1 - k))
                return

# ---------------- HUD ----------------
def hud(img, t, tag, stamp):
    put(img, spr(tag, inter("Medium", 30), (232, 210, 160), tr=10), W / 2, 150)
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    sp = spr(tag, inter("Medium", 30), (232, 210, 160), tr=10)
    d.rounded_rectangle([W / 2 - sp.width / 2 + 18, 116, W / 2 + sp.width / 2 - 18, 184], 34, outline=LINE + (180,), width=2)
    if int(t * 1.6) % 2 == 0: d.ellipse([110, 236, 126, 252], fill=(226, 70, 56, 255))
    img.alpha_composite(o)
    st = spr(stamp, inter("Regular", 30), (220, 204, 176), tr=6)
    img.alpha_composite(st, (126, 244 - st.height // 2))

# ---------------- audio ----------------
def load_wav(path, sr=44100):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def music_bed(dur, sr, booms=(), risers=(), pings=(), ticks=()):
    tt = np.arange(int(dur * sr)) / sr; mix = np.zeros_like(tt); rg = np.random.default_rng(7)
    def note(t0, f, d, amp, pad=True):
        m = (tt >= t0) & (tt < t0 + d); x = tt[m] - t0
        if pad:
            e = np.clip(x / 1.5, 0, 1) * np.clip((d - x) / 1.5, 0, 1)
            s = sum(np.sin(2 * np.pi * f * k * x + p) for k, p in ((1, 0), (1.003, 1), (.997, 2))) / 3
        else:
            e = np.exp(-x * 2.4) * np.clip(x / .005, 0, 1)
            s = np.sin(2 * np.pi * f * x) + .4 * np.sin(4 * np.pi * f * x) * np.exp(-x * 3)
        mix[m] += amp * e * s
    hz = lambda n: 440 * 2 ** ((n - 69) / 12)
    chords = [[45, 52, 57, 60], [41, 48, 53, 57], [43, 50, 55, 59], [40, 47, 52, 56]]
    bar = 60 / 64 * 4; t = 0; k = 0
    while t < dur:
        for n in chords[k % 4]: note(t, hz(n), bar + 1.6, .05)
        for j in range(4):  # low heartbeat pulse
            b = t + j * bar / 4
            m = (tt >= b) & (tt < b + .35); x = tt[m] - b
            mix[m] += .22 * np.sin(2 * np.pi * (44 + 30 * np.exp(-x * 30)) * x) * np.exp(-x * 10)
        t += bar; k += 1
    for t0 in booms:
        m = (tt >= t0) & (tt < t0 + 3); x = tt[m] - t0
        mix[m] += .9 * np.sin(2 * np.pi * (28 + 70 * np.exp(-x * 6)) * x) * np.exp(-x * 1.6)
        mix[m] += .35 * np.convolve(rg.standard_normal(m.sum()), np.ones(30) / 30, "same") * np.exp(-x * 4)
    for a, b in risers:
        m = (tt >= a) & (tt < b); x = (tt[m] - a) / (b - a)
        mix[m] += .25 * 3 * np.convolve(rg.standard_normal(m.sum()), np.ones(8) / 8, "same") * x ** 2
    for t0 in pings: note(t0, hz(88), 2.5, .07, pad=False)
    for t0 in ticks:
        m = (tt >= t0) & (tt < t0 + .03); mix[m] += .14 * rg.standard_normal(m.sum()) * np.exp(-(tt[m] - t0) * 120)
    return mix

def mix_and_mux(frames_glob, voice_path, dur, out, sr=44100, music_gain=.16, **bed):
    v = load_wav(voice_path, sr); n = int(dur * sr)
    voice = np.zeros(n, np.float32); voice[:min(n, len(v))] = v[:n]
    m = music_bed(dur, sr, **bed)
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")  # sidechain duck
    duck = 1 - .55 * np.clip(env / (env.max() * .25 + 1e-6), 0, 1)
    m = m / (np.max(np.abs(m)) + 1e-6) * music_gain * duck
    tt = np.arange(n) / sr; m *= np.clip((dur - tt) / 1.5, 0, 1)
    mix = voice * .95 + m; mix = mix / max(1, np.max(np.abs(mix)) / .97)
    mixp = os.path.splitext(out)[0] + "_mix.wav"
    with wave.open(mixp, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", frames_glob, "-i", mixp,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "23", "-maxrate", "10M", "-bufsize", "20M",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "44100", "-shortest", "-movflags", "+faststart", out], check=True)
    os.remove(mixp)
