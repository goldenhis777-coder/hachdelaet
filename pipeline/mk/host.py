"""Ведущий из Veo с попаданием губ в нашу озвучку.

Veo не умеет говорить чужим голосом, но умеет сказать заданный текст своим голосом с точными губами.
Поэтому: каждый кусок реплики (≤ ~5,5 с) Veo проговаривает тем же текстом → мы выравниваем его речь
с речью Андрея (MFCC + DTW) и перекладываем кадры Veo по времени так, чтобы губы шли под нашу озвучку.
Звук Veo выбрасывается.

    build_chunks(shots, words, total)  → куски [{id, shot, d0, d1, a0, a1, text}]
    veo_job(chunks, start_image, out_dir) → задание для pipeline/royal.py
    HostTrack(chunks, clip_dir, voice_f32).frame(t) → кадр 1920×1080 float32 RGB
"""
import os, json, subprocess
import numpy as np, cv2
from scipy.fft import dct

W, H = 1920, 1080
MAXD, MIND = 5.5, 1.2
PUNCT_END, PUNCT_ANY = ".?!", ".?!,:;—…"


# ---------------- куски ----------------
def build_chunks(shots, words, total):
    out = []
    for i, s in enumerate(shots):
        if s["bg"][0] != "host": continue
        ts, te = s["t"], (shots[i + 1]["t"] if i + 1 < len(shots) else total)
        ws = [w for w in words if ts - 0.05 <= w[0] < te]
        groups, cur = [], []
        for w in ws:
            if cur and w[1] - cur[0][0] > MAXD:
                ends = [k for k, x in enumerate(cur) if x[2][-1:] in PUNCT_END and x[1] - cur[0][0] >= 1.5]
                j = max(ends or [k for k, x in enumerate(cur) if x[2][-1:] in PUNCT_ANY and x[1] - cur[0][0] >= 1.5] or [len(cur) - 1])
                groups.append(cur[:j + 1]); cur = cur[j + 1:]
            cur.append(w)
            if w[2][-1:] in PUNCT_END and w[1] - cur[0][0] >= 3.5: groups.append(cur); cur = []
        if cur: groups.append(cur)
        # хвосты короче MIND — к соседу
        k = 0
        while k < len(groups):
            g = groups[k]
            if len(groups) > 1 and g[-1][1] - g[0][0] < MIND:
                if k > 0: groups[k - 1] += g
                else: groups[1] = g + groups[1]
                groups.pop(k); continue
            k += 1
        for k, g in enumerate(groups):
            d0 = ts if k == 0 else g[0][0] - 0.08
            out.append(dict(id=f"h{len(out) + 1:02d}", shot=i, d0=d0, a0=g[0][0], a1=g[-1][1], text=" ".join(x[2] for x in g)))
        for a, b in zip(out[-len(groups):], out[-len(groups) + 1:]): a["d1"] = b["d0"]
        out[-1]["d1"] = te
    return out


PROMPT = ("Static locked-off camera, medium shot. The man in the image sits at his desk in a dark cozy studio and talks "
          "directly to the camera in Russian, like a calm, confident YouTube finance host. He starts speaking immediately "
          "and speaks quickly, at an energetic fast pace like a fast-talking YouTuber, without long pauses, clearly articulating every word. He says in Russian: \"{text}\" "
          "After he finishes he stays silent with his mouth closed, looking at the camera. Subtle natural head movements "
          "and blinks, no big gestures, no camera movement, no zoom. Keep exactly the same face, clothes, microphone, "
          "lighting and background as in the image. Audio: only his voice, clean studio sound, no music, no other sounds. "
          "No subtitles, no captions, no on-screen text.")


def veo_job(chunks, start_image, out_dir, concurrency=3):
    return {"out_dir": out_dir, "concurrency": concurrency,
            "steps": [{"id": c["id"], "model": "veo-3.1",
                       "input": {"prompt": PROMPT.format(text=c["text"]), "aspect_ratio": "landscape", "resolution": "1080p",
                                 "duration_sec": 8, "start_image_file": start_image}} for c in chunks]}


# ---------------- звук и выравнивание ----------------
SR, HOP = 16000, 160          # 10 мс на кадр признаков


def load_audio(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def _melfb(n_fft=512, n_mels=40, fmin=60, fmax=7600, sr=SR):
    mel = lambda f: 2595 * np.log10(1 + f / 700); imel = lambda m: 700 * (10 ** (m / 2595) - 1)
    pts = imel(np.linspace(mel(fmin), mel(fmax), n_mels + 2)); bins = np.floor((n_fft + 1) * pts / sr).astype(int)
    fb = np.zeros((n_mels, n_fft // 2 + 1))
    for m in range(1, n_mels + 1):
        a, b, c = bins[m - 1], bins[m], bins[m + 1]
        if b > a: fb[m - 1, a:b] = (np.arange(a, b) - a) / (b - a)
        if c > b: fb[m - 1, b:c] = (c - np.arange(b, c)) / (c - b)
    return fb


FB = _melfb()


def feats(x):
    x = np.append(x[:1], x[1:] - 0.97 * x[:-1])
    n = 400; nf = max(1, 1 + (len(x) - n) // HOP)
    idx = np.arange(n)[None, :] + HOP * np.arange(nf)[:, None]
    fr = np.pad(x, (0, n))[idx] * np.hamming(n)
    p = np.abs(np.fft.rfft(fr, 512)) ** 2
    lm = np.log(p @ FB.T + 1e-8)
    c = dct(lm, type=2, norm="ortho", axis=1)[:, 1:14]
    d = np.gradient(c, axis=0)
    f = np.hstack([c, d])
    return (f - f.mean(0)) / (f.std(0) + 1e-6)


def speech_span(x, sr=SR):
    """Начало и конец речи по энергии (с)."""
    e = np.sqrt(np.convolve(x ** 2, np.ones(320) / 320, "same"))[::HOP]
    db = 20 * np.log10(e + 1e-9); thr = max(db.max() - 20, np.percentile(db, 10) + 10)
    m = np.r_[False, db > thr, False]; d = np.diff(m.astype(int)); st, en = np.where(d == 1)[0], np.where(d == -1)[0]
    keep = [(a, b) for a, b in zip(st, en) if b - a >= 8]          # отбрасываем щелчки и вдохи короче 80 мс
    on = np.array([x for a, b in keep for x in (a, b - 1)], int)
    if len(on) == 0: return 0.0, len(x) / sr
    return max(0, on[0] - 3) * HOP / sr, min(len(e), on[-1] + 3) * HOP / sr


def dtw(a, b):
    """DTW с ограничением наклона 1/2…2 (шаги (1,1), (1,2), (2,1)). Возвращает путь [(i, j)]."""
    N, M = len(a), len(b)
    c = 1 - (a @ b.T) / (np.linalg.norm(a, axis=1)[:, None] * np.linalg.norm(b, axis=1)[None, :] + 1e-9)
    INF = 1e18; D = np.full((N, M), INF); S = np.zeros((N, M), np.int8)
    D[0, 0] = c[0, 0]
    for i in range(1, N):
        o1 = np.full(M, INF); o1[1:] = D[i - 1, :-1] + c[i, 1:]
        o2 = np.full(M, INF); o2[2:] = D[i - 1, :-2] + c[i, 1:-1] + c[i, 2:]
        o3 = np.full(M, INF)
        if i >= 2: o3[1:] = D[i - 2, :-1] + c[i - 1, 1:] + c[i, 1:]
        st = np.stack([o1, o2, o3]); S[i] = st.argmin(0); D[i] = st.min(0)
    i, j = N - 1, M - 1
    if D[i, j] >= INF:   # конец недостижим из-за наклона — берём лучшую достижимую клетку в последней строке
        j = int(D[i].argmin())
    path = [(i, j)]
    while i > 0 and j > 0:
        s = S[i, j]
        if s == 0: i, j = i - 1, j - 1
        elif s == 1: path.append((i, j - 1)); i, j = i - 1, j - 2
        else: path.append((i - 1, j)); i, j = i - 2, j - 1
        path.append((max(i, 0), max(j, 0)))
    return path[::-1]


def align(a_wav, v_wav):
    """Отображение времени речи Андрея → время речи Veo (оба от начала речи), массив с шагом 10 мс."""
    fa, fv = feats(a_wav), feats(v_wav)
    path = dtw(fa, fv)
    m = np.zeros(len(fa)); cnt = np.zeros(len(fa))
    for i, j in path: m[i] += j; cnt[i] += 1
    ok = cnt > 0; m[ok] /= cnt[ok]
    m = np.interp(np.arange(len(fa)), np.where(ok)[0], m[ok])
    k = 9; m = np.convolve(np.pad(m, k // 2, mode="edge"), np.ones(k) / k, "valid")
    m = np.maximum.accumulate(m)
    return m * HOP / SR


# ---------------- дорожка ведущего ----------------
class HostTrack:
    def __init__(self, chunks, clip_dir, voice, zoom=((1.25, 0.0, 0.02), (1.42, 0.08, 0.0))):
        """voice: озвучка всего выпуска (float32 моно 16 кГц, от t=0). zoom: (масштаб, x0, y0) — чередуются по кускам."""
        self.chunks = [c for c in chunks if os.path.exists(os.path.join(clip_dir, c["id"] + ".mp4"))]
        self.dir, self.voice, self.zoom = clip_dir, voice, zoom
        self.maps, self.cap, self.cur = {}, None, None
        g = np.ones(W, np.float32); n = int(W * 0.55); g[:n] = np.linspace(0.42, 1.0, n)
        self.grad = g[None, :, None]

    def has(self, t): return self.chunk(t) is not None

    def chunk(self, t):
        for k, c in enumerate(self.chunks):
            if c["d0"] <= t < c["d1"]: return k
        return None

    def prep(self, k):
        if k in self.maps: return self.maps[k]
        c = self.chunks[k]; p = os.path.join(self.dir, c["id"] + ".mp4")
        vw = load_audio(p); vs, ve = speech_span(vw)
        a = self.voice[int(c["a0"] * SR):int(c["a1"] * SR)]
        m = align(a, vw[int(vs * SR):int(ve * SR)])
        cap = cv2.VideoCapture(p); fps = cap.get(cv2.CAP_PROP_FPS) or 24; n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); cap.release()
        rate = (ve - vs) / max(0.3, c["a1"] - c["a0"])
        print(f"   {c['id']}: речь Veo {ve - vs:.2f} с / наша {c['a1'] - c['a0']:.2f} с (×{rate:.2f})", flush=True)
        self.maps[k] = dict(m=m, vs=vs, ve=ve, fps=fps, n=n, path=p)
        return self.maps[k]

    def vtime(self, k, t):
        c, M = self.chunks[k], self.prep(k)
        if t < c["a0"]: v = M["vs"] - (c["a0"] - t)
        elif t > c["a1"]: v = M["vs"] + M["m"][-1] + (t - c["a1"])
        else: v = M["vs"] + np.interp((t - c["a0"]) / (HOP / SR), np.arange(len(M["m"])), M["m"])
        return min(max(v, 0.0), (M["n"] - 1) / M["fps"])

    def read(self, k, fi):
        """Кадр fi клипа k; кадры читаются по порядку, последние держим в кэше."""
        M = self.maps[k]
        if self.cur is None or self.cur[0] != k or fi < self.cur[1] - 3:
            if self.cap: self.cap.release()
            self.cap = cv2.VideoCapture(M["path"]); self.cur = [k, -1, {}]
        while self.cur[1] < fi:
            ok, f = self.cap.read()
            if not ok: break
            self.cur[1] += 1; self.cur[2][self.cur[1]] = f; self.cur[2].pop(self.cur[1] - 4, None)
        return self.cur[2].get(fi, self.cur[2].get(self.cur[1]))

    def frame(self, t):
        k = self.chunk(t)
        return self.frame_v(k, float(self.vtime(k, t)))

    def inv(self, k, w):
        """Время Veo от начала его речи (с) → время нашей озвучки от начала куска (с)."""
        M = self.prep(k); m = M["m"]
        return float(np.interp(w, m, np.arange(len(m)) * HOP / SR))

    def frame_v(self, k, vt):
        """Кадр клипа k в момент vt (с) клипа — без перестановки времени."""
        M = self.prep(k); vt = min(max(vt, 0.0), (M["n"] - 1) / M["fps"])
        v = vt * M["fps"]; i0 = min(int(v), M["n"] - 1); a = np.float32(v - i0)
        f0 = self.read(k, i0).astype(np.float32)
        if a > 0.05 and i0 + 1 < M["n"]:
            f1 = self.read(k, i0 + 1).astype(np.float32); f0 = f0 * (1 - a) + f1 * a
        f = cv2.cvtColor(f0, cv2.COLOR_BGR2RGB)
        if f.shape[1] != W: f = cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)
        z, x0, y0 = self.zoom[k % len(self.zoom)]
        cw, ch = W / z, H / z
        M2 = np.float32([[z, 0, -x0 * W * z], [0, z, -y0 * H * z]])
        f = cv2.warpAffine(f, M2, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        return f * self.grad
