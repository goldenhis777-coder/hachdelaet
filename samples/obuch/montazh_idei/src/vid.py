"""Видеопробы 12 идей монтажа на материале выпуска 2."""
import sys, os, subprocess, math
sys.path.insert(0, "/tmp/mi")
sys.path.insert(0, "/home/claude/hachdelaet/pipeline/mk")
from lib import *
import cv2

FPS = 30; SR = 48000; W, H = 1920, 1080
VOUT = f"{OUT}/video"; os.makedirs(VOUT, exist_ok=True)
TMP = "/tmp/mi/vtmp"; os.makedirs(TMP, exist_ok=True)
TITLES = {1: "Текст за головой", 2: "Наезд на ключевом слове", 3: "Графика из жеста", 4: "Звук впереди картинки (J-cut)",
          5: "Ритм по смыслу", 6: "Смена формата каждые 20–40 с", 7: "Склейка по движению", 8: "Тишина перед ответом",
          9: "Звуковой подъём перед раскрытием", 10: "Живой счётчик счёта", 11: "Холодное открытие", 12: "Запись экрана биржи (заглушка)"}


# ---------------- чтение ----------------
def read_video(src, t0, n, vf=None, rgba=False, pre=None):
    ch = 4 if rgba else 3
    v = f"fps={FPS}" + (f",{vf}" if vf else "")
    cmd = ["ffmpeg", "-v", "error", *(pre or []), "-ss", f"{max(0, t0):.4f}", "-i", src, "-vf", v, "-frames:v", str(n),
           "-f", "rawvideo", "-pix_fmt", "rgba" if rgba else "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    last = None
    for i in range(n):
        b = p.stdout.read(W * H * ch)
        if len(b) < W * H * ch:
            if last is None: last = np.zeros((H, W, ch), np.uint8)
            yield last; continue
        last = np.frombuffer(b, np.uint8).reshape(H, W, ch); yield last
    p.stdout.close(); p.wait()


def final_frames(t0, n):
    return read_video(FINAL, t0, n)


def hg_full(hs0, n):
    """HeyGen целиком, 30 к/с, с LUT."""
    return read_video(HEYGEN, hs0, n, vf=f"lut3d=file={LUT}:interp=tetrahedral")


def crop_zoom(fr, crop, z=1.0):
    rx, ry, nw, nh = crop_rect(crop, W, H, z)
    M = np.float32([[W / nw, 0, -rx * W / nw], [0, H / nh, -ry * H / nh]])
    return cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def ov_frames(piece, t_rel0, n):
    return read_video(f"{OVL}/{piece}.mov", t_rel0, n, rgba=True)


def over(base, rgba, xy=(0, 0)):
    """Альфа-наложение numpy RGBA (или PIL) на base (uint8 RGB), в позицию xy."""
    if isinstance(rgba, Image.Image): rgba = np.asarray(rgba.convert("RGBA"))
    x, y = int(xy[0]), int(xy[1]); h, w = rgba.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return base
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] / 255.0
    out = base.copy()
    out[y0:y1, x0:x1] = (src[..., :3] * a + out[y0:y1, x0:x1].astype(np.float32) * (1 - a)).astype(np.uint8)
    return out


def ease(t):        # ease-in-out cubic
    t = min(1, max(0, t)); return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out(t):
    t = min(1, max(0, t)); return 1 - (1 - t) ** 3


def ease_in(t):
    t = min(1, max(0, t)); return t ** 3


# ---------------- звук ----------------
_AUD = {}


def final_audio(t0, dur):
    key = (round(t0, 3), round(dur, 3))
    if key not in _AUD:
        p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.4f}", "-t", f"{dur:.4f}", "-i", FINAL, "-ac", "2", "-ar", str(SR),
                            "-f", "f32le", "-"], capture_output=True).stdout
        a = np.frombuffer(p, np.float32).reshape(-1, 2).copy()
        n = int(round(dur * SR))
        if len(a) < n: a = np.vstack([a, np.zeros((n - len(a), 2), np.float32)])
        _AUD[key] = a[:n]
    return _AUD[key].copy()


def fade(a, ms=12):
    k = int(SR * ms / 1000)
    if len(a) > 2 * k:
        r = np.linspace(0, 1, k, dtype=np.float32)[:, None]
        a[:k] *= r; a[-k:] *= r[::-1]
    return a


def silence(d):
    return np.zeros((int(round(d * SR)), 2), np.float32)


# ---------------- плашка «ИДЕЯ NN · …» ----------------
_BADGE = {}


def badge(n, label):
    key = (n, label)
    if key in _BADGE: return _BADGE[key]
    kind = {"БЫЛО": ((70, 76, 88), (255, 255, 255)), "СТАЛО": (TEAL, (255, 255, 255))}.get(label, (VIOLET, (255, 255, 255)))
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    f1, f2 = inter(22, 700), mont(26, 800)
    s1 = f"ИДЕЯ {n:02d} · {label}"; s2 = TITLES[n]
    w1 = spaced_w(tmp, s1, f1, 1.5) + 32; w2 = tw(tmp, s2, f2)
    Wd = int(max(w1, w2) + 40); Hd = 104; M = 30
    im = Image.new("RGBA", (Wd + 2 * M, Hd + 2 * M), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (10, 20, 40, 0)); ImageDraw.Draw(sh).rounded_rectangle((M, M + 6, M + Wd, M + Hd + 6), 20, fill=(10, 20, 40, 80))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((M, M, M + Wd, M + Hd), 20, fill=(255, 255, 255, 245))
    pill(d, (M + 20, M + 14), s1, f1, kind[0], kind[1], padx=14, pady=6, sp=1.5)
    d.text((M + 20, M + 58), s2, font=f2, fill=INK)
    arr = np.asarray(im); _BADGE[key] = (arr, M)
    return _BADGE[key]


def put_badge(fr, n, label, bottom=960):
    arr, M = badge(n, label)
    return over(fr, arr, (36 - M, bottom - (arr.shape[0] - 2 * M) - M))


# ---------------- запись ----------------
def loud_gain(a, target=-14.0):
    """Гейн до target LUFS (ffmpeg ebur128 по интегральной громкости)."""
    p = f"{TMP}/lm.wav"; write_wav(p, a)
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", p, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    import re
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    I = float(m[-1]) if m else target
    return 10 ** ((target - I) / 20) if I > -70 else 1.0


def write_wav(path, a):
    import wave
    x = (np.clip(a, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes())


X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", "60", "-profile:v", "high"]


def encode(name, frames, audio, nframes, loud=True, outdir=None):
    """frames — итератор uint8 RGB кадров; audio — float32 [n,2]."""
    n_a = int(round(nframes / FPS * SR))
    if len(audio) < n_a: audio = np.vstack([audio, silence((n_a - len(audio)) / SR)])
    audio = audio[:n_a]
    if loud and np.abs(audio).max() > 1e-4:
        audio = audio * loud_gain(audio)
        pk = np.abs(audio).max()
        if pk > 0.89: audio = audio * (0.89 / pk)        # потолок −1 dBFS
    wav = f"{TMP}/{name}.wav"; write_wav(wav, audio)
    out = f"{outdir or VOUT}/{name}.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, *X264, "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-frames:v", str(nframes), "-shortest", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    k = 0
    for fr in frames:
        if k >= nframes: break
        p.stdin.write(np.ascontiguousarray(fr, np.uint8).tobytes()); k += 1
    while k < nframes:
        p.stdin.write(np.ascontiguousarray(fr, np.uint8).tobytes()); k += 1
    p.stdin.close(); p.wait()
    return out
