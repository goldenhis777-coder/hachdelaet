"""Монтаж выпуска канала о рынках по озвучке (audio/groups) и раскадровке PLAN (episodes/<ep>/plan.py).
    python3 pipeline/markets_render.py <ep_dir> <img_dir> <out_dir> [сцены через запятую]   → <out>/scene_NN.mp4
    python3 pipeline/markets_render.py <ep_dir> <img_dir> <out_dir> --final                 → <out>/final.mp4 (склейка + звук)"""
import json, os, sys, math, subprocess, importlib.util
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
from mk import chart as C, layers as L

W, H, FPS, GAP, LEAD = 1920, 1080, 30, 0.6, 0.5
EP, IMG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)


# ---------------- тайминги из озвучки ----------------
def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)


SC = json.load(open(os.path.join(EP, "scenes.json")))
G = sorted(os.listdir(os.path.join(EP, "audio", "groups")))
scene_t, line_t, WORDS = [], {}, []
off = LEAD
for si, g in enumerate(G):
    gd = os.path.join(EP, "audio", "groups", g); r = json.load(open(os.path.join(gd, "result.json")))
    d = dur(os.path.join(gd, "voice.mp3")); scene_t.append((off, off + d))
    lines = SC[si]["lines"]; text = " ".join(lines)
    al = r.get("alignment") or {}
    chars, cst = al.get("characters") or [], al.get("character_start_times_seconds") or []
    ws = [(w["start"] + off, w["end"] + off, w["word"]) for w in r["words"]]
    WORDS += ws
    # начало каждой реплики: по символам, если выравнивание совпадает с текстом, иначе по счёту слов
    if "".join(chars) == text:
        pos = 0
        for k, ln in enumerate(lines): line_t[(si, k)] = (cst[pos] + off, pos, ln); pos += len(ln) + 1
    else:
        wi = 0
        for k, ln in enumerate(lines):
            line_t[(si, k)] = (ws[min(wi, len(ws) - 1)][0], wi, ln); wi += len(ln.split())
    line_t[(si, "words")] = ws
    off += d + GAP
TOTAL = off - GAP + 1.2


def T(si, k, sub=None, dt=0.0, nth=1):
    """Время начала реплики k сцены si (или nth-го слова, содержащего sub, внутри этой реплики). si, k — с нуля."""
    t0 = line_t[(si, k)][0]
    if sub is None: return t0 + dt
    nxt = line_t.get((si, k + 1), (scene_t[si][1],))[0]
    for s, e, w in line_t[(si, "words")]:
        if t0 - 0.05 <= s < nxt and sub.lower() in w.lower():
            nth -= 1
            if nth == 0: return s + dt
    print(f"!! нет слова «{sub}» в сцене {si + 1} реплике {k}"); return t0 + dt


# ---------------- фоны ----------------
_img_cache = {}


def img_bg(name):
    if name not in _img_cache:
        im = cv2.imread(os.path.join(IMG, name + ".png"))
        if im is None: im = cv2.imread(os.path.join(IMG, name + ".jpg"))
        im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
        s = max(W * 1.12 / im.shape[1], H * 1.12 / im.shape[0])
        im = cv2.resize(im, (round(im.shape[1] * s), round(im.shape[0] * s)), interpolation=cv2.INTER_AREA).astype(np.float32)
        # затемнение слева под тезис + общее
        g = np.clip(np.linspace(0.42, 0.92, im.shape[1]), 0, 1)[None, :, None]
        _img_cache[name] = im * g * 0.92
    return _img_cache[name]


def slats():
    x = np.arange(W)
    row = np.where((x % 26) < 22, 1.0, 0.0)[None, :, None]
    a, b = np.array([58, 35, 24], np.float32), np.array([44, 25, 17], np.float32)
    return np.broadcast_to(row * a + (1 - row) * b, (H, W, 3)).astype(np.float32).copy()


SLATS = slats()
BLACK = np.full((H, W, 3), 11, np.float32)
GREY = np.full((H, W, 3), (237, 237, 235), np.float32)


def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)


class ChartBG:
    def __init__(self, ch):
        self.ch, self.base, self.anns = ch, ch.render(), []   # anns: (t, Ann)
        self.baked_upto = -1; self.baked = self.base.copy(); self.cam = [(0, 0.5, 0.5, 1.0)]

    def add(self, t, ann): self.anns.append((t, ann)); self.anns.sort(key=lambda x: x[0])

    def camera(self, t, cx, cy, z): self.cam.append((t, cx, cy, z)); self.cam.sort(key=lambda x: x[0])

    def frame(self, t):
        # запечь все пометки, полностью появившиеся к t
        for i, (ta, a) in enumerate(self.anns):
            if i > self.baked_upto and t >= ta + a.dur:
                a.apply(self.baked, 1.0); self.baked_upto = i
            elif i > self.baked_upto: break
        # камера: каждый ключ (t, cx, cy, z) = «за 1,6 с от t плавно переехать сюда»
        ks = self.cam; i = max([j for j, k in enumerate(ks) if k[0] <= t] or [0])
        if i == 0: cx, cy, z = ks[0][1:]
        else:
            a, b = ks[i - 1], ks[i]; u = ease((t - b[0]) / 1.6)
            cx, cy, z = (a[j] + (b[j] - a[j]) * u for j in (1, 2, 3))
        z = max(1.0, z * (1 + 0.006 * (1 + math.sin(t * 0.4))))
        cw, chh = C.BW / z, C.BH / z
        x0 = min(max(0, cx * C.BW - cw / 2), C.BW - cw); y0 = min(max(0, cy * C.BH - chh / 2), C.BH - chh)
        xi, yi, wi, hi = int(x0), int(y0), int(cw), int(chh)
        img = self.baked[yi:yi + hi, xi:xi + wi]
        live = [(ta, a) for i, (ta, a) in enumerate(self.anns) if i > self.baked_upto and ta <= t < ta + a.dur]
        if live:
            img = img.copy()
            for ta, a in live: a.apply(img, ease((t - ta) / a.dur), xi, yi)
        return cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)


def kb(img, t, t0, t1, seed):
    """Ken Burns: медленный наезд и сдвиг по картинке."""
    u = (t - t0) / max(0.1, t1 - t0); z = 1.0 + 0.07 * u
    rng = np.random.default_rng(seed); dx, dy = rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.3)
    ih, iw = img.shape[:2]; cw, ch = iw / z / 1.12 * 1.0, ih / z / 1.12
    cx = iw / 2 + dx * (iw - cw) / 2 * u; cy = ih / 2 + dy * (ih - ch) / 2 * u
    x0, y0 = int(max(0, min(iw - cw, cx - cw / 2))), int(max(0, min(ih - ch, cy - ch / 2)))
    return cv2.resize(img[y0:y0 + int(ch), x0:x0 + int(cw)], (W, H), interpolation=cv2.INTER_LINEAR)


def over(fr, lay, a=1.0):
    x, y, rgba = lay
    h, w = rgba.shape[:2]
    if w <= 1: return fr
    x1, y1 = min(W, x + w), min(H, y + h); rgba = rgba[:y1 - y, :x1 - x]
    al = rgba[..., 3:4].astype(np.float32) / 255 * a
    fr[y:y1, x:x1] = fr[y:y1, x:x1] * (1 - al) + rgba[..., :3].astype(np.float32) * al
    return fr


# ---------------- плашки (субтитров снизу нет — правило владельца) ----------------
TAG = L.tag()
DISC = L.small("Не является инвестиционной рекомендацией", -30, 100, bg=(0, 0, 0, 150), fg=(230, 230, 230), size=20)
SRC = L.small("Реальный график · BTC/USD · данные Kraken", 30, 30, size=22)


from debreath import debreath
from mk.voice_chain import CHAIN as VOICE_CHAIN      # дикторская обработка (одобрена владельцем)
DEBREATH = "--keep-breaths" not in sys.argv


def voice_track(sr):
    """Озвучка всего выпуска по группам с паузами, от t=0."""
    parts = [np.zeros(int(LEAD * sr), np.float32)]
    for si, g in enumerate(G):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(EP, "audio", "groups", g, "voice.mp3"), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.float32).copy()
        if DEBREATH:       # вдохи Eleven v3 приглушаем (−20 дБ у границ фраз), длина не меняется
            a, _ = debreath(a, sr, json.load(open(os.path.join(EP, "audio", "groups", g, "result.json")))["words"])
        parts.append(a)
        target = int((scene_t[si + 1][0] if si + 1 < len(scene_t) else TOTAL) * sr)
        cur = sum(len(p) for p in parts)
        parts.append(np.zeros(max(0, target - cur), np.float32))
    return np.concatenate(parts)


# ---------------- ведущий (Veo, губы подогнаны под озвучку) ----------------
HOST = None
if os.path.exists(os.path.join(EP, "host.json")) and "--final" not in sys.argv:
    from mk import host as HM
    HOST = HM.HostTrack(json.load(open(os.path.join(EP, "host.json"))), IMG.rstrip("/") + "_host", voice_track(HM.SR))


# ---------------- раскадровка ----------------
spec = importlib.util.spec_from_file_location("plan", os.path.join(EP, "plan.py"))
plan = importlib.util.module_from_spec(spec)
plan.T, plan.C, plan.L, plan.ChartBG, plan.scene_t = T, C, L, ChartBG, scene_t
spec.loader.exec_module(plan)
SHOTS = plan.build()   # [{"t": start, "bg": ("host",)|("img", name)|("chart", ChartBG)|("black",)|("slats",)|("grey",), "over": [(t_in, t_out|None, layer)], "chart_label": bool}]
SHOTS.sort(key=lambda s: s["t"])


def render_scene(si):
    t0, t1 = (0.0 if si == 0 else scene_t[si][0] - GAP / 2), (scene_t[si + 1][0] - GAP / 2 if si + 1 < len(scene_t) else TOTAL)
    out = os.path.join(OUT, f"scene_{si + 1:02d}.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    f0, f1 = round(t0 * FPS), round(t1 * FPS)
    for fi in range(f0, f1):
        t = fi / FPS
        idx = max([i for i, s in enumerate(SHOTS) if s["t"] <= t] or [0]); sh = SHOTS[idx]
        tn = SHOTS[idx + 1]["t"] if idx + 1 < len(SHOTS) else TOTAL
        k = sh["bg"]
        if k[0] == "host": fr = HOST.frame(t) if HOST and HOST.has(t) else kb(img_bg("calm_desk"), t, sh["t"], tn, idx)
        elif k[0] == "img": fr = kb(img_bg(k[1]), t, sh["t"], tn, idx)
        elif k[0] == "chart": fr = k[1].frame(t)
        elif k[0] == "black": fr = BLACK.copy()
        elif k[0] == "slats": fr = SLATS.copy()
        else: fr = GREY.copy()
        for ti, to, lay in sh.get("over", []):
            to = to if to is not None else tn
            if ti <= t < to: fr = over(fr, lay, ease((t - ti) / 0.25))
        if k[0] == "chart": fr = over(fr, SRC)
        fr = over(fr, TAG); fr = over(fr, DISC)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait()
    print(f"сцена {si + 1}: {t1 - t0:.1f} c → {out}", flush=True)


def final():
    sr = 44100; a = voice_track(sr)
    open(os.path.join(OUT, "voice.f32"), "wb").write(a.tobytes())
    lst = os.path.join(OUT, "list.txt")
    open(lst, "w").write("".join(f"file 'scene_{i + 1:02d}.mp4'\n" for i in range(len(G))))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", os.path.join(OUT, "voice.f32"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", VOICE_CHAIN, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
                    os.path.join(OUT, "final.mp4")], check=True)
    print("final:", os.path.join(OUT, "final.mp4"))


if __name__ == "__main__":
    if "--final" in sys.argv: final()
    elif "--info" in sys.argv:
        print(f"всего {TOTAL:.1f} c"); [print(i + 1, f"{a:.1f}–{b:.1f}") for i, (a, b) in enumerate(scene_t)]
    else:
        ids = [int(x) - 1 for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else range(len(G))
        for si in ids: render_scene(si)
