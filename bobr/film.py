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

def music(dur, bpm=96, vol=.045, seed=1):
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


def mix(voice_wav, dur, events, out_wav, music_vol=.045):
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


# ---------------- лапа бобра: пишет мелом, режет зарубки ----------------
FUR = (150, 90, 52); FUR_D = (112, 64, 34); RED = (216, 44, 40); RED_D = (160, 28, 26)
TIP = (110, 110)                                                    # кончик инструмента в спрайте лапы


@lru_cache(None)
def paw_sprite(tool="chalk"):
    """лапа в клетчатом рукаве входит в кадр снизу справа; кончик мела/стамески — в TIP"""
    Wd = 1000; im = Image.new("RGBA", (Wd, Wd), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tx, ty = TIP; dx, dy = .7071, .7071; nx, ny = .7071, -.7071
    P = lambda a, b=0: (tx + dx * a + nx * b, ty + dy * a + ny * b)
    sh = Image.new("L", im.size, 0); ds = ImageDraw.Draw(sh)                                  # тень на доске
    ds.polygon([P(150, 82), P(1400, 82), P(1400, -82), P(150, -82)], fill=90); ds.ellipse([P(120)[0] - 70, P(120)[1] - 70, P(120)[0] + 70, P(120)[1] + 70], fill=90)
    shadow = Image.new("RGBA", im.size, (20, 12, 6, 0)); shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(14)))
    im.alpha_composite(shadow, (16, 22)); d = ImageDraw.Draw(im)
    if tool == "chalk":
        d.line([P(-4), P(84)], fill=INK + (255,), width=30); d.line([P(0), P(80)], fill=(244, 244, 236, 255), width=22)
        d.ellipse([tx - 13, ty - 13, tx + 13, ty + 13], fill=INK + (255,)); d.ellipse([tx - 9, ty - 9, tx + 9, ty + 9], fill=(244, 244, 236, 255))
    else:                                                                                     # стамеска
        d.line([P(60), P(170)], fill=INK + (255,), width=34); d.line([P(64), P(166)], fill=(178, 122, 74, 255), width=26)
        d.polygon([P(-2, -12), P(-2, 12), P(66, 9), P(66, -9)], fill=(186, 190, 196, 255), outline=INK + (255,)); d.line([P(0, -12), P(0, 12)], fill=INK + (255,), width=4)
    sleeve = [P(170, 80), P(1400, 80), P(1400, -80), P(170, -80)]
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon(sleeve, fill=255)
    lay = Image.new("RGBA", im.size, RED + (255,)); dl = ImageDraw.Draw(lay)
    for k in range(-40, 40):                                                                  # крупная клетка
        a = k * 46
        dl.line([P(a, -200), P(a, 200)], fill=(40, 14, 14, 150), width=18); dl.line([P(-200, a), P(1600, a)], fill=(40, 14, 14, 150), width=18)
    im.paste(lay, (0, 0), m); d = ImageDraw.Draw(im)
    d.line([P(170, 80), P(1400, 80)], fill=INK + (255,), width=6); d.line([P(170, -80), P(1400, -80)], fill=INK + (255,), width=6)
    d.polygon([P(166, 86), P(232, 86), P(232, -86), P(166, -86)], fill=RED_D + (255,), outline=INK + (255,)); d.line([P(166, 86), P(166, -86)], fill=INK + (255,), width=6)
    c = P(118); d.ellipse([c[0] - 74, c[1] - 66, c[0] + 74, c[1] + 66], fill=INK + (255,)); d.ellipse([c[0] - 68, c[1] - 60, c[0] + 68, c[1] + 60], fill=FUR + (255,))
    d.ellipse([c[0] - 10, c[1] - 6, c[0] + 60, c[1] + 54], fill=FUR_D + (255,))
    for b in (-46, -12, 22):                                                                  # пальцы обхватывают инструмент
        f = P(62, b); d.ellipse([f[0] - 25, f[1] - 25, f[0] + 25, f[1] + 25], fill=INK + (255,)); d.ellipse([f[0] - 20, f[1] - 20, f[0] + 20, f[1] + 20], fill=FUR + (255,))
    t_ = P(96, 58); d.ellipse([t_[0] - 24, t_[1] - 22, t_[0] + 24, t_[1] + 22], fill=INK + (255,)); d.ellipse([t_[0] - 19, t_[1] - 17, t_[0] + 19, t_[1] + 17], fill=FUR + (255,))
    return im


@lru_cache(None)
def paw_scaled(tool, k):
    spr = paw_sprite(tool); return spr if k == 1 else spr.resize((int(spr.width * k), int(spr.height * k)), Image.LANCZOS)


def draw_paw(dst, pos, tool="chalk", k=1.4):
    """лапа бобра: кончик инструмента в pos; k — крупность (1.4 для крупного плана доски/бревна)"""
    if pos is None: return
    spr = paw_scaled(tool, k); dst.alpha_composite(spr, (int(pos[0] - TIP[0] * k), int(pos[1] - TIP[1] * k)))


class Write:
    """строка мелом рукой бобра: кончик мела идёт по строке"""
    def __init__(s, t0, text, x, y, size=90, dur=None, anchor="lm"):
        s.t0, s.text, s.x, s.y, s.size, s.anchor = t0, text, x, y, size, anchor
        s.spr = chalk_sprite(text, size); s.dur = dur or min(1.6, .07 * len(text) + .25); s.t1 = s.t0 + s.dur
        s.left = x if anchor == "lm" else x - s.spr.width / 2

    def draw(s, img, t): chalk(img, t, s.t0, s.text, s.x, s.y, s.size, s.dur, s.anchor)

    def full(s, img, k=1., dx=0, dy=0):
        """строка целиком (для общего плана): масштаб k вокруг (dx,dy)"""
        spr = s.spr if k == 1 else s.spr.resize((int(s.spr.width * k), int(s.spr.height * k)), Image.LANCZOS)
        img.alpha_composite(spr, (int(dx + s.left * k), int(dy + s.y * k - spr.height / 2)))

    def tip(s, t):
        u = ease((t - s.t0) / s.dur); return (s.left + 10 + (s.spr.width - 20) * u, s.y + 6 + 7 * math.sin(t * 38) - 10 * abs(math.sin(t * 9)))


class PawTrack:
    """путь лапы по списку действий [(t0, t1, tip_fn)]: вход из-за кадра, переезд между строками, уход"""
    def __init__(s, acts, off=(780, 760), glide=1.3):
        s.a = sorted(acts, key=lambda x: x[0]); s.off = off; s.glide = glide

    def pos(s, t):
        a = s.a
        for i, (t0, t1, fn) in enumerate(a):
            if t0 <= t <= t1: return fn(t)
            nxt = a[i + 1] if i + 1 < len(a) else None
            if t1 < t and (nxt is None or t < nxt[0]):
                p1 = fn(t1)
                if nxt is not None and nxt[0] - t1 < s.glide:                    # переезд к следующей строке
                    p2 = nxt[2](nxt[0]); u = ease((t - t1) / (nxt[0] - t1))
                    return (p1[0] + (p2[0] - p1[0]) * u, p1[1] + (p2[1] - p1[1]) * u - 40 * math.sin(math.pi * u))
                u = ease((t - t1) / .4)                                         # уход
                return None if u >= 1 else (p1[0] + s.off[0] * u, p1[1] + s.off[1] * u)
        t0, _, fn = a[0]
        if t0 - .4 <= t < t0:                                                   # вход
            p = fn(t0); u = 1 - ease((t - t0 + .4) / .4); return (p[0] + s.off[0] * u, p[1] + s.off[1] * u)
        for i in range(1, len(a)):
            t0, _, fn = a[i]; pt1 = a[i - 1][1]
            if t0 - pt1 >= s.glide and t0 - .4 <= t < t0:
                p = fn(t0); u = 1 - ease((t - t0 + .4) / .4); return (p[0] + s.off[0] * u, p[1] + s.off[1] * u)
        return None


@lru_cache(None)
def carved_sprite(text, size=150):
    """вырезанная на бревне надпись: тёмный паз + светлая кромка"""
    f = font("Nunito.ttf", size, 900); l, t, r, b = f.getbbox(text); pad = 12
    im = Image.new("RGBA", (r - l + 2 * pad + 6, b - t + 2 * pad + 6), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((pad - l + 4, pad - t + 4), text, font=f, fill=(232, 192, 140, 255)); d.text((pad - l, pad - t), text, font=f, fill=(86, 50, 26, 255))
    return im


def notch(img, x, y, s=1.):
    d = ImageDraw.Draw(img); h = 70 * s; w_ = 22 * s
    d.polygon([(x - w_, y), (x + w_, y), (x, y + h)], fill=(86, 50, 26, 255)); d.line([(x + w_, y), (x + 2, y + h)], fill=(232, 192, 140, 255), width=4)


@lru_cache(None)
def notif(title, letter, color, amount="−300 ₽", sub="подписка · каждый месяц", amount_col=(196, 30, 34)):
    """карточка (как уведомление в телефоне): списание/доход/расход, без логотипов"""
    w_, h_ = 660, 108; im = Image.new("RGBA", (w_ + 16, h_ + 18), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 12, w_ + 8, h_ + 12], 24, fill=(30, 40, 60, 70))
    d.rounded_rectangle([0, 0, w_, h_], 24, fill=(255, 255, 255, 255), outline=INK + (255,), width=4)
    d.ellipse([22, 18, 94, 90], fill=color + (255,), outline=INK + (255,), width=3)
    d.text((58, 55), letter, font=font("Nunito.ttf", 38, 900), fill=(255, 255, 255, 255), anchor="mm")
    d.text((118, 40), title, font=font("Nunito.ttf", 36, 800), fill=INK + (255,), anchor="lm")
    d.text((118, 78), sub, font=font("Nunito.ttf", 22, 600), fill=(120, 120, 128, 255), anchor="lm")
    d.text((w_ - 24, 54), amount, font=font("Nunito.ttf", 40, 900), fill=tuple(amount_col) + (255,), anchor="rm")
    return im


@lru_cache(None)
def phone_sprite(sender, text, clock="9:40"):
    """крупно телефон с сообщением (без логотипов мессенджеров)"""
    w_, h_ = 560, 1000; im = Image.new("RGBA", (w_ + 30, h_ + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([18, 22, w_ + 18, h_ + 22], 70, fill=(20, 14, 10, 90))
    d.rounded_rectangle([0, 0, w_, h_], 70, fill=(34, 36, 44, 255), outline=INK + (255,), width=6)
    d.rounded_rectangle([24, 24, w_ - 24, h_ - 24], 50, fill=(236, 240, 246, 255))
    d.rounded_rectangle([w_ / 2 - 70, 40, w_ / 2 + 70, 72], 16, fill=(34, 36, 44, 255))
    d.text((60, 110), clock, font=font("Nunito.ttf", 34, 800), fill=INK + (255,), anchor="lm")
    d.rectangle([24, 150, w_ - 24, 250], fill=(255, 255, 255, 255)); d.line([(24, 250), (w_ - 24, 250)], fill=(210, 214, 222, 255), width=3)
    d.ellipse([50, 168, 114, 232], fill=(120, 130, 150, 255)); d.text((82, 200), sender[0], font=font("Nunito.ttf", 34, 900), fill=(255, 255, 255, 255), anchor="mm")
    d.text((134, 200), sender, font=font("Nunito.ttf", 34, 800), fill=INK + (255,), anchor="lm")
    f = font("Nunito.ttf", 40, 700); words = text.split(); rows = [""]
    for wd in words:
        if f.getlength((rows[-1] + " " + wd).strip()) > 360: rows.append(wd)
        else: rows[-1] = (rows[-1] + " " + wd).strip()
    bh = 40 + 52 * len(rows); d.rounded_rectangle([50, 300, 470, 300 + bh], 30, fill=(255, 255, 255, 255), outline=(200, 204, 214, 255), width=3)
    for i, rtx in enumerate(rows): d.text((80, 340 + 52 * i), rtx, font=f, fill=INK + (255,), anchor="lm")
    d.text((450, 300 + bh - 22), clock, font=font("Nunito.ttf", 22, 600), fill=(140, 140, 150, 255), anchor="rm")
    return im.rotate(-4, Image.BICUBIC, expand=True)


def snow(img, t, n=90, seed=7):
    """зима: холодный оттенок и падающий снег поверх кадра"""
    lay = Image.new("RGBA", img.size, (190, 214, 236, 70)); d = ImageDraw.Draw(lay); rng = np.random.default_rng(seed)
    xs = rng.uniform(0, W, n); sp = rng.uniform(60, 140, n); ph = rng.uniform(0, H, n); rs = rng.uniform(3, 7, n)
    for x, v, p, r in zip(xs, sp, ph, rs):
        y = (p + v * t) % (H + 40) - 20; xx = x + 18 * math.sin(t * .8 + p)
        d.ellipse([xx - r, y - r, xx + r, y + r], fill=(255, 255, 255, 230))
    img.alpha_composite(lay)
