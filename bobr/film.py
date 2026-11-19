"""Бобр с Уолл-стрит: движок монтажа длинных роликов 16:9 (1920×1080, 30 fps).
Камера статична; движутся бобр, люди, мел и предметы. Переходы между главами — «вжух» (whip) или склейка, без звука.
    Voice      — озвучка главами (audio/voice_final.wav + result_final.json от pipeline/group_mix.py): время слов, огибающая для рта.
    Beaver     — бобр из рига bobr_draw (рот по голосу, моргание, кивок, жест правой лапой, дыхание).
    Person     — люди из cast_people (появление, дыхание, моргание, смена эмоций).
    chalk/plank/sticker/zarubka — мел на доске (пишется в момент слова), доска с гвоздиками, крафт-стикер, бревно с зарубками.
    music/sfx  — своя «лесная» щипковая тема и смысловые звуки (мел, стук бревна, всплеск), сведение до −14 LUFS.
    render     — параллельный рендер кадров (по ядрам) → mp4 с голосом, музыкой и звуками, без метаданных."""
import glob, json, math, os, subprocess, sys, importlib.util, tempfile
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
FD = os.path.join(ROOT, "assets", "fonts")
W, H, FPS, SR = 1920, 1080, 30, 44100
INK = (28, 22, 20); CHALK = (238, 238, 228); KRAFT = (214, 178, 124); KRAFT_D = (150, 112, 70)


def mod(name):
    if name in sys.modules: return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py")); m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m; spec.loader.exec_module(m); return m


@lru_cache(None)
def font(name, size, w=None):
    f = ImageFont.truetype(os.path.join(FD, name), int(size))
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f


def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def pop(t, t0, dur=.32):
    """появление с лёгким перелётом: 0 → 1.06 → 1"""
    u = (t - t0) / dur
    if u <= 0: return 0.
    if u >= 1: return 1.
    return 1 + 1.7 * (u - 1) ** 3 + .7 * (u - 1) ** 2 if u > .3 else ease(u / .3) * 1.02


def bump(t, t0, up=.35, hold=.9, down=.45):
    if t < t0: return 0.
    if t < t0 + up: return ease((t - t0) / up)
    if t < t0 + up + hold: return 1.
    return 1 - ease((t - t0 - up - hold) / down)


def paste(dst, spr, x, y, s=1., anchor="mm", alpha=1.):
    """спрайт RGBA в кадр: масштаб s, якорь mm (центр) / mb (низ-центр) / lt"""
    if s <= .01 or alpha <= .01: return
    if abs(s - 1) > .003: spr = spr.resize((max(1, int(spr.width * s)), max(1, int(spr.height * s))), Image.BICUBIC)
    if alpha < .999: spr = spr.copy(); spr.putalpha(spr.getchannel("A").point(lambda v: int(v * alpha)))
    w, h = spr.size
    ox, oy = {"mm": (x - w / 2, y - h / 2), "mb": (x - w / 2, y - h), "lt": (x, y), "lm": (x, y - h / 2)}[anchor]
    dst.alpha_composite(spr, (int(round(ox)), int(round(oy))))


# ---------------- голос ----------------

def norm(w): return "".join(ch for ch in w.lower().replace("ё", "е") if ch.isalnum())


class Voice:
    def __init__(s, ep):
        s.ep = ep; r = json.load(open(os.path.join(ep, "audio", "result_final.json"), encoding="utf-8"))
        s.words = r["words"]; s.lines = r["lines"]; s.dur = r["duration_seconds"]
        s.wav = os.path.join(ep, "audio", "voice_final.wav")
        a = load_wav(s.wav); hop = SR // FPS; n = len(a) // hop
        rms = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1)); ref = np.percentile(rms[rms > 1e-4], 92) if (rms > 1e-4).any() else 1
        e = np.clip(rms / ref, 0, 1.2); e[e < .1] = 0; e = np.convolve(e, [.25, .5, .25], "same"); s.env = np.clip(e, 0, 1)

    def talk(s, t):
        i = int(t * FPS); return float(s.env[i]) if 0 <= i < len(s.env) else 0.

    def w(s, line, word=None, k=0):
        """время начала слова word (по началу) в реплике line; без word — начало реплики; k — какое по счёту совпадение"""
        ws = [x for x in s.words if x["line"] == line]
        if word is None: return ws[0]["start"]
        m = [x for x in ws if norm(x["word"]).startswith(norm(word))]
        if not m: raise KeyError(f"нет слова «{word}» в реплике {line}: {' '.join(x['word'] for x in ws)}")
        return m[min(k, len(m) - 1)]["start"]

    def end(s, line): return [x for x in s.words if x["line"] == line][-1]["end"]


def load_wav(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


# ---------------- бобр ----------------

class Beaver:
    """бобр слева (как в превью фонов): центр x, ноги к низу кадра"""
    def __init__(s, x=400, k=.74, seed=3):
        s.bd = mod("bobr_draw"); s.bd.S = 1; s.x, s.k = x, k
        rng = np.random.default_rng(seed); s.blinks = np.cumsum(rng.uniform(2.8, 4.4, 60)) - 1.5

    def blink(s, t):
        d = np.abs(s.blinks - t).min(); return max(0., 1 - d / .09)

    def draw(s, dst, t, talk, gest=0., dx=0):
        im = s.bd.draw(t, talk, min(1, s.blink(t)), 1.2 * math.sin(t * .9), 1.2 * math.sin(t * .8), 26 * gest, 3 * math.sin(t * 1.8), scale=s.k)
        dst.alpha_composite(im, (int(s.x - im.width / 2 + dx), int(H + 6 - im.height)))


# ---------------- люди ----------------

class Person:
    """человек из cast_people: эмоции по времени [(t, emo), ...], появление pop, дыхание, моргание"""
    SKIN = dict(kostya=(240, 198, 162), marina=(236, 190, 152), vika=(246, 208, 178), gennady=(232, 182, 148), slava=(226, 170, 134))

    def __init__(s, name, x, k=.86, seed=5):
        s.cp = mod("cast_people"); s.name, s.x, s.k = name, x, k; s.fn = getattr(s.cp, name); s.cache = {}
        rng = np.random.default_rng(seed); s.blinks = np.cumsum(rng.uniform(2.6, 4.2, 60)) - .8

    def sprite(s, emo, blink):
        key = (emo, blink)
        if key not in s.cache:
            im = s.fn(emo).copy()
            if blink and emo not in ("happy",):
                d = ImageDraw.Draw(im); sk = s.SKIN[s.name]
                for x in (250 - 38, 250 + 38):
                    d.ellipse([x - 18, 196 - 20, x + 18, 196 + 20], fill=sk + (255,)); d.line([(x - 16, 198), (x + 16, 198)], fill=INK + (255,), width=4)
            s.cache[key] = im
        return s.cache[key]

    def draw(s, dst, t, t_in, emos, t_out=None):
        if t < t_in: return
        emo = emos[0][1]
        for te, e in emos:
            if t >= te: emo = e
        bl = min(abs(b - t) for b in s.blinks) < .07
        p = pop(t, t_in, .4); br = 1 + .006 * math.sin(t * 2.1)
        if t_out is not None and t > t_out: p *= 1 - ease((t - t_out) / .3)
        im = s.sprite(emo, bl)
        im = im.resize((int(im.width * s.k * p), int(im.height * s.k * p * br)), Image.BICUBIC) if p > .02 else None
        if im is not None: dst.alpha_composite(im, (int(s.x - im.width / 2), int(H - 12 - im.height)))


# ---------------- мел, доски, стикеры, бревно ----------------

@lru_cache(None)
def chalk_sprite(text, size, col=CHALK, fnt="Caveat.ttf", w=700):
    f = font(fnt, size, w); l, t, r, b = f.getbbox(text); pad = 10
    im = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad), col + (0,)); d = ImageDraw.Draw(im)
    d.text((pad - l, pad - t), text, font=f, fill=col + (255,))
    a = np.asarray(im.getchannel("A"), np.float32)
    rng = np.random.default_rng(len(text) * 31 + size); a *= rng.uniform(.72, 1., a.shape)    # меловая шершавость
    im.putalpha(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6))); return im


def chalk(dst, t, t0, text, x, y, size=70, dur=None, anchor="lm", col=CHALK):
    """мел пишется слева направо за dur секунд, начиная с t0"""
    if t < t0: return
    spr = chalk_sprite(text, size, col); dur = dur or min(1.1, .05 * len(text) + .2)
    u = ease((t - t0) / dur); wv = int(spr.width * u)
    if wv < 2: return
    part = spr.crop((0, 0, wv, spr.height))
    ox = {"lm": x, "mm": x - spr.width / 2}[anchor]; dst.alpha_composite(part, (int(ox), int(y - spr.height / 2)))


def chalk_line(dst, t, t0, x0, y0, x1, y1, w=6, dur=.35):
    if t < t0: return
    u = ease((t - t0) / dur); d = ImageDraw.Draw(dst)
    d.line([(x0, y0), (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)], fill=CHALK + (220,), width=w)


@lru_cache(None)
def plank(text, size=42, pad=36):
    """заголовок на деревянной доске с гвоздиками (Nunito Black)"""
    f = font("Nunito.ttf", size, 900); l, t, r, b = f.getbbox(text); w, h = r - l + 2 * pad + 20, b - t + 2 * pad - 8
    im = Image.new("RGBA", (w + 12, h + 14), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 10, w + 8, h + 10], 10, fill=(60, 36, 20, 120))
    d.rounded_rectangle([0, 0, w, h], 10, fill=(224, 182, 130, 255), outline=INK + (255,), width=5)
    for yy in (h * .3, h * .55, h * .8): d.line([(16, yy), (w * .45, yy + 3), (w - 18, yy - 2)], fill=(184, 136, 90, 255), width=2)
    for nx, ny in ((16, 16), (w - 16, 16), (16, h - 16), (w - 16, h - 16)):
        d.ellipse([nx - 6, ny - 6, nx + 6, ny + 6], fill=(120, 120, 118, 255), outline=INK + (255,), width=2)
    d.text((w / 2, h / 2 + 2), text, font=f, fill=INK + (255,), anchor="mm"); return im


@lru_cache(None)
def sticker(text, size=44, col=INK, ang=-2.5):
    """крафт-стикер на скотче с рукописной подписью"""
    f = font("Caveat.ttf", size, 700); l, t, r, b = f.getbbox(text); w, h = r - l + 50, b - t + 40
    im = Image.new("RGBA", (w, h + 18), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 18, w - 1, h + 17], fill=KRAFT + (255,), outline=KRAFT_D + (255,), width=3)
    d.text((w / 2, 18 + h / 2), text, font=f, fill=col + (255,), anchor="mm")
    d.polygon([(w / 2 - 50, 6), (w / 2 + 50, 4), (w / 2 + 52, 34), (w / 2 - 48, 36)], fill=(246, 238, 212, 175))
    return im.rotate(ang, Image.BICUBIC, expand=True)


@lru_cache(None)
def log_sprite(text, notches=3, w=440, h=84):
    """бревно с зарубками: «запомни цену» по-бобровски"""
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 12, w + 8, h + 12], h // 2, fill=(60, 36, 20, 110))
    d.rounded_rectangle([0, 0, w, h], h // 2, fill=(178, 122, 74, 255), outline=INK + (255,), width=5)
    d.rectangle([h // 2, h - 22, w - h // 2, h - 8], fill=(150, 98, 58, 255))
    for yy in (22, 40): d.line([(h, yy), (w * .5, yy + 2), (w - 30, yy - 1)], fill=(138, 90, 52, 255), width=2)
    d.ellipse([0, 0, h * .8, h], fill=(224, 182, 130, 255), outline=INK + (255,), width=5)
    for r in (.62, .34): cx, cy = h * .4, h / 2; d.ellipse([cx - h * .4 * r, cy - h * .5 * r, cx + h * .4 * r, cy + h * .5 * r], outline=(184, 136, 90, 255), width=3)
    for k in range(notches):
        x = h * .9 + k * 16; d.polygon([(x, 14), (x + 10, 14), (x + 5, 30)], fill=(90, 56, 32, 255))
    d.text((w * .62, h / 2 + 2), text, font=font("Nunito.ttf", 40, 900), fill=(80, 46, 24, 255), anchor="mm"); return im


# ---------------- переход «вжух» ----------------

def whip(a, b, u):
    """a уезжает влево, b въезжает справа, горизонтальный смаз; u 0..1"""
    e = ease(u); off = int(W * e); out = Image.new("RGB", (W, H))
    out.paste(a.crop((off, 0, W, H)), (0, 0)); out.paste(b.crop((0, 0, off, H)), (W - off, 0)) if off > 0 else None
    k = math.sin(math.pi * u)
    if k > .05:
        bl = out.resize((max(8, int(W / (1 + 30 * k))), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
        out = Image.blend(out, bl, min(1, k * 1.2))
    return out


# ---------------- звук ----------------

def music(dur, bpm=96, vol=.11, seed=1):
    """своя лёгкая щипковая «лесная» тема: Am–F–C–G, арпеджио + мягкий бас"""
    n = int(dur * SR); out = np.zeros(n + SR * 2, np.float32); beat = 60 / bpm
    notes = {"A": 220.0, "F": 174.61, "C": 261.63, "G": 196.0}
    chords = [("A", [0, 3, 7, 12]), ("F", [0, 4, 7, 12]), ("C", [0, 4, 7, 12]), ("G", [0, 4, 7, 12])]
    patt = [0, 2, 1, 3, 2, 1, 3, 2]
    def pluck(f, d=.9, a=1.):
        m = int(d * SR); tt = np.arange(m) / SR; s = np.zeros(m, np.float32)
        for h in range(1, 7): s += (1 / h) * np.sin(2 * np.pi * f * h * tt) * np.exp(-tt * (3.2 + 2.6 * h))
        s[:80] *= np.linspace(0, 1, 80); return s * a
    t, bar = 0., 0
    while t < dur:
        root, iv = chords[bar % 4]; f0 = notes[root]
        b = pluck(f0 / 2, 2.2, .7); i0 = int(t * SR); out[i0:i0 + len(b)] += b[:len(out) - i0]
        for k, p in enumerate(patt):
            f = f0 * 2 ** (iv[p] / 12); s = pluck(f, .9, .55 if k % 2 else .75); i = int((t + k * beat / 2) * SR)
            if i < len(out): out[i:i + len(s)] += s[:len(out) - i]
        t += 4 * beat; bar += 1
    out = out[:n]; fade = int(1.5 * SR); out[:fade] *= np.linspace(0, 1, fade); out[-fade:] *= np.linspace(1, 0, fade)
    return out / (np.abs(out).max() + 1e-9) * vol


def _band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x)).astype(np.float32)


def sfx(kind, seed=0):
    rng = np.random.default_rng(seed)
    if kind == "chalk":        # скрип мела: шорох штрихами
        n = int(.55 * SR); x = _band(rng.standard_normal(n).astype(np.float32), 1800, 7000)
        env = np.zeros(n, np.float32)
        for k in range(5):
            a = int(rng.uniform(0, .45) * SR); l = int(rng.uniform(.05, .12) * SR); env[a:a + l] += np.hanning(l)[:len(env[a:a + l])]
        return x * env / (np.abs(x * env).max() + 1e-9) * .35
    if kind == "knock":        # стук по бревну
        n = int(.35 * SR); tt = np.arange(n) / SR
        x = np.sin(2 * np.pi * 170 * tt) * np.exp(-tt * 38) + .5 * np.sin(2 * np.pi * 410 * tt) * np.exp(-tt * 60)
        x += _band(rng.standard_normal(n).astype(np.float32), 800, 4000) * np.exp(-tt * 90) * .6
        return (x / np.abs(x).max() * .8).astype(np.float32)
    if kind == "splash":       # всплеск / течь
        n = int(.9 * SR); tt = np.arange(n) / SR
        x = _band(rng.standard_normal(n).astype(np.float32), 300, 5000) * np.exp(-tt * 5) * (1 - np.exp(-tt * 60))
        for k in range(6):
            a = rng.uniform(.05, .6); f = rng.uniform(500, 1100); m = (tt > a) * np.exp(-(tt - a).clip(0) * 30)
            x += .25 * np.sin(2 * np.pi * (f + 900 * (tt - a).clip(0)) * tt) * m
        return (x / np.abs(x).max() * .5).astype(np.float32)
    raise KeyError(kind)


def mix(voice_wav, dur, events, out_wav, music_vol=.11):
    """голос + музыка (тихо) + смысловые звуки → −14 LUFS"""
    v = load_wav(voice_wav); n = int(dur * SR); a = np.zeros(n, np.float32); a[:min(n, len(v))] += v[:n]
    a += music(dur, vol=music_vol)
    for t, kind in events:
        s = sfx(kind, int(t * 10)); i = int(t * SR); a[i:i + len(s)] += s[:max(0, n - i)]
    a /= max(1., np.abs(a).max() / .98)
    tmp = out_wav + ".raw"; a.astype(np.float32).tofile(tmp)
    raw_wav = out_wav + ".pre.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp, raw_wav], check=True); os.remove(tmp)
    meas = subprocess.run(["ffmpeg", "-v", "info", "-i", raw_wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    j = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw_wav, "-af", af, "-ar", str(SR), "-ac", "2", out_wav + ".ln.wav"], check=True); os.remove(raw_wav)
    I, peak = loudness(out_wav + ".ln.wav"); g = max(-6., min(6., -14. - I)); g = min(g, -1.2 - peak)     # точная подгонка до −14 LUFS
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out_wav + ".ln.wav", "-af", f"volume={g:.2f}dB", out_wav], check=True); os.remove(out_wav + ".ln.wav")
    return out_wav


def loudness(path):
    """(интегральная громкость LUFS, пик dBFS)"""
    e = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    summ = e[e.rindex("Summary:"):]
    I = float(summ.split("I:")[1].split("LUFS")[0]); pk = float(summ.split("Peak:")[1].split("dBFS")[0]); return I, pk


def remux(video, audio_wav, out):
    """заменить звук в готовом ролике (видео без перекодирования) и убрать метаданные"""
    tmp = os.path.join(tempfile.mkdtemp(), "raw.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-i", audio_wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", tmp], check=True)
    sys.path.insert(0, os.path.join(ROOT, "pipeline")); import clean_meta
    return clean_meta.clean(tmp, out)


# ---------------- рендер ----------------

def _worker(args):
    mod_path, i0, i1, part = args
    spec = importlib.util.spec_from_file_location("episode", mod_path); ep = importlib.util.module_from_spec(spec); spec.loader.exec_module(ep)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", part], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(np.asarray(ep.frame(i / FPS).convert("RGB")).tobytes())
        if (i - i0) % 150 == 0: print(f"  {os.path.basename(part)}: кадр {i}/{i1}", flush=True)
    p.stdin.close(); p.wait(); return part


def render(mod_path, dur, audio_wav, out, procs=2):
    from multiprocessing import Pool
    n = int(dur * FPS); tmp = tempfile.mkdtemp(); cuts = np.linspace(0, n, procs + 1).astype(int)
    jobs = [(mod_path, int(cuts[k]), int(cuts[k + 1]), os.path.join(tmp, f"part{k}.mp4")) for k in range(procs)]
    with Pool(procs) as pool: parts = pool.map(_worker, jobs)
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    raw = os.path.join(tmp, "raw.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", audio_wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", raw], check=True)
    sys.path.insert(0, os.path.join(ROOT, "pipeline")); import clean_meta
    clean_meta.clean(raw, out); return out
