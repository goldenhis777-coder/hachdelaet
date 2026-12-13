"""MaksFX проба №1: samples/obuch/proba_01/proba.html → episodes/obuch_p01_risk/render/final.mp4 (1920×1080, 30 к/с, уже 1.1×).

    python3 samples/obuch/proba_01/render.py                    # целиком: кадры + звук + сборка
    python3 samples/obuch/proba_01/render.py --stills 8.3 12.6  # стоп-кадры по секундам ГОЛОСА (исходная скорость) → /tmp/proba01_stills/
    python3 samples/obuch/proba_01/render.py --audio-only       # только звук, картинка из готовых кадров
    python3 samples/obuch/proba_01/render.py --jobs 3

Кадр k готового видео = момент голоса k·1.1/30 с: ускорение 1.1× делается сразу при съёмке кадров (движение плавное, без выброса
кадров), звук — atempo 1.1 (высота голоса сохраняется). LUT assets/grade/obrazec_30.cube — только на кусках вида из LUT_KINDS
(полноэкранная графика, TradingView, рисовка-перебивка); ведущий уже в цвете, надписи и карточки поверх него — без LUT.
"""
import json, os, re, shutil, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
EP = os.path.join(ROOT, "episodes", "obuch_p01_risk")
OUT = os.path.join(EP, "render")
SRC = os.path.join(HERE, "proba.html")
FR = "/tmp/proba01_frames"
FPS, SPEED = 30, 1.1
LUT = os.path.join(ROOT, "assets", "grade", "obrazec_30.cube")
LOGO = "glass_chime"
VOICE_LUFS = -13.5
SFX_GAIN = 4.0          # эффекты +6 дБ к первой сборке (было −2)
sys.path.insert(0, os.path.join(ROOT, "pipeline", "mk"))
sys.path.insert(0, os.path.join(ROOT, "samples", "obuch", "style", "src"))
ARGS = ["--disable-gpu", "--font-render-hinting=none", "--no-first-run", "--hide-scrollbars", "--force-color-profile=srgb",
        "--proxy-server=127.0.0.1:9", "--proxy-bypass-list=<-loopback>", "--allow-file-access-from-files"]


def timeline():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS)
        pg = br.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(f"file://{SRC}?s=none&t0=0&f=0")
        pg.wait_for_function("document.body.dataset.ready === '1'", timeout=20000)
        shots, aud, end, lk = pg.evaluate("[window.SHOTS, window.AUD, window.END, window.LUT_KINDS]")
        br.close()
    return shots, aud, end, lk


def shot_at(shots, end, t):
    for i, s in enumerate(shots):
        t1 = shots[i + 1][1] if i + 1 < len(shots) else end
        if s[1] <= t < t1 + 1e-9: return i
    return len(shots) - 1


# ---------------- кадры ----------------
_W = {}


def _init():
    from playwright.sync_api import sync_playwright
    _W["pw"] = sync_playwright().start()
    _W["br"] = _W["pw"].chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS)


def _chunk(task):
    """task = (shot_id, t0, [(имя файла, кадр куска), ...]) — свежая страница куска, дальше G.seek."""
    sid, t0, frames = task
    pg = _W["br"].new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"file://{SRC}?s={sid}&t0={t0}&f=0")
    pg.wait_for_function("document.body.dataset.ready === '1' && !!window.G.seek", timeout=30000)
    pg.evaluate("document.fonts.ready")
    pg.wait_for_function("[...document.images].every(i => i.complete && i.naturalWidth > 0)", timeout=30000)
    pg.evaluate("G.seek(0)")
    for name, f in frames:
        pg.evaluate(f"G.seek({f:.4f})")
        pg.screenshot(path=name, type="jpeg", quality=93)
    pg.close()
    return sid, len(frames), errs


def shoot(tasks, jobs):
    import multiprocessing as mp
    t0, done, tot = time.time(), 0, sum(len(t[2]) for t in tasks)
    with mp.get_context("spawn").Pool(jobs, initializer=_init) as pool:
        for sid, n, errs in pool.imap_unordered(_chunk, tasks):
            done += n
            for e in errs: print(sid, "JS:", e, file=sys.stderr)
            print(f"  кадры {done}/{tot} ({time.time() - t0:.0f} с)", flush=True)


def plan(shots, end, times):
    """times: список (имя файла, момент голоса) → куски по ≤150 кадров одного кадра монтажа."""
    tasks, cur = [], None
    for name, t in times:
        i = shot_at(shots, end, t); sid, st = shots[i][0], shots[i][1]
        if not cur or cur[0] != sid or len(cur[2]) >= 150:
            cur = (sid, st, []); tasks.append(cur)
        cur[2].append((name, (t - st) * FPS))
    return sorted(tasks, key=lambda x: -len(x[2]))


# ---------------- звук ----------------
def lufs(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); p = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", r)
    return float(i[-1]), (float(p[-1]) if p and p[-1] != "-inf" else -99)


def wf32(path, x, sr):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", path],
                   input=np.ascontiguousarray(x, np.float32).tobytes(), check=True)


def build_audio(aud, end, wav):
    """Голос отдельно: 1.1× (atempo) → −13.5 LUFS → alimiter 0.79. Эффекты — после обработки голоса, на t/1.1, без ускорения;
    звуковой логотип — с постоянной громкостью (пик −17 dBFS) и продлённым хвостом. Сумма — только страховочный лимитер −1 dBFS."""
    import sfx as S, render_demo as RD
    sr = S.SR
    v1 = "/tmp/proba01_voice_t.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(EP, "audio", "voice_final.wav"), "-af", f"apad,atrim=0:{end:.3f},atempo={SPEED}",
                    "-ar", str(sr), "-ac", "2", "-c:a", "pcm_f32le", v1], check=True)
    li, _ = lufs(v1)
    v2 = "/tmp/proba01_voice_m.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", v1, "-af", f"volume={VOICE_LUFS - li:.2f}dB,alimiter=limit=0.79:attack=5:release=50:level=false",
                    "-ar", str(sr), "-c:a", "pcm_f32le", v2], check=True)
    lv, pv = lufs(v2)
    v = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", v2, "-f", "f32le", "-ar", str(sr), "-ac", "2", "-"],
                                     capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
    dur = len(v) / sr
    ev = [{"t": e[0] / SPEED, "k": e[1], "db": e[2], "pan": e[3], **({"p": e[4]} if len(e) > 4 else {})} for e in aud if not (e[1] == "logo" or e[1].startswith("file:"))]
    st = S.render(ev, dur, gain_db=SFX_GAIN)
    RD.LOGO_LUFS, RD.LOGO_PEAK = -22.0, -17.0
    for e in aud:
        if not (e[1] == "logo" or e[1].startswith("file:")): continue
        x = RD.extra_sound(e[1], e[2], LOGO)
        if e[1] == "logo":       # хвост: мягкие отражения, чтобы до голоса не было цифровой тишины
            y = np.concatenate([x, np.zeros(int(1.2 * sr), np.float32)])
            for dl, g in ((0.11, .42), (0.23, .30), (0.37, .2), (0.55, .13), (0.78, .08), (1.0, .05)):
                k = int(dl * sr); y[k:k + len(x)] += x * g
            y *= np.linspace(1, 0, len(y)) ** 0.5
            x = (y * 10 ** (-17 / 20) / np.abs(y).max()).astype(np.float32)
            print(f"  логотип: пик −17 dBFS, {RD._lufs(x):.1f} LUFS, {len(x) / sr:.2f} с")
        k0 = int(e[0] / SPEED * sr); x = x[:max(0, len(st) - k0)]; pan = float(e[3])
        st[k0:k0 + len(x), 0] += x * np.sqrt(0.5 * (1 - pan)) * 1.414
        st[k0:k0 + len(x), 1] += x * np.sqrt(0.5 * (1 + pan)) * 1.414
    st = st[:len(v)]
    sp = 20 * np.log10(np.abs(st).max() + 1e-9)
    print(f"  голос {li:.1f} → {lv:.1f} LUFS, true peak {pv:.1f} dBTP; пик эффектов {sp:.1f} dBFS; событий {len(aud)}")
    wf32("/tmp/proba01_sumraw.wav", v + st, sr)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/proba01_sumraw.wav", "-af", "alimiter=limit=0.891:attack=5:release=50:level=false",
                    "-c:a", "pcm_s16le", wav], check=True)
    l2, p2 = lufs(wav)
    print(f"  сумма: {l2:.1f} LUFS, true peak {p2:.1f} dBTP")


def main():
    a = sys.argv[1:]
    jobs = 3
    if "--jobs" in a: i = a.index("--jobs"); jobs = int(a[i + 1]); del a[i:i + 2]
    shots, aud, end, lk = timeline()
    if "--stills" in a:
        ts = [float(x) for x in a[a.index("--stills") + 1:]]
        d = "/tmp/proba01_stills"; os.makedirs(d, exist_ok=True)
        shoot(plan(shots, end, [(os.path.join(d, f"{t:07.2f}.jpg"), t) for t in ts]), min(jobs, len(ts)))
        print(d); return
    os.makedirs(OUT, exist_ok=True)
    n = int(end / SPEED * FPS)
    if "--audio-only" not in a:
        only = a[a.index("--shots") + 1:] if "--shots" in a else None      # перерисовать только эти куски (остальные кадры — прежние)
        if not only: shutil.rmtree(FR, ignore_errors=True); os.makedirs(FR)
        t0 = time.time()
        ts = [(os.path.join(FR, f"{k:05d}.jpg"), k * SPEED / FPS) for k in range(n)]
        if only: ts = [x for x in ts if shots[shot_at(shots, end, x[1])][0] in only]
        shoot(plan(shots, end, ts), jobs)
        print(f"кадры {n} за {time.time() - t0:.0f} с")
    # куски с LUT → диапазоны кадров готового видео
    rng, kinds = [], {s[0]: s[2] for s in shots}
    for i, s in enumerate(shots):
        if s[2] not in lk: continue
        t1 = shots[i + 1][1] if i + 1 < len(shots) else end
        k0 = int(np.ceil(s[1] * FPS / SPEED - 1e-6)); k1 = int(np.ceil(t1 * FPS / SPEED - 1e-6)) - 1
        rng.append((k0, k1))
    en = "+".join(f"between(n,{a0},{a1})" for a0, a1 in rng)
    json.dump({"shots": shots, "end": end, "frames": n, "lut_ranges": rng}, open(os.path.join(OUT, ".timeline.json"), "w"), ensure_ascii=False)
    mst = "/tmp/proba01_master.wav"
    build_audio(aud, end, mst)
    final = os.path.join(OUT, "final.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(FR, "%05d.jpg"), "-i", mst,
                    "-vf", f"lut3d=file={LUT}:interp=tetrahedral:enable='{en}',format=yuv420p",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", final], check=True)
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", final], capture_output=True, text=True).stdout)
    print(final, f"{d:.2f} с")


if __name__ == "__main__":
    main()
