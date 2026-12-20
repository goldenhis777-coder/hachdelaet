"""Сборка ролика «Рынков» в новом формате (Макс Рублёв, монтаж как у Артемьева) по beats.json + озвучке.

    python3 pipeline/mk/lazy_ep.py episodes/<ep> heygen-audio          # audio/heygen_host.mp3 + heygen_cuts.json (только ведущий)
    python3 pipeline/mk/lazy_ep.py episodes/<ep> render <out_dir> [--only 3,4] [--still]   # куски → out_dir/p_NNN.mp4
    python3 pipeline/mk/lazy_ep.py episodes/<ep> final <out_dir>         # склейка + звук → out_dir/final.mp4

Входы: beats.json (кадр каждой реплики: kind host/news/tv/card/stock/tg, pre — пауза до реплики под заставку/клип),
audio/result_final.json + audio/voice_final.wav (pipeline/group_mix.py), shots.json (что именно показать в каждой вставке),
heygen.mp4 + heygen_meta.json (pipeline/mk/heygen_ingest.py; до этого ведущий — фото с медленным наездом, --still).
Время реплики в голосе ↔ время в ролике: перед репликой вставляется её pre (заставка канала / главы / клип со звуком)."""
import functools, json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import lazy_fx as X
import trans as TR
import overlays as OV
from lazy_fx import W, H, ORANGE, WHITE, RED, GREEN

FPS = 30; SR = 44100
HOST_IMG = "samples/images/markets_host/maks_host.jpg"
HANDLE_PRE, HANDLE_POST, PAUSE, LEAD = 1.0, 0.4, 0.15, 0.3


# ---------------- таймлайн ----------------
def load(ep):
    beats = json.load(open(os.path.join(ep, "beats.json"), encoding="utf-8"))
    res = json.load(open(os.path.join(ep, "audio", "result_final.json"), encoding="utf-8"))
    shots = json.load(open(os.path.join(ep, "shots.json"), encoding="utf-8")) if os.path.exists(os.path.join(ep, "shots.json")) else {}
    lines = res["lines"]; assert len(lines) == len(beats), (len(lines), len(beats))
    T = res["duration_seconds"]
    # границы реплик в голосе: чуть раньше первого слова (склейка ровно на слове)
    bnd = [0.0] + [max(lines[i - 1]["end"] + 0.02, lines[i]["start"] - 0.06) for i in range(1, len(lines))] + [T]
    # правка владельца 12.12: «звук закончился, а он ещё как будто что-то говорит» → кадр ведущего кончается через 0,10 с после
    # последнего слова; тишина до следующей фразы уходит в начало вставки
    for i in range(1, len(lines)):
        if beats[i - 1]["kind"] in ("host", "tg_c") and beats[i]["kind"] not in ("host", "tg_c"):
            bnd[i] = min(bnd[i], lines[i - 1]["end"] + 0.10)
    # владелец 18.12: тишина перед заставкой главы — не дольше 0,4 с (в №6 было 0,8 с, темп проседал). Хвост главы режем до
    # 0,20 с после последнего слова, начало следующей — за 0,15 с до первого слова; тишина между ними из голоса выпадает.
    s0 = bnd[:-1].copy(); s1 = bnd[1:].copy()
    # приёмка звука №8: конец последнего слова реплики в выравнивании бывает позже звука на 0,2–0,7 с («ипотеку.» 1,2 с) →
    # «пауза 0,47 с» на деле 1,0 с, стык не ужимался, перед главой 0,6–0,9 с тишины. Конец реплики — по громкости голоса.
    E = _voice_ends(ep, lines) if os.environ.get("REAL_END", "1") == "1" else [l["end"] for l in lines]
    if os.environ.get("JOIN_GAP", "1") == "1":            # приёмка звука №7: тишина на стыке реплик > 0,5 с → ужимаем до ~0,35 с
        for i in range(1, len(lines)):
            if lines[i]["start"] - E[i - 1] > 0.5:
                s1[i - 1] = min(s1[i - 1], E[i - 1] + 0.20); s0[i] = max(s0[i], lines[i]["start"] - 0.15)
    if os.environ.get("CHAPTER_GAP", "1") == "1":
        for i in range(1, len(lines)):
            if any(pr.get("kind") == "chapter" for pr in beats[i].get("pre_list", [])):
                s1[i - 1] = min(s1[i - 1], E[i - 1] + 0.20); s0[i] = max(s0[i], lines[i]["start"] - 0.15)
    load.cuts = (s0, s1)
    return beats, res, shots, lines, bnd, T


@functools.lru_cache(4)
def _voice_rms(src, mtime):
    v = read_wav(src); k = int(0.01 * SR); n = len(v) // k
    return 20 * np.log10(np.sqrt((v[:n * k].reshape(n, k) ** 2).mean(axis=1)) + 1e-9)


def _voice_ends(ep, lines):
    """Где голос реплики реально кончился: последний кадр 10 мс громче −35 дБ от громкой речи (тот же порог, что _talk_env),
    не позже конца по выравниванию."""
    au = os.path.join(ep, "audio")
    src = os.path.join(au, "voice_chain.wav") if os.path.exists(os.path.join(au, "voice_chain.wav")) else os.path.join(au, "voice_final.wav")
    if not os.path.exists(src): return [l["end"] for l in lines]
    rms = _voice_rms(src, os.path.getmtime(src)); thr = np.percentile(rms[rms > -80], 95) - 35
    ends = []
    for l in lines:
        a, b = int(l["start"] / 0.01), min(len(rms), int((l["end"] + 0.05) / 0.01))
        on = np.where(rms[a:b] > thr)[0]
        ends.append(min(l["end"], (a + on[-1] + 1) * 0.01) if len(on) else l["end"])
    return ends


def timeline(ep):
    """Куски ролика по порядку: dict(kind, i, v0, v1 — отрезок голоса или None, dur, spec)."""
    beats, res, shots, lines, bnd, T = load(ep)
    out = []
    for i, b in enumerate(beats):
        for pre in b.get("pre_list", []):
            out.append(dict(kind=pre["kind"], i=i, v0=None, v1=None, dur=pre["dur"], spec=pre))
        s0, s1 = load.cuts
        out.append(dict(kind=b["kind"], i=i, v0=s0[i], v1=s1[i], dur=s1[i] - s0[i], spec=shots.get(str(i), {})))
        if shots.get(str(i), {}).get("tail"):              # владелец 18.12: концовка под заставку YouTube + хвост музыки
            out.append(dict(kind="end", i=i, v0=None, v1=None, dur=float(shots[str(i)]["tail"]), spec=dict(kind="end")))
    t = 0.0
    for p in out:
        p["t0"] = t; t += p["dur"]
        p["n"] = round(t * FPS) - round(p["t0"] * FPS)   # кадры от общей сетки — без накопления сдвига звука
    return out, beats, res


# ---------------- HeyGen: только ведущий ----------------
def heygen_audio(ep):
    out, beats, res = timeline(ep)
    words = res["words"]; T = res["duration_seconds"]
    au = os.path.join(ep, "audio")
    src = os.path.join(au, "voice_chain.wav") if os.path.exists(os.path.join(au, "voice_chain.wav")) else os.path.join(au, "voice_final.wav")
    v = read_wav(src)
    runs = []                                            # подряд идущие реплики ведущего — один выход
    for p in out:
        if p["kind"] not in ("host", "tg_c") or p["v0"] is None: continue
        if runs and abs(runs[-1][1] - p["v0"]) < 0.02: runs[-1][1] = p["v1"]; runs[-1][2].append(p["i"])
        else: runs.append([p["v0"], p["v1"], [p["i"]]])
    chunks = []
    for e0, e1, ls in runs:
        a = max([0.0] + [w["start"] for w in words if w["start"] <= e0 - HANDLE_PRE])
        b = min([T] + [w["end"] + .08 for w in words if w["end"] >= e1 + HANDLE_POST])
        if chunks and a - chunks[-1]["b"] < 2 * HANDLE_PRE:             # близкие выходы — одним куском (короче файл)
            chunks[-1]["b"] = max(chunks[-1]["b"], b); chunks[-1]["runs"].append((e0, e1, ls))
        else:
            chunks.append(dict(a=a, b=b, runs=[(e0, e1, ls)]))
    parts, cuts, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
    for ci, c in enumerate(chunks):
        seg = v[int(c["a"] * SR):int(c["b"] * SR)].copy(); f = int(.02 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        for e0, e1, ls in c["runs"]:
            cuts.append(dict(chunk=ci + 1, lines=ls, ep_t0=round(e0, 3), ep_t1=round(e1, 3),
                             file_t0=round(t + e0 - c["a"], 3), file_t1=round(t + e1 - c["a"], 3)))
        parts += [seg, np.zeros(int(PAUSE * SR), np.float32)]; t += len(seg) / SR + PAUSE
    host = np.concatenate(parts)
    write_wav(host, os.path.join(au, "_host.wav"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(au, "_host.wav"), "-c:a", "libmp3lame", "-b:a", "256k",
                    os.path.join(au, "heygen_host.mp3")], check=True); os.remove(os.path.join(au, "_host.wav"))
    json.dump(cuts, open(os.path.join(ep, "heygen_cuts.json"), "w"), ensure_ascii=False, indent=1)
    total = sum(p["dur"] for p in out); hs = sum(e1 - e0 for e0, e1, _ in runs)
    print(f"ролик ≈ {total / 60:.1f} мин; ведущий в кадре {hs / 60:.1f} мин ({len(runs)} выходов); файл HeyGen {len(host) / SR / 60:.2f} мин, {len(chunks)} кусков")


def read_wav(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def write_wav(x, path, ch=1):
    tmp = path + ".raw"; x.astype(np.float32).tofile(tmp)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", tmp, "-c:a", "pcm_s16le", path], check=True)
    os.remove(tmp)


# ---------------- источники кадров ----------------
class Reader:
    def __init__(self, path, start=0.0, w=W, h=H, fit="cover", rate=1.0):
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}" if fit == "cover" else f"scale={w}:{h}"
        if abs(rate - 1) > 1e-3: vf += f",setpts=PTS/{rate:.4f}"
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{max(0, start):.3f}", "-i", path, "-an", "-vf", vf + f",fps={FPS}",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.w, self.h, self.i, self.cur = w, h, -1, None

    def get(self, idx):
        while self.i < idx:
            raw = self.p.stdout.read(self.w * self.h * 3)
            if len(raw) < self.w * self.h * 3: break
            self.cur = np.frombuffer(raw, np.uint8).reshape(self.h, self.w, 3); self.i += 1
        return self.cur

    def close(self):
        try: self.p.kill()
        except Exception: pass


class Host:
    """Ведущий: ролик HeyGen (время голоса → время файла по heygen_cuts.json + offset) или фото (до HeyGen)."""
    def __init__(self, ep, still=False):
        self.ep = ep; mp4 = os.path.join(ep, "heygen.mp4")
        self.video = (not still) and os.path.exists(mp4)
        if self.video:
            self.cuts = json.load(open(os.path.join(ep, "heygen_cuts.json")))
            self.off = json.load(open(os.path.join(ep, "heygen_meta.json")))["offset"]; self.mp4 = mp4
        self.patch = None
        pj = os.path.join(ep, "host_patch.json")
        if os.path.exists(pj):                            # закрыть на фоне чужие «награды»/фигурки чистым фоном (паспорт: кнопки YouTube нельзя)
            P = json.load(open(pj)); img = cv2.cvtColor(cv2.imread(P["image"]), cv2.COLOR_BGR2RGB).astype(np.float32)
            m = np.zeros((H, W), np.float32)
            for x0, y0, x1, y1 in P["rects"]: m[y0:y1, x0:x1] = 1
            m = cv2.GaussianBlur(m, (0, 0), P.get("feather", 10))[..., None]
            self.patch = (img * m, 1 - m)
        else:
            im = Image.open(HOST_IMG).convert("RGB").resize((W, H), Image.LANCZOS); self.img = np.asarray(im); self.patch = None

    def frames(self, v0, n):
        if not self.video:
            for j in range(n): yield self.img
            return
        # кусок голоса может пересекать вырез (voice_edit delete) — тогда HeyGen читается с нового места файла
        def cut_at(t): return next((c for c in self.cuts if c["ep_t0"] - 0.05 <= t < c["ep_t1"] + 0.05 and not (c.get("cut_after") and t >= c["ep_t1"])), None)
        c = cut_at(v0)
        if c is None: raise SystemExit(f"нет куска HeyGen для t={v0:.2f}")
        rd = Reader(self.mp4, c["file_t0"] + (v0 - c["ep_t0"]) + self.off); j0 = 0
        for j in range(n):
            vt = v0 + j / FPS
            if c.get("cut_after") and vt >= c["ep_t1"]:
                rd.close(); c = cut_at(vt); rd = Reader(self.mp4, c["file_t0"] + (vt - c["ep_t0"]) + self.off); j0 = j
            f = rd.get(j - j0)
            if self.patch is not None: f = (f * self.patch[1] + self.patch[0]).astype(np.uint8)
            yield f
        rd.close()

    def jumps(self, v0, v1):
        """Времена вырезов внутри куска — там обязательно смена плана (скрывает склейку)."""
        return [c["ep_t1"] for c in getattr(self, "cuts", []) if c.get("cut_after") and v0 < c["ep_t1"] < v1]

    def img_last(self, rd): return rd.cur


ZW, ZC = 1.0, 1.12                                     # общий / крупный план (крупный ≤ ~118 % — паспорт)


# ---------------- «как с камеры» для ведущего (проба 12.12): зерно, дыхание штатива, мягче резкость; контраст/цвет не трогаем ----------------
CAM = os.environ.get("CAM_LOOK") == "1"
_rng = np.random.default_rng(7)
_shake = None


def _shake_path(n=60 * FPS * 20):
    """Плавный «штатив дышит»: сумма медленных синусов со случайными фазами (сдвиг ±2 px, поворот ±0.07°)."""
    t = np.arange(n) / FPS; r = np.random.default_rng(11)
    f = lambda amp, fr: sum(amp * a * np.sin(2 * np.pi * (fr * m) * t + ph) for a, m, ph in zip(r.uniform(.4, 1, 3), (1, 1.7, 2.9), r.uniform(0, 6.3, 3))) / 2
    return f(2.0, 0.23), f(1.6, 0.19), f(0.07, 0.15)


def camera_look(frame, t_global):
    global _shake
    if _shake is None: _shake = _shake_path()
    k = int(t_global * FPS) % len(_shake[0]); dx, dy, rot = _shake[0][k], _shake[1][k], _shake[2][k]
    M = cv2.getRotationMatrix2D((W / 2, H / 2), rot, 1.012); M[0, 2] += dx; M[1, 2] += dy
    f = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    f = cv2.addWeighted(f, 0.65, cv2.GaussianBlur(f, (0, 0), 0.9), 0.35, 0)          # чуть мягче «цифровая» резкость
    g = np.empty((H // 2, W // 2), np.int16); cv2.randn(g, 0, 5)                       # зерно (комками, по яркости)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    return np.clip(f.astype(np.int16) + g[..., None], 0, 255).astype(np.uint8)


def host_plan(frame, plan, t, dur):
    z = (ZW if plan == "w" else ZC) * (1 + 0.012 * t / max(dur, 1))
    return X.zoom(frame, z, cx=0.5, cy=0.38)


# ---------------- рендер кусков ----------------
def words_in(res, v0, v1): return [w for w in res["words"] if v0 - 0.01 <= w["start"] < v1]


def split_host(res, v0, v1, maxlen=9.0):
    """Длинная реплика ведущего режется на склейки ~6–9 с (по словам): общий ↔ крупный."""
    if v1 - v0 <= maxlen: return [v0, v1]
    n = math.ceil((v1 - v0) / 7.5); ws = words_in(res, v0, v1); cuts = [v0]
    for k in range(1, n):
        target = v0 + (v1 - v0) * k / n
        best = min(ws, key=lambda w: abs(w["start"] - target)); cuts.append(best["start"] - 0.04)
    return cuts + [v1]


class Plan:
    def __init__(self): self.k = 0
    def next(self): self.k += 1; return "w" if self.k % 2 else "c"


def r_host(p, res, host, plan, still):
    n = round(p["dur"] * FPS); bounds = split_host(res, p["v0"], p["v1"]); seg = 0; pl = plan.next()
    if host.video:
        for jt in host.jumps(p["v0"], p["v1"]):                  # вырез внутри реплики — склейка с переменой плана ровно там
            bounds = sorted(set([x for k, x in enumerate(bounds) if k in (0, len(bounds) - 1) or abs(x - jt) > 1.2] + [jt]))
    gen = host.frames(p["v0"], n); bw = p["spec"].get("bw")
    side = p["spec"].get("tg_card")
    for j, fr in zip(range(n), gen):
        vt = p["v0"] + j / FPS
        while seg + 1 < len(bounds) - 1 and vt >= bounds[seg + 1]: seg += 1; pl = plan.next()
        f = host_plan(fr, pl, vt - bounds[seg], bounds[seg + 1] - bounds[seg])
        if CAM: f = camera_look(f, vt)
        if still: f = X.zoom(f, 1 + 0.02 * j / max(n, 1))
        if bw: g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY); f = np.dstack([g, g, g])
        if side is not None:                                   # приёмка №7: карточка Telegram — с её повода (слово tg_at), не с первого кадра
            ts = OV.word_time(res["words"], p["v0"], p["spec"]["tg_at"]) if p["spec"].get("tg_at") else 0.0
            if ts is not None and j / FPS >= ts - 0.1: f = X.pop(f, side, j / FPS - (ts - 0.1), cx=W * 0.22, cy=H * 0.58, z1=0.0)
        if not GRADE: f = X.with_plate(f)              # с цветом плашку кладёт ffmpeg поверх, после LUT (не красим текст)
        if p.get("leak_in"): f = X.leak(f, X.leak_env(j / FPS))
        yield f


def page_load(spec, NEWS):
    img = cv2.cvtColor(cv2.imread(os.path.join(NEWS, spec["id"] + ".png")), cv2.COLOR_BGR2RGB)
    meta = json.load(open(os.path.join(NEWS, spec["id"] + ".json"), encoding="utf-8"))
    return img, meta


def r_news(p, NEWS):
    """Статья: страница на светлой сетке карточкой с тенью; маркер заливает фразы по очереди; плавная прокрутка к следующей фразе."""
    spec = p["spec"]; img, meta = page_load(spec, NEWS); n = round(p["dur"] * FPS)
    want = spec.get("marks")
    marks = [m for m in meta.get("marks", []) if (want is None or any(w in m["phrase"] for w in want))]
    groups = []                                           # одна фраза может быть в нескольких строках
    for m in marks:
        r = (m["x"], m["y"], m["x"] + m["w"], m["y"] + m["h"])
        if groups and groups[-1][0] == m["phrase"]: groups[-1][1].append(r)
        else: groups.append((m["phrase"], [r]))
    # №4 приёмка: варианты написания одной фразы («7,7%» / «7,7 %», фраза и её кусок) закрашивали одно место дважды
    # (две полосы и тёмный шов) — группа, чьи прямоугольники уже лежат внутри взятых, пропускается
    def _inside(r, rs): return any(r[0] >= q[0] - 4 and r[1] >= q[1] - 4 and r[2] <= q[2] + 4 and r[3] <= q[3] + 4 for q in rs)
    kept = []
    for g in sorted(groups, key=lambda g: -sum((r[2] - r[0]) * (r[3] - r[1]) for r in g[1])):
        if not all(_inside(r, [q for k in kept for q in k[1]]) for r in g[1]): kept.append(g)
    groups = [g for g in groups if g in kept]
    if want: groups.sort(key=lambda g: min(want.index(w) for w in want if w in g[0]))
    h1 = dict(meta.get("h1") or {"x": 200, "y": 300, "w": img.shape[1] - 400, "h": 200})
    if spec.get("col"): h1["x"], h1["w"] = spec["col"]                 # №3: h1 нашёлся на всю ширину — окно по колонке текста
    cw = int(min(img.shape[1], max(1500, h1["w"] + 260))); cx0 = int(max(0, min(img.shape[1] - cw, h1["x"] - 130)))
    ch = int(cw * 0.56)                                   # окно страницы (16:9 почти)
    def anc(g):                                           # окно так, чтобы фраза была на ~35 % высоты; заголовок — сверху
        y = min(r[1] for r in g[1])
        if y + max(r[3] for r in g[1]) - y < h1["y"] + h1["h"] + 40 and y >= h1["y"] - 20: return max(0, h1["y"] - 160)
        return max(0, min(img.shape[0] - ch, y - ch * 0.35))
    anchors = [anc(g) for g in groups] or [max(0, h1["y"] - 160)]
    K = max(1, len(groups)); seg = p["dur"] / K
    card_w = 1700; card_h = int(card_w * ch / cw)
    bg = X.grid_bg(False)
    for j in range(n):
        t = j / FPS; gi = min(K - 1, int(t / seg)); tl = t - gi * seg
        y_from = anchors[max(0, gi - 1)] if gi else max(0, min(anchors[0], h1["y"] - 160)); y_to = anchors[min(gi, len(anchors) - 1)]
        y = y_from + (y_to - y_from) * X.smooth(tl / 0.7)
        y = int(min(max(0, y), max(0, img.shape[0] - ch)))
        crop = img[y:y + ch, cx0:cx0 + cw]
        if crop.shape[0] < ch: crop = np.vstack([crop, np.full((ch - crop.shape[0], cw, 3), 255, np.uint8)])
        # маркер: все уже пройденные группы целиком, текущая — по ходу
        rects_done = [r for g in groups[:gi] for r in g[1]]
        cur = groups[gi][1] if groups else []
        sh = lambda rs: [(r[0] - cx0, r[1] - y, r[2] - cx0, r[3] - y) for r in rs]
        crop = X.marker_rects(crop, sh(rects_done), 1.0) if rects_done else crop
        if cur: crop = X.marker_rects(crop, sh(cur), X.smooth((tl - 0.25) / 0.6))
        card = cv2.resize(crop, (card_w, card_h), interpolation=cv2.INTER_AREA)
        rgba = np.dstack([card, np.full(card.shape[:2], 255, np.uint8)])
        f = X.over(bg, _shadow(card_w, card_h), (W - card_w) / 2 - 30, (H - card_h) / 2 - 10)
        f = X.over(f, rgba, (W - card_w) / 2, (H - card_h) / 2)
        f = X.zoom(f, 1 + 0.05 * t / max(p["dur"], 1))
        if p.get("leak_in"): f = X.leak(f, X.leak_env(t))
        yield f


def r_news_spot(p, NEWS, res):
    """Статья «прожектор» (владелец 18.12): страница прямо на весь экран, сначала вся чёткая и светлая (камера еле наезжает);
    на ключевом слове ("at") за ~0,5 с всё вокруг уходит в тень, светится только фраза с маркером, камера подъезжает к ней и держит."""
    spec = p["spec"]; img, meta = page_load(spec, NEWS); n = round(p["dur"] * FPS)
    want = spec.get("marks")
    rects = [(m["x"], m["y"], m["x"] + m["w"], m["y"] + m["h"]) for m in meta.get("marks", []) if want is None or any(w in m["phrase"] for w in want)]
    h1 = dict(meta.get("h1") or {"x": 200, "y": 300, "w": img.shape[1] - 400, "h": 200})
    if spec.get("col"): h1["x"], h1["w"] = spec["col"]
    cw = int(min(img.shape[1], (h1["w"] + 160) if spec.get("col_h1") else max(1400, h1["w"] + 240)))   # col_h1: только колонка статьи
    cx0 = int(max(0, min(img.shape[1] - cw, h1["x"] - (80 if spec.get("col_h1") else 120)))); ch = int(cw * 9 / 16)
    pt = spec.get("pad_top", 120)                                         # сколько страницы над заголовком (меню сайта не нужно)
    if rects:
        ry0 = min(r[1] for r in rects); ry1 = max(r[3] for r in rects)
        y = ry0 - ch * 0.45 if spec.get("no_title") else max(min(h1["y"] - pt, ry0 - ch * 0.62), ry1 - ch * 0.80)
    else: y = h1["y"] - pt
    y = int(min(max(0, y), max(0, img.shape[0] - ch)))
    crop = img[y:y + ch, cx0:cx0 + cw]
    if crop.shape[0] < ch: crop = np.vstack([crop, np.full((ch - crop.shape[0], cw, 3), 255, np.uint8)])
    loc = [(r[0] - cx0, r[1] - y, r[2] - cx0, r[3] - y) for r in rects]
    sc = W / cw
    plain = cv2.resize(crop, (W, H), interpolation=cv2.INTER_AREA)
    marked = cv2.resize(X.marker_rects(crop, loc, 1.0), (W, H), interpolation=cv2.INTER_AREA) if loc else plain
    m = np.zeros((H, W), np.float32)
    for r in loc: cv2.rectangle(m, (int(r[0] * sc) - 26, int(r[1] * sc) - 18), (int(r[2] * sc) + 26, int(r[3] * sc) + 18), 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), 22)
    if loc:
        bx0 = min(r[0] for r in loc) * sc; bx1 = max(r[2] for r in loc) * sc; by0 = min(r[1] for r in loc) * sc; by1 = max(r[3] for r in loc) * sc
        fcx, fcy = (bx0 + bx1) / 2, (by0 + by1) / 2; zt = max(1.0, min(1.30, 1500 / max(1.0, bx1 - bx0)))
    else: fcx, fcy, zt = W / 2, H / 2, 1.08
    if spec.get("at"):
        ts = OV.word_time(res["words"], p["v0"], spec["at"], spec.get("at_n", 1))
        ts = max(0.8, (ts if ts is not None else p["dur"] * 0.4) - 0.1)
    else: ts = min(max(1.2, p["dur"] * 0.38), 2.4)
    dark = (1 - 0.74 * (1 - m))[..., None]
    for j in range(n):
        t = j / FPS; e = X.smooth((t - ts) / 0.5); ez = X.smooth((t - ts) / 0.9)
        base = cv2.addWeighted(marked, e, plain, 1 - e, 0) if e > 0 else plain
        if e > 0: base = (base * (1 - e + e * dark)).astype(np.uint8)
        z = (1.0 + 0.025 * min(t, ts) / max(ts, 0.1)) * (1 + (zt - 1) * ez) * (1 + 0.012 * max(0.0, t - ts - 0.9))
        cx = (W / 2 + (fcx - W / 2) * ez); cy = (H / 2 + (fcy - H / 2) * ez)
        cx = min(max(cx, W / (2 * z)), W - W / (2 * z)); cy = min(max(cy, H / (2 * z)), H - H / (2 * z))   # без края за кадром
        Mx = np.float32([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy]])
        f = cv2.warpAffine(base, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if p.get("leak_in"): f = X.leak(f, X.leak_env(t))
        yield f


_sh = {}
def _shadow(w, h):
    if (w, h) not in _sh:
        a = np.zeros((h + 120, w + 60, 4), np.uint8); a[50:50 + h, 30:30 + w, 3] = 90
        a[..., 3] = cv2.GaussianBlur(a[..., 3], (0, 0), 18); _sh[(w, h)] = a
    return _sh[(w, h)]


def tv_fmap(meta, n):
    nrec = meta["frames"]; last = nrec - 1
    sp = min(1.8, max(1.0, (nrec - 1) / max(1, n - 8)))
    fmap = [min(last, int(j * sp)) for j in range(n)]
    if nrec < n:
        cuts = [st["f1"] for st in meta["log"] if "f1" in st and st.get("do") not in ("hold",)][:-1]
        extra = n - nrec; per = extra // max(1, len(cuts) + 1); fmap = []
        for f in range(nrec):
            fmap.append(f)
            if f in cuts: fmap += [f] * per
        fmap += [nrec - 1] * (n - len(fmap)); fmap = [min(last, f) for f in fmap[:n]]
    return fmap


_cs = None
def cursor_sprite():
    global _cs
    if _cs is None:
        s = 4; pts = [(0, 0), (0, 25), (6, 19), (10, 29), (14, 27), (10, 18), (18, 18)]
        from PIL import ImageDraw, ImageFilter
        im = Image.new("RGBA", (24 * s, 34 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        P = [(x * s + 2 * s, y * s + 2 * s) for x, y in pts]; d.polygon(P, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=int(1.6 * s))
        _cs = np.asarray(im.resize((int(im.width * 46 / im.height), 46), Image.LANCZOS))
    return _cs


def r_tv(p, TVD):
    spec = p["spec"]; rec = os.path.join(TVD, spec["rec"] + ".mp4"); meta = json.load(open(os.path.join(TVD, spec["rec"] + ".json"), encoding="utf-8"))
    n = round(p["dur"] * FPS); fmap = tv_fmap(meta, n); cur = meta["cursor"]; k = W / meta["clip_css"]["width"]
    rd = Reader(rec, fit="stretch"); cs = cursor_sprite()
    for j in range(n):
        t = j / FPS; fi = fmap[j]; f = rd.get(fi)
        if fi < len(cur): f = X.over(f, cs, cur[fi][0] * k, cur[fi][1] * k)
        z = 1.04 - 0.04 * X.ease_out(t / 0.5); f = X.zoom(f, z)
        f = X.tv_caption(f)
        if spec.get("label"): f = X.label_on_tv(f, spec["label"], tuple(spec.get("label_color", RED)), t=t - 0.4)
        if spec.get("disclaimer"): f = X.disclaimer(f)
        if p.get("leak_in", True): f = X.leak(f, X.leak_env(t, 0.6))
        yield f
    rd.close()


def r_card(p):
    spec = p["spec"]; n = round(p["dur"] * FPS); typ = spec.get("type")
    if typ == "x_post":
        im, rects = X.x_post_card(spec["name"], spec["handle"], spec["text"], spec["date"], spec.get("mark"))
        base = np.asarray(im)
        for j in range(n):
            t = j / FPS; c = X.marker_rects(base, rects, X.smooth((t - 0.5) / 0.5)) if rects else base
            sh, o = X.shadowed(Image.fromarray(c), radius=26)
            yield X.pop(X.techno_bg(), np.asarray(sh), t)
        return
    if typ == "big":
        sh, o = X.shadowed(X.big_card(spec["num"], spec["caption"], spec["source"], tuple(spec.get("color", ORANGE))), radius=30)
        a = np.asarray(sh)
        for j in range(n): yield X.pop(X.grid_bg(True), a, j / FPS)
        return
    if typ in ("keys", "address", "list"):
        for j in range(n):
            t = j / FPS
            im = X.keys_card(t) if typ == "keys" else X.address_card(t) if typ == "address" else X.list_card(spec["title"], spec["items"], (t - 0.2) / (p["dur"] / len(spec["items"]) * 0.8) + 1)
            yield X.pop(X.grid_bg(True), np.asarray(X.shadowed(im, radius=30)[0]), t, z1=0.03)
        return
    if typ == "tg_d":
        card = spec["_img"]
        for j in range(n): yield X.pop(X.grid_bg(True), card, j / FPS)
        return
    raise SystemExit(f"неизвестная карточка {typ}")


def r_stock(p, ep):
    clips = p["spec"].get("clips", []); n = round(p["dur"] * FPS)
    if not clips:
        yield from r_card(dict(p, spec=p["spec"]["fallback"])); return
    per = max(1, n // len(clips)); j = 0
    for ci, c in enumerate(clips):
        m = per if ci < len(clips) - 1 else n - j
        rd = Reader(c["path"], c.get("start", 0))
        for k in range(m):
            f = rd.get(k); f = X.zoom(f, 1.03 + 0.03 * k / max(m, 1))
            if c.get("tone"): f = tone(f, c["tone"])
            yield f; j += 1
        rd.close()


def tone(f, col):
    g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.float32)[..., None] / 255
    return np.clip(g * np.array(col, np.float32)[None, None] * 1.2 + f * 0.25, 0, 255).astype(np.uint8)


def r_pre(p):
    n = round(p["dur"] * FPS); s = p["spec"]
    if s["kind"] == "chapter":
        for j in range(n): yield X.chapter_frame(s["top"], s["bottom"], j / FPS, p["dur"])
    elif s["kind"] == "sting":
        for j in range(n): yield X.logo_frame(j / FPS, p["dur"])
    elif s["kind"] == "clip":
        if s.get("frame"):                               # клип со звуком в рамке на тёмной сетке (исходник мелкий — не растягиваем на весь кадр)
            fw = 1560; fh = int(fw * s.get("aspect", 304 / 640)); fh -= fh % 2
            rd = Reader(s["path"], s.get("start", 0), w=fw, h=fh, fit="stretch")
            m = np.zeros((fh, fw), np.uint8); cv2.rectangle(m, (0, 0), (fw - 1, fh - 1), 255, -1)
            r = 28
            for cx, cy in [(r, r), (fw - r - 1, r), (r, fh - r - 1), (fw - r - 1, fh - r - 1)]:
                m[max(0, cy - r):cy + r + 1, max(0, cx - r):cx + r + 1] = 0; cv2.circle(m, (cx, cy), r, 255, -1)
            m[r:fh - r, :] = 255; m[:, r:fw - r] = 255
            sh = _shadow(fw, fh)
            for j in range(n):
                f = rd.get(j); bg = X.over(X.grid_bg(True), sh, (W - fw) / 2 - 30, (H - fh) / 2 - 10)
                yield X.over(bg, np.dstack([f, m]), (W - fw) / 2, (H - fh) / 2)
        else:
            rd = Reader(s["path"], s.get("start", 0))
            for j in range(n):
                f = rd.get(j); yield f
        rd.close()


# ---------------- живое видео и связки «видео → статья → видео» внутри одной реплики ----------------
CLIPS = "samples/clips"


def _norm(w):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if unicodedata.category(c) != "Mn").strip("«»,.!?:;—-\"' ")


def r_video(p, ep_name, spec):
    """Чужое видео на весь экран без звука: медленный наезд, мелкая подпись источника слева внизу."""
    path = os.path.join(CLIPS, ep_name, "v_" + spec["video"] + ".mp4")
    n = round(p["dur"] * FPS); st = spec.get("start", 0)
    # правило 12.12: в кадре только один план (без склейки на другого человека) — "end" = где в клипе склейка;
    # если план короче реплики, клип чуть замедляется (не медленнее 0,88×, на глаз незаметно), иначе держим последний кадр
    end = spec.get("end") or float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                                  capture_output=True, text=True).stdout or 0)
    rate = max(0.88, min(1.0, (end - st) / max(p["dur"], 0.1)))
    rd = Reader(path, st, rate=rate); last = None
    nmax = int((end - st) / rate * FPS)
    fr = None
    if spec.get("frame"):                       # №3 приёмка до рендера: SD-архив 4:3 с вшитыми полосами — в рамке на тёмной сетке, не на весь экран
        fw, fh = 1240, 930
        m = np.zeros((fh, fw), np.uint8); r = 28; cv2.rectangle(m, (0, 0), (fw - 1, fh - 1), 255, -1)
        for cx, cy in [(r, r), (fw - r - 1, r), (r, fh - r - 1), (fw - r - 1, fh - r - 1)]:
            m[max(0, cy - r):cy + r + 1, max(0, cx - r):cx + r + 1] = 0; cv2.circle(m, (cx, cy), r, 255, -1)
        m[r:fh - r, :] = 255; m[:, r:fw - r] = 255
        fr = (fw, fh, m, _shadow(fw, fh), X.over(X.grid_bg(True), _shadow(fw, fh), (W - fw) / 2 - 30, (H - fh) / 2 - 10))
    cr = None   # подписи «Видео: …» убраны (владелец 12.12: «глаза режет, выдаёт нейронку»); источники — в описании
    for j in range(n):
        f = rd.get(j) if j < nmax else None
        if f is None: f = last
        last = f
        if fr is not None:
            fw, fh, m, sh, bg = fr; c0 = int(spec.get("crop_x", 240))
            src = f[:, c0:f.shape[1] - c0] if c0 > 0 else f
            g = cv2.resize(src, (fw, fh), interpolation=cv2.INTER_LANCZOS4)
            g = cv2.addWeighted(g, 1.3, cv2.GaussianBlur(g, (0, 0), 1.2), -0.3, 0)
            g = X.over(bg, np.dstack([g, m]), (W - fw) / 2, (H - fh) / 2)
            if p.get("leak_in") and j < 20: g = X.leak(g, X.leak_env(j / FPS))
            yield g; continue
        g = X.zoom(f, 1.0 + 0.03 * j / max(n, 1))
        # правка 12.12 «качество картинки»: ТВ-исходники мягкие сами по себе (перезапись в H.264 40 Мбит/с резкости не добавила) —
        # лёгкая нерезкая маска
        g = cv2.addWeighted(g, 1.35, cv2.GaussianBlur(g, (0, 0), 1.4), -0.35, 0)
        if cr is not None: g = X.over(g, cr, 56, H - 96)
        if p.get("leak_in") and j < 20: g = X.leak(g, X.leak_env(j / FPS))
        yield g
    rd.close()


def seq_starts(p, res):
    seq = p["spec"]["seq"]; ws = words_in(res, p["v0"], p["v1"]); starts = []
    for k, el in enumerate(seq):
        if el.get("at"):
            m = next((w for w in ws if _norm(w["word"]).startswith(_norm(el["at"]))), None)
            if m is None: raise SystemExit(f"реплика {p['i']}: нет слова «{el['at']}»")
            t = m["start"] - 0.05 - p["v0"]
        elif k == 0: t = 0.0
        else: t = starts[-1] + seq[k - 1].get("len", 0)
        starts.append(max(0.0, t))
    starts[0] = 0.0
    return starts


SEQ_TR = ["zoom_punch", "whip", "push_left", "slide_blur"]


ANIM = "samples/anim"


def r_anim(p, ep_name, spec):
    """Готовая моушн-анимация (pipeline/mk/motion, стиль владельца — «Рисовалка»): samples/anim/<ep>/<name>.mp4, на весь экран."""
    rd = Reader(os.path.join(ANIM, ep_name, spec["anim"] + ".mp4"), spec.get("start", 0)); last = None   # start — с какой секунды анимации (повтор-отсылка)
    # владелец 18.12: «анимации живут до склейки» — как только кадр анимации стоит (дорисовалась или кончилась),
    # камера медленно наезжает до самой склейки; масштаб только растёт (без рывков, если анимация снова двинется)
    z = 1.0; still = 0; prev_small = None
    for j in range(round(p["dur"] * FPS)):
        f = rd.get(j)
        if f is None: f = last; still += 1
        else:
            sm = cv2.resize(f, (96, 54), interpolation=cv2.INTER_AREA).astype(np.int16)
            still = still + 1 if prev_small is not None and np.abs(sm - prev_small).mean() < 0.6 else 0
            prev_small = sm
        last = f
        # владелец 19.12: «что оно вперёд двигается — не нужная херня, не надо чтоб зумилось» — наезд на стоящую анимацию убран
        yield f
    rd.close()


def r_seq(p, res, ep_name, NEWS, TVD, host=None, plan=None, still=False):
    seq = p["spec"]["seq"]; starts = seq_starts(p, res); prev = None
    for k, el in enumerate(seq):
        t0 = starts[k]; t1 = starts[k + 1] if k + 1 < len(seq) else p["dur"]
        if t1 - t0 < 0.3: continue
        sub = dict(p, dur=t1 - t0, spec=el, leak_in=False)
        nn = round(t1 * FPS) - round(t0 * FPS)
        if el.get("host"):                                # №6: ведущий внутри реплики (реплика kind=host, дальше вставка по слову)
            gen = r_host(dict(sub, v0=p["v0"] + t0, v1=p["v0"] + t1, leak_in=p.get("leak_in") and k == 0), res, host, plan,
                         still or not host.video)
        elif el.get("anim"): gen = r_anim(sub, ep_name, el)
        elif el.get("video"): gen = r_video(sub, ep_name, el)
        elif el.get("id"): gen = r_news_spot(dict(sub, v0=p["v0"] + t0), NEWS, res) if el.get("spot") else r_news(sub, NEWS)
        elif el.get("rec"): gen = r_tv(sub, TVD)
        else: gen = r_card(sub)
        if k > 0: gen = TR.apply(prev, gen, SEQ_TR[(p["i"] + k) % len(SEQ_TR)])
        c = 0; last = None
        for f in gen:
            if c >= nn: break
            last = f; c += 1; yield f
        while c < nn: c += 1; yield last
        prev = last


def last_frame(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-0.2", "-i", path, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    k = len(raw) // (W * H * 3)
    return np.frombuffer(raw[(k - 1) * W * H * 3:k * W * H * 3], np.uint8).reshape(H, W, 3) if k else None


# цвет «как у образца» (владелец 12.12: «хочу в таком контрасте, чтоб видос был как у него» — 824xhTd3yaY): тёплый, тёмный, контраст.
# LUT из pipeline/mk/grade_ref.py; сила по типу кадра: ведущий 100 %, статьи 30 % (белая страница не желтеет), остальное 60 %.
GRADE = os.environ.get("GRADE", "1") == "1"      # 12.12 владелец выбрал вариант 5: obrazec_30 на всё, без виньетки
GRADE_BY_KIND = {"host": 100, "tg_c": 100, "news": 30, "tg": 30}
_PLATE_PNG = "/tmp/_tg_plate.png"


def encoder(path, kind=None, plate_until=None):
    vf = []
    inputs = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if GRADE and kind:
        st = int(os.environ.get("GRADE_ALL", "30")) if os.environ.get("GRADE_ALL", "30") else GRADE_BY_KIND.get(kind, 60)   # вариант 5: GRADE_ALL=30, без виньетки
        vig = "" if os.environ.get("GRADE_VIG", "0") == "0" else "," + {100: "vignette=angle=0.62", 60: "vignette=angle=0.45", 30: "vignette=angle=0.3"}[st]
        g = f"lut3d=assets/grade/obrazec_{st}.cube:interp=tetrahedral{vig}"
        if kind in ("host", "tg_c"):
            if not os.path.exists(_PLATE_PNG):
                Image.fromarray(X.plate_rgba()).save(_PLATE_PNG)
            inputs += ["-i", _PLATE_PNG]
            x, y = 16, 16                                  # как X.with_plate
            en = f":enable='lte(t,{plate_until:.3f})'" if plate_until is not None else ""     # seq ведущий → вставка: плашка только на ведущем
            vf = ["-filter_complex", f"[0:v]{g}[b];[b][1:v]overlay={x}:{y}:format=auto{en}[v]", "-map", "[v]"]
        else:
            vf = ["-vf", g]
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y"] + inputs + vf +
                            ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)


def hold(frame, n):
    for _ in range(n): yield frame


_END = {}


def endscreen(gen, start_dim, cont=False):
    """Владелец 18.12: последние ~20 с — под конечную заставку YouTube «1 видео, 1 кнопка Подписаться»: превью слева, подписка справа.
    Макс по центру, края затемнены (там лягут окна YouTube), сверху слева «СЛЕДУЮЩИЙ РОЛИК»; кадр медленно наезжает."""
    lab = endscreen_label(); xs = np.abs(np.linspace(-1, 1, W)); side = np.clip((xs - 0.30) / 0.35, 0, 1) ** 1.3
    t_off = _END.get("t", 0.0) if cont else 0.0
    for j, f in enumerate(gen):
        if cont and "raw" in _END: f = _END["raw"]
        elif cont: yield f; continue                       # куска с ведущим в этом прогоне не было — держим его последний кадр как есть
        t = j / FPS; e = min(1.0, start_dim + t / 0.8); e = e * e * (3 - 2 * e)
        _END["raw"] = np.ascontiguousarray(f[..., :3]); _END["t"] = t_off + t
        g = _END["raw"]                                    # владелец 19.12: без наезда и без надписи «СЛЕДУЮЩИЙ РОЛИК» («кринжово»)
        k = (1 - e * (0.38 + 0.42 * side))[None, :, None]
        yield (g * k).astype(np.uint8)


@functools.lru_cache(1)
def endscreen_label():
    from PIL import ImageDraw
    f = X.mont(64, "Black"); w = int(f.getlength("СЛЕДУЮЩИЙ РОЛИК")) + 20
    im = Image.new("RGBA", (w, 100), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((8, 8), "СЛЕДУЮЩИЙ", font=f, fill=(255, 255, 255, 255)); d.text((8 + f.getlength("СЛЕДУЮЩИЙ "), 8), "РОЛИК", font=f, fill=(255, 138, 31, 255))
    return np.asarray(im)


def render(ep, od, only=None, still=False):
    out, beats, res = timeline(ep)
    os.makedirs(od, exist_ok=True)
    name = os.path.basename(ep)
    NEWS, TVD = f"samples/news/{name}", f"samples/tv_scene/{name}"
    host = Host(ep, still); plan = Plan()
    prev = None; styles = TR.pick(out); prev_last = None
    for k, p in enumerate(out):
        if p["kind"] in ("host", "tg_c"):
            pass
        p["leak_in"] = p["spec"].get("leak_in", prev in ("chapter", "sting"))
        prev = p["kind"] if p["v0"] is not None else p["spec"]["kind"]
        if only and k not in only:
            if p["kind"] in ("host", "tg_c"): plan.next()
            prev_last = None
            continue
        path = os.path.join(od, f"p_{k:03d}.mp4"); n = p["n"]; cnt = 0
        if prev_last is None and k > 0 and os.path.exists(os.path.join(od, f"p_{k - 1:03d}.mp4")):
            prev_last = last_frame(os.path.join(od, f"p_{k - 1:03d}.mp4"))
        pu = None
        if p["v0"] is not None and p["kind"] in ("host", "tg_c") and p["spec"].get("seq"):
            sq = p["spec"]["seq"]; st = seq_starts(p, res)
            pu = next((st[j] for j in range(len(sq)) if not sq[j].get("host")), p["dur"])
        if p["spec"].get("endscreen"): pu = -1.0                # на концовке плашки Telegram нет (там «СЛЕДУЮЩИЙ РОЛИК»)
        enc = encoder(path, p["kind"] if p["v0"] is not None else p["spec"]["kind"], pu)
        kind = p["kind"]
        if p["v0"] is None and p["spec"]["kind"] == "end": gen = endscreen(hold(prev_last, n), 1.0, cont=True)
        elif p["v0"] is None: gen = r_pre(p)
        elif p["spec"].get("seq"): gen = r_seq(p, res, name, NEWS, TVD, host, plan, still)
        elif p["spec"].get("anim"): gen = r_anim(p, name, p["spec"])
        elif p["spec"].get("video"): gen = r_video(p, name, p["spec"])
        elif kind in ("host", "tg_c"):
            if kind == "tg_c": p["spec"]["tg_card"] = tg_side()
            gen = r_host(p, res, host, plan, still or not host.video)
        elif kind == "news": gen = (r_news_spot(p, NEWS, res) if p["spec"].get("spot") else r_news(p, NEWS)) if p["spec"].get("id") else r_card(p)
        elif kind == "tv": gen = r_tv(p, TVD) if os.path.exists(os.path.join(TVD, p["spec"].get("rec", "-") + ".mp4")) else r_card(dict(p, spec=p["spec"]["fallback"]))
        elif kind == "card": gen = r_card(p)
        elif kind == "stock": gen = r_stock(p, ep)
        elif kind == "tg":
            p["spec"]["_img"] = tg_big(); gen = r_card(p)
        else: raise SystemExit(kind)
        if p["v0"] is not None and p["spec"].get("over"): gen = OV.apply(gen, p, res, name)
        if p["v0"] is not None and p["spec"].get("endscreen"): gen = endscreen(gen, 0.0)
        gen = TR.apply(prev_last, gen, styles[k])
        for f in gen:
            if cnt >= n: break
            enc.stdin.write(np.ascontiguousarray(f[..., :3]).tobytes()); cnt += 1
        last = f
        while cnt < n: enc.stdin.write(np.ascontiguousarray(last[..., :3]).tobytes()); cnt += 1
        enc.stdin.close(); enc.wait(); prev_last = np.ascontiguousarray(last[..., :3])
        print(f"{k:3d} {kind:6s} {p['dur']:5.2f}s  beat {p['i']}  {styles[k]}", flush=True)
    json.dump([{k: v for k, v in p.items() if k != "spec"} for p in out], open(os.path.join(od, "timeline.json"), "w"), ensure_ascii=False, indent=0)


# ---------------- Telegram ----------------
def _tgv():
    sys.path.insert(0, "/home/claude/w/tg"); sys.path.insert(0, "/home/claude/w/mock")
    import tg_variants as TV
    return TV


def tg_side():
    av = "assets/brand/tradevoker_avatar.png"
    from PIL import ImageDraw
    w = 560; h = 300
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0)); g = ImageDraw.Draw(card)
    g.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(23, 33, 43, 245))
    a = Image.open(av).convert("RGBA").resize((150, 150), Image.LANCZOS)
    m = Image.new("L", (600, 600), 0); ImageDraw.Draw(m).ellipse((0, 0, 599, 599), fill=255); a.putalpha(m.resize((150, 150), Image.LANCZOS))
    card.alpha_composite(a, (34, 40))
    g.text((210, 70), "ТРЕЙДВОКЕР", font=X.inter(46, "Bold"), fill=(255, 255, 255))
    g.text((210, 130), "Telegram-канал", font=X.inter(30, "Medium"), fill=(125, 140, 158))
    g.rounded_rectangle((34, 220, w - 34, 276), 28, fill=X.TG + (255,))
    g.text((w / 2, 248), "ССЫЛКА В ОПИСАНИИ", font=X.inter(28, "Bold"), fill=(255, 255, 255), anchor="mm")
    t = X.perspective(card, 0.05, "right").rotate(3, resample=Image.BICUBIC, expand=True)
    return np.asarray(X.shadowed(t, radius=26)[0])


def tg_big():
    from PIL import ImageDraw
    av = "assets/brand/tradevoker_avatar.png"
    w, h = 900, 760
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0)); g = ImageDraw.Draw(card)
    g.rounded_rectangle((0, 0, w - 1, h - 1), 40, fill=(23, 33, 43, 255))
    a = Image.open(av).convert("RGBA").resize((260, 260), Image.LANCZOS)
    m = Image.new("L", (1040, 1040), 0); ImageDraw.Draw(m).ellipse((0, 0, 1039, 1039), fill=255); a.putalpha(m.resize((260, 260), Image.LANCZOS))
    card.alpha_composite(a, ((w - 260) // 2, 60))
    g.text((w / 2, 360), "ТРЕЙДВОКЕР", font=X.mont(78, "Black"), fill=(255, 255, 255), anchor="mt")
    g.text((w / 2, 460), "Финансы и крипта простым языком", font=X.inter(38, "Medium"), fill=(150, 165, 180), anchor="mt")
    g.rounded_rectangle((150, 580, w - 150, 676), 48, fill=X.TG + (255,))
    g.text((w / 2, 628), "ССЫЛКА В ОПИСАНИИ", font=X.inter(40, "Bold"), fill=(255, 255, 255), anchor="mm")
    return np.asarray(X.shadowed(card, radius=40)[0])


# ---------------- звук ----------------
def synth(kind, dur):
    t = np.arange(int(dur * SR)) / SR
    rng = np.random.default_rng(1)
    if kind == "hit":                                     # музыкальный удар заставки канала: бас + шум + хвост
        f = 110 * np.exp(-t * 3) + 42
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
        x += 0.5 * np.sin(2 * np.pi * 55 * t) * np.exp(-t * 1.2)
        nz = rng.normal(0, 1, len(t)) * np.exp(-t * 9) * 0.35
        x += cv2.GaussianBlur(nz.reshape(1, -1).astype(np.float32), (1, 9), 0).ravel()
        x[:int(.004 * SR)] *= np.linspace(0, 1, int(.004 * SR))
        return (x / np.max(np.abs(x)) * 0.8).astype(np.float32)
    if kind == "drone":                                   # тихий тональный гул под заставкой главы
        x = np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.4 * t) + 0.3 * np.sin(2 * np.pi * 110 * t + 0.4 * np.sin(2 * np.pi * 0.7 * t))
        env = np.minimum(1, t / 0.25) * np.minimum(1, (dur - t) / 0.35)
        return (x / 1.9 * env * 0.175).astype(np.float32)          # №6 приёмка звука: гул был на 4 LU тише голоса → −6 дБ
    if kind == "ding":                                    # «дзынь» на цифре «от руки» (монета/колокольчик, синтез — без лицензий)
        x = (np.sin(2 * np.pi * 1975 * t) * np.exp(-t * 7) + 0.6 * np.sin(2 * np.pi * 2963 * t) * np.exp(-t * 9)
             + 0.35 * np.sin(2 * np.pi * 5270 * t) * np.exp(-t * 14))
        x[:int(.003 * SR)] *= np.linspace(0, 1, int(.003 * SR)); return (x / np.max(np.abs(x)) * 0.8).astype(np.float32)
    if kind == "boom":                                    # низкий «бум» на тяжёлом факте
        f = 70 * np.exp(-t * 4) + 38
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.4)
        x += rng.normal(0, 1, len(t)) * np.exp(-t * 18) * 0.12
        x[:int(.005 * SR)] *= np.linspace(0, 1, int(.005 * SR)); return (x / np.max(np.abs(x)) * 0.8).astype(np.float32)
    raise ValueError(kind)


SFXD = "samples/music/sfx_markets"


def _sfx(name):
    f = os.path.join(SFXD, name + ".mp3")
    if not os.path.exists(f): return None
    x = read_wav(f); x = x / max(1e-6, float(np.abs(x).max())) * 0.9      # пик −1 дБ — громкость задаётся в trans.SFX
    # приёмка 13.12: файлы whoosh_fast/swipe начинаются сразу с −17 дБ — «тик» в паузах; короткие фейды на краях
    a, b = min(176, len(x) // 4), min(441, len(x) // 4)
    x = x.copy(); x[:a] *= np.linspace(0, 1, a, dtype=np.float32).reshape(-1, *([1] * (x.ndim - 1)))
    x[len(x) - b:] *= np.linspace(1, 0, b, dtype=np.float32).reshape(-1, *([1] * (x.ndim - 1)))
    return x


MASTER_AF = "loudnorm=I=-14:TP=-2:LRA=11,alimiter=limit=0.79:level=false"     # мастер после ускорения (final и music_supervisor check)


def read_stereo(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def _talk_env(voice, la=0.12, hold=0.35, att=0.06, rel=0.5):
    """0…1 по отсчётам — где говорят (голос + звук клипов). Как у звукорежиссёра: музыка уходит вниз С УПРЕЖДЕНИЕМ la
    (к первому слогу уже тихо), держится hold после слова (короткие паузы между словами не «качают» музыку),
    опускание att, подъём rel. Порог относительный (−35 дБ от громкой речи) — не зависит от уровня записи."""
    k = int(0.01 * SR); n = len(voice) // k
    rms = np.sqrt((voice[:n * k].reshape(n, k) ** 2).mean(axis=1) + 1e-12)
    rms = np.convolve(rms, np.ones(3) / 3, mode="same")
    ref = np.percentile(rms[rms > 1e-4], 95) if np.any(rms > 1e-4) else 1.0
    talk = (rms > ref * 10 ** (-35 / 20)).astype(np.float32)
    L, Hd = int(la / 0.01), int(hold / 0.01)
    pad = np.r_[talk, np.zeros(L, np.float32)]
    talk = np.max(np.stack([pad[i:i + n] for i in range(L + 1)]), axis=0)               # упреждение
    pad = np.r_[np.zeros(Hd, np.float32), talk]
    talk = np.max(np.stack([pad[i:i + n] for i in range(Hd + 1)]), axis=0)              # удержание
    a1, a2 = 1 - np.exp(-0.01 / att), 1 - np.exp(-0.01 / rel); g = np.empty(n, np.float32); y = 0.0
    for i in range(n):
        x = talk[i]; y += (a1 if x > y else a2) * (x - y); g[i] = y
    return np.interp(np.arange(len(voice)) / k, np.arange(n) + 0.5, g).astype(np.float32)


def _ramp_db(n, t0, pts, ramp=0.3):
    """Автоматизация громкости (дБ) на отрезке длиной n отсчётов, начинающемся в t0 (с ролика): pts = [[t_a, t_b, dB(, ramp)], ...]."""
    tt = t0 + np.arange(n) / SR; out = np.zeros(n, np.float32)
    for q in pts:
        a, b, d = q[0], q[1], q[2]; r = q[3] if len(q) > 3 else ramp
        w = np.clip(np.minimum((tt - a + r) / r, (b + r - tt) / r), 0, 1)
        out += d * (0.5 - 0.5 * np.cos(np.pi * w))
    return out


def _music_bed(spec, total, voice, clips=()):
    """Музыкальная подложка, стерео (N, 2). Правки владельца 12.12: хук — мощная, пауза, середина — вайбовая, финал — кульминация;
    выбор и расстановку делает pipeline/mk/music_supervisor.py. episodes/<ep>/music.json — список:
      file, t0/t1 — с ролика (до ускорения); db — уровень в паузах голоса; duck — на сколько дБ ниже под голосом;
      carve — доп. провал 1–4 кГц под голосом, дБ (разборчивость, по умолчанию 3); fade_in/fade_out — с (0 — обрыв 10 мс);
      offset — с от начала трека, ИЛИ hit + hit_at: момент трека hit (удар/дроп) ставится на время ролика hit_at;
      loop — повторять трек; jump — [b, a]: дойдя до b (с трека), продолжить с a (монтаж музыки на тактовый повтор, склейка 60 мс —
      удлиняет трек без шва); gain — [[t_a, t_b, дБ(, рампа)]] — подъём/спад на участке (напр. «ложный финал»);
      clip_db — насколько глушить под клипами со своим звуком (по умолчанию 30 дБ), role — hook/mid/outro (для отчётов)."""
    from scipy import signal
    n_all = len(voice)
    bed = np.zeros((n_all, 2), np.float32)
    g = _talk_env(voice)
    vb = signal.butter(2, [900, 4500], "bandpass", fs=SR, output="sos")
    for m in spec:
        tr = read_stereo(m["file"])
        if m.get("jump"):                                             # музыкальная склейка: b → a, кроссфейд 60 мс
            jb, ja = int(m["jump"][0] * SR), int(m["jump"][1] * SR); xf = int(0.06 * SR)
            w = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
            tr = np.concatenate([tr[:jb], tr[jb:jb + xf] * (1 - w) + tr[ja:ja + xf] * w, tr[ja + xf:]])
        off = m["hit"] - (m["hit_at"] - m["t0"]) if "hit" in m else m.get("offset", 0)
        a = int(m["t0"] * SR); b = min(int(min(m["t1"], total) * SR), n_all)
        if off < 0: tr = np.r_[np.zeros((int(-off * SR), 2), np.float32), tr]; off = 0
        tr = tr[int(off * SR):]
        if len(tr) < b - a and m.get("loop"): tr = np.tile(tr, ((b - a) // len(tr) + 1, 1))
        b = min(b, a + len(tr)); L = b - a
        if L <= 0: continue
        x = tr[:L].copy()
        fi, fo = max(int(m.get("fade_in", 0.3) * SR), int(0.01 * SR)), max(int(m.get("fade_out", 2.0) * SR), int(0.01 * SR))
        fi, fo = min(fi, L), min(fo, L)
        x[:fi] *= (np.sin(np.linspace(0, np.pi / 2, fi)) ** 2)[:, None]
        x[-fo:] *= (np.linspace(1, 0, fo) ** 1.5)[:, None]
        gg = g[a:b]
        carve = m.get("carve", 3.0)
        if carve:                                                     # «вырез» под голос: середина музыки уходит глубже
            mid = signal.sosfiltfilt(vb, x, axis=0).astype(np.float32)
            x += mid * (10 ** (-carve * gg / 20) - 1)[:, None]
        db = m.get("db", -16) - m.get("duck", 12) * gg
        if m.get("gain"): db = db + _ramp_db(L, m["t0"], m["gain"])
        cd = m.get("clip_db", 30)
        if cd and clips: db = db + _ramp_db(L, m["t0"], [[c0, c1, -cd, 0.15] for c0, c1 in clips])
        x *= (10 ** (db / 20))[:, None]
        bed[a:b] += x
    return bed


def voice_track(ep, out, res):
    """Голос + звук клипов (mix) и звуки монтажа (sfx) по таймлайну, моно; total — длина ролика до ускорения."""
    au = os.path.join(ep, "audio")
    src = os.path.join(au, "voice_chain.wav") if os.path.exists(os.path.join(au, "voice_chain.wav")) else os.path.join(au, "voice_final.wav")
    v = read_wav(src); total = sum(p["dur"] for p in out)
    mix = np.zeros(int(total * SR) + SR, np.float32); sfx = np.zeros_like(mix)
    wh = read_wav("assets/fx/sfx/whoosh.mp3")
    styles = TR.pick(out); cache = {}
    ov_t = [p["t0"] + at for p in out if p["v0"] is not None and p["spec"].get("over") for _, at, _ in OV.sounds(p, res, os.path.basename(ep))]
    near_ov = lambda t: any(abs(t - x) < 0.3 for x in ov_t)   # приёмка звука №7: связка/переход рядом со звуком наложения — без своего звука
    def put(name, at, vol):
        if name not in cache: cache[name] = _sfx(name)
        s = cache[name]
        if s is None: return
        a = int(at * SR); s = s[:len(sfx) - a]; sfx[a:a + len(s)] += s * vol
    for k, p in enumerate(out):
        a = int(round(p["t0"] * SR))                                   # №6 приёмка звука: round, иначе дыра/нахлёст в 1 отсчёт на стыках
        name, vol = TR.SFX.get(styles[k], (None, 0))
        if name and not near_ov(p["t0"]): put(name, max(0, p["t0"] - 0.08), vol)   # звук перехода чуть раньше картинки
        if p["v0"] is not None and p["spec"].get("seq"):              # связки внутри реплики — тоже со звуком
            last_t = p["t0"]
            for j, st in enumerate(seq_starts(p, res)[1:], 1):
                if p["t0"] + st - last_t < 1.5 or near_ov(p["t0"] + st): continue   # приёмка 13.12: не чаще раза в 1,5 с
                sn, sv = TR.SFX[SEQ_TR[(p["i"] + j) % len(SEQ_TR)]]; put(sn, p["t0"] + st - 0.08, sv); last_t = p["t0"] + st
        if p["v0"] is not None and p["spec"].get("over"):              # 18.12: звук появления тезиса / цифры «от руки» — по смыслу
            for nm, at, vol in OV.sounds(p, res, os.path.basename(ep)):
                if nm in ("ding", "boom"):
                    s_ = synth(nm, 1.6); a_ = int((p["t0"] + at) * SR); s_ = s_[:len(sfx) - a_]; sfx[a_:a_ + len(s_)] += s_ * vol
                else: put(nm, p["t0"] + at, vol)
        if p["v0"] is not None and p["kind"] == "card":               # карточки/анимации — звук появления
            if styles[k] == "cut": put("pop_soft", p["t0"] + 0.25, 0.30)
            else: put("pop_soft", p["t0"] + 0.6, 0.2)                 # после вжуха перехода — позже и тише (приёмка 13.12)
        if p["v0"] is not None:
            v0 = int(round(p["v0"] * SR)); nn = int(round((p["t0"] + p["v1"] - p["v0"]) * SR)) - a
            seg = v[v0:v0 + nn]; mix[a:a + len(seg)] += seg
        else:
            k2 = p["spec"]["kind"]
            if k2 == "sting": s = synth("hit", p["dur"]); sfx[a:a + len(s)] += s * 0.9
            elif k2 == "chapter":
                s = synth("drone", p["dur"]); sfx[a:a + len(s)] += s
                if p["spec"].get("whoosh"): sfx[a:a + len(wh)] += wh[:len(sfx) - a] * 0.35
            elif k2 == "clip":
                c = read_wav(p["spec"]["path"])[int(p["spec"].get("start", 0) * SR):][:int(p["dur"] * SR)]; mix[a:a + len(c)] += c * 0.9
    return mix, sfx, total


def clip_spans(out):
    return [(p["t0"], p["t0"] + p["dur"]) for p in out if p["v0"] is None and p["spec"]["kind"] == "clip"]


def full_mix(ep, out, res):
    """Голос + звуки + музыка (если есть music.json). Стерео (N, 2), если есть музыка, иначе моно."""
    mix, sfx, total = voice_track(ep, out, res)
    mj = os.path.join(ep, "music.json")
    if not os.path.exists(mj): return mix + sfx, total
    bed = _music_bed(json.load(open(mj, encoding="utf-8")), total, mix, clip_spans(out))
    return (mix + sfx)[:, None] + bed, total


def headroom(x, peak=0.97):
    """Промежуточный _mix.wav — 16 бит: голос + свист переходов местами > 0 дБFS и срезались бы. Опускаем целиком
    (громкость потом всё равно выставит loudnorm, баланс не меняется)."""
    m = float(np.abs(x).max()); return x * (peak / m) if m > peak else x


def final(ep, od, speed=1.1):
    out, beats, res = timeline(ep)
    full, total = full_mix(ep, out, res); full = headroom(full)
    write_wav(full, os.path.join(od, "_mix.wav"), ch=full.shape[1] if full.ndim == 2 else 1)
    lst = os.path.join(od, "list.txt"); nlim = int(os.environ.get("LIMIT", len(out)))     # LIMIT — пробный кусок из первых N кусков
    open(lst, "w").write("".join(f"file 'p_{k:03d}.mp4'\n" for k in range(min(nlim, len(out)))))
    # скорость всего ролика 1.1× (владелец 12.12: сначала «1.2× ко всему видео», после пробы — «будем в 1.1х видео делать»): картинка setpts, звук atempo (высота голоса сохраняется)
    vf = f"setpts=PTS/{speed},fps={FPS}" if speed != 1 else "null"
    af = (f"atempo={speed}," if speed != 1 else "") + MASTER_AF
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(od, "_mix.wav"),
                    "-vf", vf, "-af", af, "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest", os.path.join(od, "final.mp4")], check=True)
    print(os.path.join(od, "final.mp4"), f"{total / speed / 60:.2f} мин (×{speed})")


if __name__ == "__main__":
    ep = sys.argv[1].rstrip("/"); cmd = sys.argv[2]
    if cmd == "heygen-audio": heygen_audio(ep)
    elif cmd == "render":
        only = None
        if "--only" in sys.argv: only = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")}
        render(ep, sys.argv[3], only, "--still" in sys.argv)
    elif cmd == "final": final(ep, sys.argv[3], float(os.environ.get("SPEED", "1.1")))
