"""Музыкальный супервайзер «Рынков»: численный анализ треков и голоса → выбор музыки → music.json → проверка микса.
Ушами не слушаем — меряем: громкость по времени (LUFS, BS.1770), энергию по полосам, яркость, онсеты/темп,
нарастания, удары/дропы, тихие места; голос — где плотная речь, где паузы, его громкость.

    python3 pipeline/mk/music_supervisor.py analyze samples/music/<ep>/*.mp3            # отчёт по трекам
    python3 pipeline/mk/music_supervisor.py voice episodes/<ep>                           # отчёт по голосу и таймлайну
    python3 pipeline/mk/music_supervisor.py propose episodes/<ep> samples/music/<ep> [--mid T0,T1] [--mid-drop T] [--fake-end] [--hook-break T0,T1] [--write]
        # выбор треков по числам + расстановка: хук (удар → заставка канала, обрыв на клип), середина (отрезок --mid выбирает
        # супервайзер по смыслу, дроп — на смену кадра --mid-drop, --fake-end — «ложный финал» и обрыв), финал (последний аккорд →
        # последняя фраза); уровни — от громкости голоса (TARGET LU ниже). №1: --mid 249.55,306.2 --mid-drop 257.75 --fake-end
        # №2: --mid 461.82,534.62 --mid-drop 463.70 --hook-break 33.95,36.27
        # №3: --mid 211.56,300.25 --mid-drop 212.06 --hook-break 62.43,70.83 --outro-start 742.17
        #     (--outro-start T: финал начинается ровно в T — на реплике-возврате к герою; последний аккорд — всё так же на последнюю фразу)
    python3 pipeline/mk/music_supervisor.py calibrate episodes/<ep>                       # подгонка db по замеру на миксе
    python3 pipeline/mk/music_supervisor.py check episodes/<ep> <out_dir>                 # микс без видео, уровни, true peak, фрагменты

Правила (владелец 12.12): хук (до заставки канала) — мощная, нагнетающая; потом пауза без музыки; середина — «вайбовая»
вставка 60–90 с на смысловом повороте (не под самое серьёзное); финал — последние ~35–45 с, кульминация к последней фразе.
Музыка всегда тише голоса: под речью ≈ на 18–22 LU ниже голоса, в паузах заметнее; хук громче середины.
Уроки приёмки №2 (13.12): хук под речью был на 12–15 LU ниже голоса — громко → для хука duck 11 (db ≈ −7), цель 19 LU;
дроп середины — внутрь заставки главы (≈ +0,5 с), а не на первое слово (вход трека 0,3 с); нарастание трека к концу
(финал, хук) — не под речь: calibrate выравнивает музыку под речью окнами 3 с в полосу 18–22 LU (вырезы gain с меткой "level").
Удар трека хука — ровно на заставку канала (kind=sting); под клипом со своим звуком музыка почти исчезает (dips).
"""
import json, os, subprocess, sys
import numpy as np
from scipy import signal

SR = 44100
HOP = 0.1                     # шаг кривых, с


# ---------------- чтение ----------------
def load(path, ch=1, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", str(ch), "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).copy()
    return x.reshape(-1, ch) if ch > 1 else x


# ---------------- громкость (ITU-R BS.1770) ----------------
def _kw_sos(sr=SR):
    # те же формулы, что в pyloudnorm: high-shelf +4 дБ @1681 Гц и high-pass @38 Гц
    def shelf(G, Q, fc):
        A = 10 ** (G / 40); w0 = 2 * np.pi * fc / sr; al = np.sin(w0) / (2 * Q); c = np.cos(w0)
        b = [A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)]
        a = [(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al]
        return np.r_[b, a] / a[0]
    def hp(Q, fc):
        w0 = 2 * np.pi * fc / sr; al = np.sin(w0) / (2 * Q); c = np.cos(w0)
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
        return np.r_[b, a] / a[0]
    return np.vstack([shelf(4.0, 1 / np.sqrt(2), 1681.97), hp(0.5, 38.13)])


def kpow(x, sr=SR):
    """K-взвешенная мощность по отсчётам (стерео — сумма каналов)."""
    y = signal.sosfilt(_kw_sos(sr), x, axis=0)
    p = y ** 2
    return p.sum(axis=1) if p.ndim > 1 else p


def curve(p, win, hop=HOP, sr=SR):
    """Громкость (LUFS) окном win с шагом hop по мощности p. Возвращает массив по кадрам hop (центр окна)."""
    c = np.concatenate([[0], np.cumsum(p, dtype=np.float64)])
    n = int(len(p) / (hop * sr)); w = int(win * sr); h = hop * sr
    idx = (np.arange(n) * h + h / 2).astype(int)
    a = np.clip(idx - w // 2, 0, len(p)); b = np.clip(idx + w // 2, 0, len(p))
    ms = (c[b] - c[a]) / np.maximum(1, b - a)
    return -0.691 + 10 * np.log10(ms + 1e-12)


def integrated(p, sr=SR, mask=None):
    """Интегральная громкость с гейтами −70/−10 LU (блоки 400 мс, шаг 100 мс). mask — какие блоки учитывать."""
    m = curve(p, 0.4, 0.1, sr)
    if mask is not None: m = m[mask[:len(m)]]
    m = m[m > -70]
    if not len(m): return -99.0
    g = -0.691 + 10 * np.log10(np.mean(10 ** ((m + 0.691) / 10))) - 10
    m = m[m > g]
    return float(-0.691 + 10 * np.log10(np.mean(10 ** ((m + 0.691) / 10))))


def lra(st):
    s = st[st > -70]
    if not len(s): return 0.0
    g = -0.691 + 10 * np.log10(np.mean(10 ** ((s + 0.691) / 10))) - 20
    s = s[s > g]
    return float(np.percentile(s, 95) - np.percentile(s, 10))


# ---------------- спектр, онсеты, темп ----------------
BANDS = [("суб", 20, 60), ("бас", 60, 250), ("сер", 250, 2000), ("през", 2000, 6000), ("возд", 6000, 16000)]


def spectro(x, n=2048, hop=512):
    f, t, Z = signal.stft(x, SR, nperseg=n, noverlap=n - hop, boundary=None, padded=False)
    return f, t, np.abs(Z)


def analyze_track(path):
    xs = load(path, 2); x = xs.mean(axis=1)
    dur = len(x) / SR; p = kpow(xs)
    st = curve(p, 3.0); mom = curve(p, 0.4)
    I = integrated(p)
    f, t, S = spectro(x)
    P = S ** 2
    bands = {nm: 10 * np.log10(P[(f >= lo) & (f < hi)].sum(axis=0) + 1e-12) for nm, lo, hi in BANDS}
    tot = 10 * np.log10(P.sum(axis=0) + 1e-12)
    cen = (f[:, None] * P).sum(axis=0) / (P.sum(axis=0) + 1e-12)
    # спектральный поток (онсеты), в основном по низам/серединам — там удары
    L = np.log1p(S * 100)
    flux = np.maximum(0, np.diff(L, axis=1)).sum(axis=0); flux = np.r_[0, flux]
    fr = SR / 512
    on = flux - signal.medfilt(flux, 31)
    bpm, conf = tempo(np.maximum(on, 0), fr)
    # удары: резкий скачок низов (бас+суб) + момент. громкость; сила = рост мощности за 0,15 с против среднего за 1,5 с до
    low = 10 * np.log10(P[(f >= 20) & (f < 250)].sum(axis=0) + 1e-12)
    k1 = int(0.15 * fr); k2 = int(1.5 * fr)
    hits = []
    for i in range(k2, len(low) - k1):
        jump = low[i:i + k1].max() - np.mean(low[i - k2:i])
        jt = tot[i:i + k1].max() - np.mean(tot[i - k2:i])
        hits.append((t[i], jump, jt))
    hits = np.array(hits)
    imp = []                                               # топ-удары с подавлением соседей (±2 с)
    if len(hits):
        score = hits[:, 1] * 0.6 + hits[:, 2] * 0.4
        # удар в громком месте ценнее: прибавка за уровень моментальной громкости после удара
        lvl = np.array([mom[min(len(mom) - 1, int((tt + 0.3) / HOP))] for tt in hits[:, 0]])
        score = score + 0.5 * (lvl - I)
        order = np.argsort(-score)
        for j in order:
            tt = hits[j, 0]
            if all(abs(tt - q[0]) > 2.0 for q in imp):
                imp.append((float(tt), float(score[j]), float(hits[j, 1]), float(lvl[j])))
            if len(imp) >= 6: break
    # нарастания: участки ≥4 с, где кратковременная громкость растёт ≥ 5 LU
    builds = []
    s1 = curve(p, 1.0)
    i = 0; nwin = int(4 / HOP)
    while i < len(s1) - nwin:
        j = i + nwin
        if s1[j] - s1[i] >= 5 and np.mean(np.diff(s1[i:j]) > -0.3) > 0.75:
            while j + 5 < len(s1) and s1[j + 5] >= s1[j] - 0.5: j += 5
            builds.append((round(i * HOP, 1), round(j * HOP, 1), round(float(s1[j] - s1[i]), 1))); i = j
        else: i += 5
    # тихие места (кратковременная громкость на 10+ LU ниже интегральной)
    quiet = _runs(st < I - 10, 1.0)
    # куски по 5 с: громкость и яркость — «форма» трека
    seg = []
    for a in np.arange(0, dur, 5):
        ia, ib = int(a / HOP), int(min(dur, a + 5) / HOP)
        ja, jb = np.searchsorted(t, a), np.searchsorted(t, a + 5)
        seg.append(dict(t=float(a), st=float(np.mean(st[ia:ib])) if ib > ia else -99,
                        cen=float(np.median(cen[ja:jb])) if jb > ja else 0,
                        low=float(np.mean(low[ja:jb])) if jb > ja else -99))
    # конец: обрыв или хвост — громкость последних 0,5 с против пика
    tail = float(curve(p, 0.5)[-3:].mean() - st.max())
    # насколько трек «спорит» с голосом: доля энергии в 1–4 кГц
    vb = P[(f >= 1000) & (f < 4000)].sum() / P.sum()
    return dict(file=path, dur=round(dur, 2), lufs=round(I, 1), lra=round(lra(st), 1), bpm=round(bpm, 1), bpm_conf=round(conf, 2),
                cen=int(np.median(cen)), voice_band=round(float(vb), 3), peak_t=round(float(np.argmax(st) * HOP), 1),
                st_std=round(float(np.std(st[st > -60])), 1), impacts=imp, builds=builds, quiet=quiet, seg=seg, end_db=round(tail, 1),
                band_mean={k: round(float(np.mean(v)), 1) for k, v in bands.items()}, st=st, mom=mom)


def tempo(env, fr, lo=60, hi=180):
    e = env - env.mean()
    ac = np.correlate(e, e, "full")[len(e) - 1:]
    ac /= ac[0] + 1e-12
    lags = np.arange(int(fr * 60 / hi), int(fr * 60 / lo))
    k = lags[np.argmax(ac[lags])]
    # уточнение параболой
    if 1 <= k < len(ac) - 1:
        a, b, c = ac[k - 1], ac[k], ac[k + 1]; d = 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
    else: d = 0
    return 60 * fr / (k + d), float(ac[k])


def _runs(mask, min_len, hop=HOP):
    out = []; i = 0; n = len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]: j += 1
            if (j - i) * hop >= min_len: out.append((round(i * hop, 1), round(j * hop, 1)))
            i = j
        else: i += 1
    return out


def print_track(a):
    nm = os.path.basename(a["file"])
    print(f"\n== {nm}: {a['dur']} с, {a['lufs']} LUFS, LRA {a['lra']} LU, темп ≈{a['bpm']} BPM (уверенность {a['bpm_conf']}), "
          f"яркость {a['cen']} Гц, доля 1–4 кГц {a['voice_band']}, пик громкости на {a['peak_t']} с, разброс {a['st_std']} LU, "
          f"конец {a['end_db']} дБ от пика")
    print("   полосы, дБ:", a["band_mean"])
    print("   форма (5 с: LUFS / яркость Гц / низ дБ):")
    print("   " + " ".join(f"{s['t']:>4.0f}:{s['st']:5.1f}/{s['cen']:4.0f}/{s['low']:4.0f}" for s in a["seg"]))
    print("   удары (t, сила, скачок низа, громкость после):", [(round(q[0], 2), round(q[1], 1), round(q[2], 1), round(q[3], 1)) for q in a["impacts"]])
    print("   нарастания (от, до, +LU):", a["builds"], "  тихие места:", a["quiet"])


# ---------------- голос и таймлайн ----------------
def episode_voice(ep):
    sys.path.insert(0, os.path.dirname(__file__))
    import lazy_ep as L
    out, beats, res = L.timeline(ep)
    mix, sfx, total = L.voice_track(ep, out, res)
    return out, res, mix, sfx, total


def talk_mask(v, hop=HOP):
    """Где идёт речь (по кадрам hop): огибающая 50 мс выше порога (−35 дБ от 95-го перцентиля речи)."""
    k = int(0.05 * SR); env = np.sqrt(np.convolve(v ** 2, np.ones(k) / k, mode="same"))
    ref = np.percentile(env[env > 1e-4], 95) if np.any(env > 1e-4) else 1
    on = env > ref * 10 ** (-35 / 20)
    n = int(len(v) / (hop * SR))
    return np.array([on[int(i * hop * SR):int((i + 1) * hop * SR)].mean() > 0.5 for i in range(n)])


def voice_report(ep):
    out, res, mix, sfx, total = episode_voice(ep)
    p = kpow(mix); I = integrated(p); tm = talk_mask(mix)
    pauses = _runs(~tm, 0.4)
    print(f"ролик {total:.1f} с (после 1.1× — {total / 1.1:.1f}); голос {I:.1f} LUFS; речь {tm.mean() * 100:.0f} % времени; пауз ≥0,4 с: {len(pauses)}, "
          f"≥0,8 с: {sum(1 for a, b in pauses if b - a >= 0.8)}")
    marks = [(p_["t0"], p_["spec"]["kind"], p_["spec"].get("top", "") + " " + p_["spec"].get("bottom", "")) for p_ in out if p_["v0"] is None]
    print("вставки без голоса:", [(round(a, 2), k, s.strip()) for a, k, s in marks])
    print("плотность речи по 20 с (% времени говорит):")
    print(" ".join(f"{a:>3.0f}:{tm[int(a / HOP):int((a + 20) / HOP)].mean() * 100:3.0f}" for a in np.arange(0, total, 20)))
    return dict(I=I, tm=tm, pauses=pauses, out=out, res=res)


# ---------------- выбор ----------------
def score_roles(A):
    """Оценки треков под роли. Чем больше, тем лучше. Только числа — характер из промпта не используем."""
    sc = {}
    for nm, a in A.items():
        st = np.array([s["st"] for s in a["seg"]]); n = len(st)
        imp = max([q[1] for q in a["impacts"]] + [0]); late_imp = max([q[1] for q in a["impacts"] if q[0] > a["dur"] * 0.5] + [0])
        build = sum(b[2] for b in a["builds"])
        rise = float(np.mean(st[n // 2:]) - np.mean(st[:n // 3]))          # вторая половина громче начала
        fin = max([q[1] for q in a["impacts"] if q[0] > a["dur"] * 0.8] + [0])     # финальный удар в последних 20 % (под заставку)
        # хук: финальный удар + сплошное нарастание; частые «стоп-дропы» (много коротких нарастаний) ценятся меньше
        hook = 2.0 * fin + 2.0 * rise + 0.3 * build + 0.3 * late_imp + 0.5 * (a["lufs"] + 14) - 15 * a["voice_band"]
        steady = -a["st_std"] - 0.5 * a["lra"]
        mid = 3 * steady + 4 * a["bpm_conf"] - 25 * a["voice_band"] - 0.5 * len(a["quiet"]) - 0.3 * max(0, imp - 10)
        climax_late = a["peak_t"] / a["dur"]
        outro = 2.0 * rise + 10 * climax_late + 0.4 * build + (3 if a["end_db"] < -12 else 0) - 10 * a["voice_band"]
        sc[nm] = dict(hook=round(hook, 1), mid=round(mid, 1), outro=round(outro, 1))
    return sc


def pick(A, sc):
    best = {}
    for role, pre in (("hook", "hook"), ("mid", "mid"), ("outro", "outro")):
        cand = [n for n in A if n.startswith(pre)] or list(A)
        best[role] = max(cand, key=lambda n: sc[n][role])
    return best


def v2t(out, vt):
    """Время голоса → время ролика."""
    for p in out:
        if p["v0"] is not None and p["v0"] - 1e-6 <= vt < p["v1"] + 1e-6: return p["t0"] + vt - p["v0"]
    return None


def onset_at(path, t, win=0.6):
    """Точное начало удара около t (с трека): где громкость 50 мс прыгает сильнее всего."""
    x = load(path); c = curve(kpow(x), 0.05, 0.01)
    a, b = max(40, int((t - win) / 0.01)), min(len(c) - 15, int((t + win) / 0.01))
    # скачок: 150 мс после против 400 мс до (ровные бочки не мешают, удар после паузы/подводки — выигрывает)
    jump = [np.mean(c[j:j + 15]) - np.mean(c[j - 40:j]) for j in range(a, b)]
    j = a + int(np.argmax(jump))
    return round(j * 0.01 - 0.025, 2)


def last_hit(path, frac=0.7, min_jump=10.0):
    """Отдельный финальный удар/аккорд после провала в последних 30 % трека (скачок ≥ min_jump дБ), иначе None."""
    x = load(path); c = curve(kpow(x), 0.05, 0.01); n = len(c); top = np.max(c)
    best = None
    for j in range(max(40, int(n * frac)), n - 15):
        jump = np.mean(c[j:j + 15]) - np.mean(c[j - 40:j])
        if jump >= min_jump and np.max(c[j:j + 15]) >= top - 12: best = (j * 0.01 - 0.025, jump)
    return round(best[0], 2) if best else None


def find_jump(path, need, lo, hi):
    """Музыкальная склейка для удлинения на ≈need с: ищем повтор (период цикла) по спектру и место склейки b → a=b−L внутри
    ровной части [lo, hi], где звучание до и после совпадает лучше всего. Возвращает (b, a, L, сходство)."""
    x = load(path); f, t, S = spectro(x, 2048, 512)
    B = np.log1p(S[(f > 30) & (f < 8000)] * 100); B = B / (np.linalg.norm(B, axis=0, keepdims=True) + 1e-9)
    fr = SR / 512; i0, i1 = int(lo * fr), int(hi * fr)
    best = None
    for L in range(int((need - 0.5) * fr), int((need + 6) * fr)):
        if i1 - L - i0 < fr * 2: break
        sim = float(np.mean(np.sum(B[:, i0 + L:i1] * B[:, i0:i1 - L], axis=0)))
        if best is None or sim > best[1] + 0.002: best = (L, sim)
    L = best[0]; w = int(1.5 * fr)
    cand = []
    for b in range(i0 + L + w, i1 - w, 4):
        sim = float(np.mean(np.sum(B[:, b - w:b + w] * B[:, b - L - w:b - L + w], axis=0)))
        cand.append((sim, b))
    sim, b = max(cand)
    return round(b / fr, 3), round((b - L) / fr, 3), round(L / fr, 3), round(sim, 3)


def final_chord(a):
    """Последний сильный аккорд перед затуханием: последний момент, где моментальная громкость ≥ пик−3, после него — спад."""
    m = a["mom"]; top = np.max(m)
    idx = np.where(m >= top - 3)[0]
    return round(float(idx[-1] * HOP), 1)


def level_for(a, t_a, t_b, voice_I, below, duck):
    """db (в паузах) так, чтобы музыка под речью была на below LU ниже голоса (по громкости трека на используемом куске)."""
    st = a["st"][int(t_a / HOP):int(t_b / HOP)]; st = st[st > -60]
    ref = float(np.percentile(st, 70)) if len(st) else a["lufs"]
    return round(voice_I - below - ref + duck, 1)


TARGET = {"hook": 19.0, "mid": 21.0, "outro": 20.0}     # LU ниже голоса под речью (финал — по кульминации); хук громче середины
DUCK = {"hook": 11.0, "mid": 8.0, "outro": 8.0}         # в паузах музыка на столько дБ громче, чем под речью (хук — 11, урок №2)
BAND = {"hook": (18.0, 22.0), "mid": (19.0, 22.5), "outro": (19.0, 22.5)}   # выравнивание: под речью не громче/не тише, LU ниже голоса
LEVEL_WIN = 3.0                                         # окно выравнивания, с
BOOST = {"hook": 0.0, "mid": 2.0, "outro": 0.0}         # подъём тихих окон: хук и финал — нет (их нарастание/тихое вступление — задумка)
STING_UP = 7.0                                          # удар хука на заставке канала (голоса нет) — громче, почти вровень с голосом


def propose(ep, mdir, write=False, mid=None, mid_drop=None, mid_fake_end=False, breaks=(), outro_start=None, pick_over=None):
    files = sorted(f for f in os.listdir(mdir) if f.endswith(".mp3"))
    A = {f[:-4]: analyze_track(os.path.join(mdir, f)) for f in files}
    for a in A.values(): print_track(a)
    sc = score_roles(A); best = pick(A, sc)
    print("\nоценки ролей:", json.dumps(sc, ensure_ascii=False)); print("выбор по числам:", best)
    if pick_over: best.update(pick_over); print("выбор супервайзера (смысл/форма трека):", best)
    V = voice_report(ep); out, res = V["out"], V["res"]
    vI = V["I"] + 3.01                                   # голос моно → в стерео-миксе (оба канала)
    total = sum(p["dur"] for p in out)
    sting = next(p for p in out if p["v0"] is None and p["spec"]["kind"] == "sting")
    clips = [(p["t0"], p["t0"] + p["dur"]) for p in out if p["v0"] is None and p["spec"]["kind"] == "clip" and p["t0"] < sting["t0"]]
    clips += list(breaks)                                # ручной обрыв хука (--hook-break T0,T1: музыка молчит на фразе-ударе)
    spec = []
    # --- хук: главный поздний удар — на заставку канала; клип со своим звуком — музыка обрывается с картинкой и возвращается после
    h = A[best["hook"]]; hf = h["file"]
    late = [q for q in h["impacts"] if q[0] > h["dur"] * 0.8]                      # финальный удар — в последних 20 % трека
    # удар, а не начало райзера: после него громко (≥ интегральной громкости трека); из таких — самый поздний (№3: hook_b 84.0, а не 89.8)
    loud = [q for q in late if q[3] >= h["lufs"]] or late
    # нет ударов в последних 20 % → last_hit (№6: impacts не увидели удар 91.5 после провала, фолбэк брал средний удар 56.4 — хук играл до 120 с)
    hit = onset_at(hf, max(loud, key=lambda q: q[0])[0] if loud else (last_hit(hf) or
                   max((q for q in h["impacts"] if q[0] > h["dur"] * 0.5), key=lambda q: q[1])[0]))
    st0 = round(sting["t0"], 2)
    # конец — когда хвост удара затих (на 12 LU ниже интегральной), а не конец файла: дальше в треке может быть ещё райзер
    mo = h["mom"]; k = next((i for i in range(int((hit + 1.0) / HOP), len(mo)) if mo[i] < h["lufs"] - 12), len(mo))
    end = round(st0 + (k * HOP - hit) + 0.5, 2)
    db = level_for(h, 8, hit, vI, TARGET["hook"], DUCK["hook"])
    base = dict(file=hf, db=db, duck=DUCK["hook"], role="hook")
    if clips:
        c0, c1 = clips[0]
        spec.append(dict(base, t0=0.0, t1=round(c0, 2), offset=0.0, fade_in=0.02, fade_out=0.0, note="обрыв с картинкой",
                         db=level_for(h, 0, c0, vI, TARGET["hook"], DUCK["hook"])))
        # трек возвращается после мема: если рядом удар трека — ставим вход на него
        tt = hit - (st0 - c1)
        near = [onset_at(hf, q[0]) for q in h["impacts"] if abs(q[0] - tt) < 1.0]
        hm = c1 - (tt - near[0]) if near else -1                   # где этот удар окажется в ролике
        t0 = round(hm - 0.04, 2) if hm >= c1 - 0.15 else round(c1, 2)
        spec.append(dict(base, t0=t0, t1=end, hit=hit, hit_at=st0, fade_in=0.02 if hm >= c1 - 0.15 else 0.3, fade_out=1.0, clip_db=0,
                         gain=[[st0 - 0.2, end, STING_UP, 0.2]], note="удар трека = заставка канала"))
    else:
        spec.append(dict(base, t0=0.0, t1=end, hit=hit, hit_at=st0, fade_in=0.02, fade_out=1.0, gain=[[st0 - 0.2, end, STING_UP, 0.2]]))
    # --- середина: отрезок задаёт супервайзер (смысл), дроп трека — на смену кадра/фразы
    m = A[best["mid"]]; mf = m["file"]
    # дроп = самый ранний из сильных ударов (вход грува после вступления)
    drop = onset_at(mf, min(q[0] for q in m["impacts"] if q[1] > 0.8 * m["impacts"][0][1])) if m["impacts"] else 0.0
    if mid is None:                                       # по умолчанию — 70 с вокруг середины, по границам кусков
        cuts = [p["t0"] for p in out if p["v0"] is not None]
        mid = (min(cuts, key=lambda t: abs(t - total / 2 + 35)), min(cuts, key=lambda t: abs(t - total / 2 - 35)))
    m0, m1 = mid; at = mid_drop if mid_drop else m0 + drop
    off = round(drop - (at - m0), 2)
    e = dict(file=mf, t0=round(m0, 2), t1=round(m1, 2), offset=max(0.0, off), db=level_for(m, 10, 60, vI, TARGET["mid"], DUCK["mid"]),
             duck=DUCK["mid"], fade_in=0.3 if at - m0 < 1.5 else 1.5,                 # дроп в заставке главы — вход трека сразу
             fade_out=0.0 if mid_fake_end else 2.5, role="mid", note=f"дроп трека {drop} с → {round(at, 2)}")
    if mid_fake_end:                                      # «ложный финал»: музыка поднимается на последней фразе и обрывается
        e["gain"] = [[round(m1 - 2.6, 2), round(m1, 2), 6.0, 0.4]]
    else:                                                 # трек сам доигрывает свою концовку к концу отрезка; не хватает — склейка
        st = m["st"]; steady = float(np.median(st[int(drop / HOP):int(m["dur"] * 0.85 / HOP)]))
        o_st = max(i for i in range(len(st)) if st[i] >= steady - 3) * HOP          # начало концовки трека
        done = next((i * HOP for i in range(int(o_st / HOP), len(st)) if st[i] < steady - 18), m["dur"])
        reach = max(0.0, off) + (m1 - m0)
        if reach > o_st:
            need = reach - done
            if need > 1.0:
                b, a, L, sim = find_jump(mf, need, drop + 2, o_st - 1)
                e["jump"] = [b, a]; reach -= L
                print(f"середина: склейка трека {b} → {a} с (повтор {L} с, сходство {sim}); трек доигрывает концовку к {m1}")
            e["fade_out"] = 1.0
        e["note"] += f"; в конце отрезка трек на {reach:.1f} с (концовка трека {o_st:.1f}–{done:.1f})"
    spec.append(e)
    # --- финал: последний аккорд трека — на начало последней фразы (за ≥3,5 с до конца), оркестр/кульминация — перед ней,
    #     хвост аккорда звучит под прощанием до конца ролика; естественная динамика трека = нарастание к концу
    o = A[best["outro"]]; of = o["file"]
    lh = last_hit(of)                                     # отдельный финальный аккорд после провала — он и ставится на фразу
    ch = lh if lh else onset_at(of, final_chord(o) - 0.2, 0.5)
    sent = [v2t(out, w["start"]) for k, w in enumerate(res["words"]) if k == 0 or res["words"][k - 1]["word"].rstrip("»\"").endswith((".", "!", "?"))]
    sent = [t for t in sent if t is not None and total - t >= 3.5]
    target = max(sent)
    t0 = round(target - 0.05 - ch, 2); off0 = 0.0
    if outro_start is not None:                           # финал с заданной реплики: аккорд всё так же на последнюю фразу
        if outro_start >= t0: off0 = round(outro_start - t0, 2); t0 = round(outro_start, 2)       # вступление трека пропускаем
        else: print(f"финал: трек короче отрезка — начнётся в {t0} (а не в {outro_start})")
    ent = [q for q in o["impacts"] if o["dur"] * 0.3 < q[0] < ch - 3 and q[3] > o["lufs"]]
    en = onset_at(of, max(ent, key=lambda q: q[1])[0]) if ent else None
    z = t0 - off0                                          # где в ролике был бы 0 трека
    print(f"финал: последний аккорд трека {ch} с → {z + ch:.2f} (последняя фраза с {target:.2f}); трек с {t0} (с {off0} с трека)"
          + (f"; вход кульминации ({en} с) → {z + en:.2f}" if en else ""))
    # затухающий аккорд «подтянуть» — только после последнего слова (урок №2: подъём не под речь)
    w_end = max(v2t(out, w["end"] - 1e-3) or 0 for w in res["words"])
    gain = [[round(w_end + 0.1, 2), round(total, 2), 6.0, 0.5]] if total - w_end >= 1.0 else []
    e = dict(file=of, t0=t0, t1=round(total, 2), offset=off0, db=level_for(o, en or 0, ch, vI, TARGET["outro"], DUCK["outro"]),
             duck=DUCK["outro"], fade_in=0.5 if off0 < 1 else 1.5, fade_out=0.8, role="outro",
             note=f"последний аккорд {ch} с → начало последней фразы {target:.2f}")
    if gain: e["gain"] = gain
    spec.append(e)
    print("\nmusic.json:"); print(json.dumps(spec, ensure_ascii=False, indent=1))
    if write:
        json.dump(spec, open(os.path.join(ep, "music.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("записано:", os.path.join(ep, "music.json"))
    return spec


# ---------------- проверка микса ----------------
def check(ep, od, speed=1.1):
    """Звук без видео: тот же микс, что в lazy_ep.final (голос, клипы, звуки монтажа, музыка), уровни музыки против голоса,
    мастер (1.1×, loudnorm −14, лимитер) → true peak, и три фрагмента по 25 с (хук, середина, финал) в mp3."""
    sys.path.insert(0, os.path.dirname(__file__))
    import lazy_ep as L
    os.makedirs(od, exist_ok=True)
    out, beats, res = L.timeline(ep)
    mix, sfx, total = L.voice_track(ep, out, res)
    spec = json.load(open(os.path.join(ep, "music.json"), encoding="utf-8"))
    bed = L._music_bed(spec, total, mix, L.clip_spans(out))
    pv = kpow(np.stack([mix, mix], 1)); pm = kpow(bed)          # голос в стерео-миксе — в обоих каналах
    Iv = integrated(pv); tm = talk_mask(mix)
    mm = curve(pm, 0.4); vv = curve(pv, 0.4); mst = curve(pm, 3.0); n = min(len(mm), len(vv), len(tm))
    print(f"голос {Iv:.1f} LUFS (интегр., в стерео)")
    print(f"{'отрезок':<34}{'муз. под речью':>15}{'в паузах':>10}{'голос−муз.':>12}{'макс. 3 с':>11}")
    rows = []
    for m in spec:
        a, b = int(m["t0"] / HOP), int(min(m["t1"], total) / HOP)
        a2, b2 = a + int(m.get("fade_in", 0.3) / HOP) + 5, b - int(m.get("fade_out", 2) / HOP) - 5
        sl = slice(a2, min(b2, n)); talk = tm[sl]; mus = mm[sl]
        mt = _pmean(mus[talk]); mp = _pmean(mus[~talk]) if (~talk).sum() > 3 else float("nan")
        d = Iv - mt
        rows.append(dict(role=m.get("role"), t0=m["t0"], t1=m["t1"], under=round(mt, 1), pauses=round(mp, 1), below=round(d, 1)))
        nm = f"{m.get('role', '')} {os.path.basename(m['file'])} {m['t0']:.1f}–{m['t1']:.1f}"
        print(f"{nm:<34}{mt:>12.1f} LU{mp:>7.1f} LU{d:>9.1f} LU{np.max(mst[a:b]):>8.1f} LU")
    for a, b in L.clip_spans(out):
        sl = slice(int((a + 0.3) / HOP), int((b - 0.3) / HOP))
        print(f"клип {a:.1f}–{b:.1f}: музыка {_pmean(mm[sl]):.1f} LUFS, звук клипа {_pmean(vv[sl]):.1f} LUFS")
    full = L.headroom((mix + sfx)[:, None] + bed)
    raw = os.path.join(od, "mix_raw.wav"); L.write_wav(full, raw, ch=2)
    fin = os.path.join(od, "mix.wav")                                # та же цепочка, что в lazy_ep.final
    af = (f"atempo={speed}," if speed != 1 else "") + L.MASTER_AF
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af, "-ar", "48000", "-c:a", "pcm_s16le", fin], check=True)
    meas = ebur(fin)
    print(f"мастер (×{speed}, loudnorm −14): {meas['I']} LUFS, true peak {meas['TP']} dBTP, LRA {meas['LRA']} LU → "
          + ("OK (≤ −1 dBTP)" if meas["TP"] <= -1.0 else "ПЕРЕГРУЗ"))
    for nm, t0 in fragments(spec, out).items():
        dst = os.path.join(od, f"{nm}.mp3")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0 / speed:.3f}", "-t", "25", "-i", fin, "-c:a", "libmp3lame", "-b:a", "192k", dst], check=True)
        print(f"{dst}: в готовом видео {t0 / speed:.1f}–{t0 / speed + 25:.1f} с (ролик до ускорения {t0:.1f}–{t0 + 25 * speed:.1f})")
    return rows, meas


def _under_talk(mm, tm, a, b):
    """Громкость музыки под речью на [a, b) с (кадры HOP) и доля кадров с речью."""
    n = min(len(mm), len(tm)); ia, ib = max(0, int(a / HOP)), min(n, int(b / HOP))
    if ib - ia < 3: return None, 0.0
    talk = tm[ia:ib]
    return (_pmean(mm[ia:ib][talk]) if talk.sum() >= 3 else None), float(talk.mean())


def _level_windows(m, total):
    """Окна выравнивания сегмента: от конца fade_in до начала fade_out, без участков с подъёмом gain (удар на заставке,
    аккорд после последнего слова — там голоса нет и музыка нарочно громче)."""
    a = m["t0"] + m.get("fade_in", 0.3) + 0.3; b = min(m["t1"], total) - m.get("fade_out", 2) - 0.3
    ups = [(q[0] - 1.0, q[1] + 1.0) for q in m.get("gain", []) if len(q) < 5 and q[2] > 0]
    w = []
    t = a
    while t + 1.0 < b:
        e = min(b, t + LEVEL_WIN)
        if b - e < 1.5: e = b                                   # хвост короче 1,5 с — в последнее окно
        if not any(u0 < e and t < u1 for u0, u1 in ups): w.append((round(t, 2), round(e, 2)))
        t = e
    return w


def calibrate(ep, iters=3):
    """Подгонка уровней в music.json по замеру на реальном миксе (карв, приглушение и форма трека дают погрешность
    1–3 LU относительно оценки по треку):
      1) db — чтобы музыка под речью в среднем была на TARGET LU ниже голоса (финал — по кульминации: вторая половина);
      2) выравнивание окнами 3 с: где трек сам нарастает и под речью громче полосы BAND — вырез gain, где проваливается
         ниже полосы — подъём (не больше BOOST; хук и финал не поднимаем). Записи выравнивания в gain помечены "level" и пересчитываются заново."""
    sys.path.insert(0, os.path.dirname(__file__))
    import lazy_ep as L
    out, beats, res = L.timeline(ep)
    mix, sfx, total = L.voice_track(ep, out, res)
    mj = os.path.join(ep, "music.json"); spec = json.load(open(mj, encoding="utf-8"))
    Iv = integrated(kpow(np.stack([mix, mix], 1))); tm = talk_mask(mix); clips = L.clip_spans(out)
    lev = []
    for m in spec:                                              # старое выравнивание — заново
        if m.get("gain"): m["gain"] = [q for q in m["gain"] if len(q) < 5]
        if not m.get("gain"): m.pop("gain", None)
        lev.append({w: 0.0 for w in _level_windows(m, total)} if m.get("role") in TARGET else {})

    def apply(m, lv):
        g = [q for q in m.get("gain", []) if len(q) < 5]; r = 0.6
        ws = sorted(lv.items())
        k = 0
        while k < len(ws):                                       # соседние окна с одинаковой поправкой — одной записью
            (a, b), d = ws[k]
            while k + 1 < len(ws) and abs(ws[k + 1][1] - d) < 0.05 and abs(ws[k + 1][0][0] - b) < 0.01: k += 1; b = ws[k][0][1]
            if abs(d) >= 0.25: g.append([round(a + r / 2, 2), round(b - r / 2, 2), round(d, 1), r, "level"])
            k += 1
        if g: m["gain"] = g
        else: m.pop("gain", None)

    for it in range(iters):
        bed = L._music_bed(spec, total, mix, clips); mm = curve(kpow(bed), 0.4)
        for m in spec:                                           # 1) общий уровень
            role = m.get("role")
            if role not in TARGET: continue
            a, b = m["t0"] + m.get("fade_in", 0.3) + 0.5, min(m["t1"], total) - m.get("fade_out", 2) - 0.5
            if role == "outro": a = max(a, b - 0.45 * (b - a))
            mt, _ = _under_talk(mm, tm, a, b)
            if mt is None: continue
            err = (Iv - mt) - TARGET[role]; m["db"] = round(m["db"] + err, 1)
            print(f"[{it + 1}] {role} {m['t0']:.1f}–{m['t1']:.1f}: под речью {Iv - mt:.1f} LU ниже голоса → db {m['db']} ({err:+.1f})")
        bed = L._music_bed(spec, total, mix, clips); mm = curve(kpow(bed), 0.4)
        for m, lv in zip(spec, lev):                             # 2) выравнивание окнами
            role = m.get("role")
            if role not in TARGET: continue
            lo, hi = BAND[role]
            for w in lv:
                mt, frac = _under_talk(mm, tm, *w)
                if mt is None or frac < 0.35: continue
                below = Iv - mt
                if below < lo: lv[w] = max(-12.0, lv[w] - (lo - below) * 0.9)
                elif below > hi: lv[w] = min(BOOST[role], lv[w] + (below - hi) * 0.9)
            apply(m, lv)
    bed = L._music_bed(spec, total, mix, clips); mm = curve(kpow(bed), 0.4)
    for m, lv in zip(spec, lev):
        if m.get("role") not in TARGET: continue
        b = [Iv - x for x, f in (_under_talk(mm, tm, *w) for w in lv) if x is not None and f >= 0.35]
        cut = [round(d, 1) for d in lv.values() if abs(d) >= 0.25]
        print(f"итог {m['role']} {m['t0']:.1f}–{m['t1']:.1f}: db {m['db']}, окна 3 с под речью {min(b):.1f}…{max(b):.1f} LU ниже голоса"
              f" (медиана {np.median(b):.1f}); поправки окон: {cut}")
    json.dump(spec, open(mj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def fragments(spec, out):
    """Фрагменты 25 с готового видео: начало хука; хук — до конца удара на заставке, середина — с входа музыки, финал — последние 25 с."""
    sting = next(p for p in out if p["v0"] is None and p["spec"]["kind"] == "sting")
    hook_end = sting["t0"] + 5.0
    mids = [m for m in spec if m.get("role") == "mid"] or spec[1:2]
    outs = [m for m in spec if m.get("role") == "outro"] or spec[-1:]
    return {"hook_open": 0.0, "hook": max(0, hook_end - 25 * 1.1), "mid": max(0, mids[0]["t0"] - 3), "outro": outs[-1]["t1"] - 25 * 1.1}


def _pmean(lufs):
    lufs = np.asarray(lufs); lufs = lufs[lufs > -70]
    return float(-0.691 + 10 * np.log10(np.mean(10 ** ((lufs + 0.691) / 10)))) if len(lufs) else -99.0


def ebur(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    def num(key):
        i = tail.find(key); return float(tail[i + len(key):].split()[0])
    return dict(I=num("I:"), LRA=num("LRA:"), TP=num("Peak:"))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "analyze":
        for f in sys.argv[2:]: print_track(analyze_track(f))
    elif cmd == "voice": voice_report(sys.argv[2].rstrip("/"))
    elif cmd == "propose":
        ar = sys.argv; mid = drop = None
        if "--mid" in ar: mid = tuple(float(v) for v in ar[ar.index("--mid") + 1].split(","))
        if "--mid-drop" in ar: drop = float(ar[ar.index("--mid-drop") + 1])
        brk = [tuple(float(v) for v in ar[ar.index("--hook-break") + 1].split(","))] if "--hook-break" in ar else []
        ost = float(ar[ar.index("--outro-start") + 1]) if "--outro-start" in ar else None
        # --pick hook=hook_a,mid=mid_b — выбор супервайзера поверх чисел (форма трека/смысл: напр. хук без «стоп-дропов»)
        pk = dict(kv.split("=") for kv in ar[ar.index("--pick") + 1].split(",")) if "--pick" in ar else None
        propose(ar[2].rstrip("/"), ar[3], "--write" in ar, mid, drop, "--fake-end" in ar, brk, ost, pk)
    elif cmd == "calibrate": calibrate(sys.argv[2].rstrip("/"))
    elif cmd == "check": check(sys.argv[2].rstrip("/"), sys.argv[3])
