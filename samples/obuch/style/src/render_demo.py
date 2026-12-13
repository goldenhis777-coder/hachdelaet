"""Видео-пробы стилей «макс обуч»: src/demo_<V>.html → samples/obuch/style/video/demo_<V>.mp4 (1920×1080, 30 к/с).

    python3 samples/obuch/style/src/render_demo.py B C            # целиком
    python3 samples/obuch/style/src/render_demo.py B --stills 30 400 900   # только кадры (глобальные номера) в video/check_<V>/
    python3 samples/obuch/style/src/render_demo.py B --audio-only        # только звук; если mp4 уже есть — подменить в нём дорожку
    python3 samples/obuch/style/src/render_demo.py A --audio-only --logo felt_piano   # другой звуковой логотип заставки, картинка та же
    python3 samples/obuch/style/src/render_demo.py A --logo-previews     # заставка+надпись (6,4 с) с каждым logo_*.mp3 → video/logo_previews/
    python3 samples/obuch/style/src/render_demo.py A --jobs 1            # кадры одним браузером (по умолчанию — ядра + 1)

Монтаж и звуки задаёт сам html: window.DEMO = [[сцена, кадров], ...] (прямые склейки),
window.SFX = {сцена: [[кадр, вид, дБ, панорама, высота?], ...]} — виды из pipeline/mk/sfx.py (CC0-семплы assets/fx/sfx), плюс
  'logo' — звуковой логотип заставки: samples/music/sfx_obuch/logo_<имя>.mp3, имя — --logo или window.LOGO; громкость
          приводится к LOGO_LUFS (+дБ события), пик не выше LOGO_PEAK; тишина в начале файла срезается;
  'file:<имя>:<от>:<до>' — кусок samples/music/sfx_obuch/<имя>.mp3 (сек) с мягким затуханием, дБ — его пик в dBFS.
window.SFX_GAIN (если есть) — общий уровень семплов sfx.py вместо SFX_GAIN_DB.
Кадр — чистая функция номера: страница сцены грузится один раз, дальше G.seek(f) + скриншот JPEG.
Кадры снимают --jobs браузеров параллельно, каждый — свои сцены целиком (сцена всегда с кадра 0 в свежей странице, как при
одном браузере); кадры те же байт в байт, видео кодируется из них одним ffmpeg, как раньше (проверено 13.12.2026).
"""
import json, os, shutil, subprocess, sys, time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../../.."))
OUT = os.path.join(os.path.dirname(HERE), "video")
sys.path.insert(0, os.path.join(ROOT, "pipeline", "mk"))
FPS = 30
ARGS = ["--disable-gpu", "--font-render-hinting=none", "--no-first-run", "--hide-scrollbars", "--force-color-profile=srgb",
        "--proxy-server=127.0.0.1:9", "--proxy-bypass-list=<-loopback>", "--allow-file-access-from-files"]
SFX_GAIN_DB = -2.0      # общий уровень эффектов (без голоса: умеренно, пики суммы ≤ −12 dBFS)
SFXO = os.path.join(ROOT, "samples", "music", "sfx_obuch")
LOGO_LUFS, LOGO_PEAK = -28.0, -15.0     # звуковой логотип: громкость (LUFS, на коротком файле) и потолок пика (dBFS)
PREVIEW_SCENES = 2                      # --logo-previews: сколько первых сцен (заставка + ведущий с надписью)


def new_page(br):
    return br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)


def shoot(src, tasks, fdir, br=None, log=None):
    """Снять кадры tasks = [(№ куска монтажа, сцена, кадр в сцене, имя файла), ...]. Каждый кусок — со свежей загрузки
    страницы, как раньше (даже если та же сцена стоит в монтаже дважды подряд). Возвращает ошибки JS по сценам."""
    own = br is None
    if own:
        pw = sync_playwright().start(); br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS)
    page = new_page(br); errs, out, cur = [], [], None
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errs.append(m.text))
    for idx, scene, f, name in tasks:
        if idx != cur:
            if errs: out.append((scene, list(errs))); errs.clear()
            load_scene(page, src, scene); cur = idx
        page.evaluate(f"G.seek({f})")
        page.screenshot(path=os.path.join(fdir, name), type="jpeg", quality=92)
        if log: log(scene)
    if errs: out.append((tasks[-1][1], list(errs)))
    page.close()
    if own: br.close(); pw.stop()
    return out


def _shoot_part(args):
    return shoot(*args)


def load_scene(page, src, scene):
    page.goto(f"file://{src}?s={scene}&f=0")
    page.wait_for_function("document.body.dataset.ready === '1' && !!window.G.seek", timeout=20000)
    page.evaluate("document.fonts.ready")


def timeline(page, src):
    page.goto(f"file://{src}?s=none&f=0")
    page.wait_for_function("document.body.dataset.ready === '1'", timeout=20000)
    return page.evaluate("[window.DEMO, window.SFX, window.SFX_GAIN ?? null, window.LOGO ?? null]")


def _lufs(x):
    """Интегральная громкость моно-сигнала (ffmpeg ebur128)."""
    import re, tempfile, numpy as np, sfx as S
    with tempfile.NamedTemporaryFile(suffix=".wav") as tf:
        S.write_wav(tf.name, np.stack([x, x], 1).astype(np.float32))
        r = subprocess.run(["ffmpeg", "-nostats", "-i", tf.name, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) if m else -70.0


LIM_MAX = 9.0


def _limit(x, ceil_db, sr):
    """Пиковый лимитер: усиление ≤ 1 так, чтобы |x| ≤ ceil_db; упреждение 2 мс, отпускание 60 мс."""
    import numpy as np
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    c = 10 ** (ceil_db / 20); a = np.abs(x) + 1e-12
    g = np.clip(c / a, 10 ** (-LIM_MAX / 20), 1.0)
    la = max(1, int(0.002 * sr))
    g = minimum_filter1d(g, 2 * la + 1)
    g = uniform_filter1d(g, la)
    step = (1 - 10 ** (-LIM_MAX / 20)) / (0.06 * sr); out = np.empty_like(g); cur = 1.0
    for i in range(len(g)):
        cur = min(g[i], cur + step); out[i] = cur
    y = x * out
    return np.clip(y, -c, c)


def logo_path(name):
    name = name[:-4] if name.endswith(".mp3") else name
    name = name if name.startswith("logo_") else "logo_" + name
    p = os.path.join(SFXO, name + ".mp3")
    if not os.path.exists(p): raise SystemExit(f"нет звукового логотипа {p}; есть: " + ", ".join(sorted(f[5:-4] for f in os.listdir(SFXO) if f.startswith("logo_"))))
    return p


def extra_sound(k, db, logo):
    """Звуки не из sfx.py: логотип заставки и куски файлов sfx_obuch. Возвращает моно float32 (громкость уже выставлена)."""
    import numpy as np, sfx as S
    if k == "logo":
        x = S._decode(logo_path(logo)); pk = np.abs(x).max()
        x = x[max(0, int(np.argmax(np.abs(x) > pk * 0.02)) - int(0.003 * S.SR)):]
        # громкость к LOGO_LUFS; острые щелчки (split_flap, paper_card) не дают поднять уровень — их срезает мягкий лимитер
        # (упреждение 2 мс, отпускание 60 мс, не больше LIM_MAX дБ), чтобы все логотипы звучали одинаково громко
        y = x
        for _ in range(3):
            y = _limit(y * 10 ** ((LOGO_LUFS + db - _lufs(y)) / 20), LOGO_PEAK, S.SR)
        print(f"  логотип {os.path.basename(logo_path(logo))}: {_lufs(y):.1f} LUFS, пик {20 * np.log10(np.abs(y).max()):.1f} dBFS, {len(y) / S.SR:.2f} с")
        return y.astype(np.float32)
    _, name, a, b = k.split(":")
    x = S._decode(os.path.join(SFXO, name + ".mp3"))[int(float(a) * S.SR):int(float(b) * S.SR)].copy()
    nf = min(len(x) // 4, int(0.12 * S.SR)); ni = int(0.005 * S.SR)
    x[-nf:] *= np.cos(np.linspace(0, np.pi / 2, nf)) ** 2; x[:ni] *= np.linspace(0, 1, ni)
    return (x * 10 ** ((db - 20 * np.log10(np.abs(x).max() + 1e-9)) / 20)).astype(np.float32)


def audio(v, demo, sfx, wav, gain=None, logo=None):
    import numpy as np, sfx as S
    ev, ex, off = [], [], 0
    for scene, n in demo:
        for e in sfx.get(scene, []):
            f, k, db, pan = e[:4]
            if f >= n: continue
            d = {"t": (off + f) / FPS, "k": k, "db": db, "pan": pan}
            if len(e) > 4: d["p"] = e[4]
            (ex if k == "logo" or k.startswith("file:") else ev).append(d)
        off += n
    st = S.render(ev, off / FPS, gain_db=SFX_GAIN_DB if gain is None else gain)
    for e in ex:
        x = extra_sound(e["k"], e["db"], logo); k0 = int(e["t"] * S.SR); x = x[:max(0, len(st) - k0)]; pan = float(e["pan"])
        st[k0:k0 + len(x), 0] += x * np.sqrt(0.5 * (1 - pan)) * 1.414
        st[k0:k0 + len(x), 1] += x * np.sqrt(0.5 * (1 + pan)) * 1.414
    S.write_wav(wav, st)
    pk = 20 * np.log10(np.abs(st).max() + 1e-9)
    print(f"{v}: {len(ev) + len(ex)} звуков, пик суммы {pk:.1f} dBFS" + (f", логотип {logo}" if any(e["k"] == "logo" for e in ex) else ""))
    return ev


def mux(video_src, wav, mp4, dur=None):
    """Картинку не трогаем (copy), меняем только звук; с dur — короткий кусок с перекодированием (точный обрез)."""
    tmp = mp4 + ".tmp.mp4"
    vc = ["-c:v", "copy"] if dur is None else ["-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video_src, "-i", wav, "-map", "0:v:0", "-map", "1:a:0", *vc,
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, mp4)


def main():
    a = sys.argv[1:]
    stills = None
    if "--stills" in a:
        i = a.index("--stills"); stills = [int(x) for x in a[i + 1:]]; a = a[:i]
    audio_only = "--audio-only" in a
    previews = "--logo-previews" in a
    logo_cli = None
    if "--logo" in a:
        i = a.index("--logo"); logo_cli = a[i + 1]; del a[i:i + 2]
    jobs = max(1, min(8, (os.cpu_count() or 1) + 1))   # на 2 ядрах 3 браузера быстрее 2 (замер 13.12.2026)
    if "--jobs" in a:
        i = a.index("--jobs"); jobs = max(1, int(a[i + 1])); del a[i:i + 2]
    vs = [x for x in a if not x.startswith("--")] or ["B", "C"]
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS)
        page = new_page(br)
        for v in vs:
            src = os.path.join(HERE, f"demo_{v}.html")
            demo, sfx, gain, logo = timeline(page, src)
            logo = logo_cli or logo
            total = sum(n for _, n in demo)
            wav = os.path.join(OUT, f".demo_{v}.wav")
            mp4 = os.path.join(OUT, f"demo_{v}.mp4")
            if previews:
                if not os.path.exists(mp4): raise SystemExit(f"сначала соберите {mp4}")
                pdir = os.path.join(OUT, "logo_previews"); os.makedirs(pdir, exist_ok=True)
                pdur = sum(n for _, n in demo[:PREVIEW_SCENES]) / FPS
                for f in sorted(os.listdir(SFXO)):
                    if not f.startswith("logo_"): continue
                    nm = f[5:-4]; w = os.path.join(pdir, f".{v}_{nm}.wav")
                    audio(v, demo, sfx, w, gain, nm)
                    mux(mp4, w, os.path.join(pdir, f"{v}_{nm}.mp4"), pdur); os.remove(w)
                    print(os.path.join(pdir, f"{v}_{nm}.mp4"))
                continue
            audio(v, demo, sfx, wav, gain, logo)
            if audio_only:
                if os.path.exists(mp4): mux(mp4, wav, mp4); print(mp4, "— звук заменён, картинка прежняя")
                continue
            if stills is not None:
                fdir = os.path.join(OUT, f"check_{v}"); os.makedirs(fdir, exist_ok=True)
            else:
                fdir = f"/tmp/obuch_demo_{v}"; shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
            t0, off, plan = time.time(), 0, []
            for idx, (scene, n) in enumerate(demo):
                want = range(n) if stills is None else [g - off for g in stills if off <= g < off + n]
                plan.append([(idx, scene, f, f"{off + f:05d}.jpg" if stills is None else f"{off + f:05d}_{scene}_{f}.jpg") for f in want])
                off += n
            plan = [p for p in plan if p]
            nfr = sum(len(p) for p in plan)
            # сцены целиком: каждая сцена — со своего кадра 0 в свежей странице, как при одном браузере, иначе Chrome
            # растеризует текст под зумом камеры чуть иначе (проверено: деление сцены на куски даёт отличия в 1–2 уровня);
            # на пару кадров лишние браузеры не запускаем
            w = min(jobs, len(plan), max(1, nfr // 20))
            if w == 1:
                cnt = [0]
                def log(scene):
                    cnt[0] += 1
                    if cnt[0] % 150 == 0: print(f"{v}: {cnt[0]}/{nfr} к ({time.time() - t0:.0f} с)", flush=True)
                errors = shoot(src, [t for p in plan for t in p], fdir, br, log)
            else:
                import multiprocessing as mp
                # сцены раскладываются по браузерам «самая длинная — в наименее загруженный» (порядок кадров внутри сцены прежний)
                load, parts = [0] * w, [[] for _ in range(w)]
                for p in sorted(plan, key=len, reverse=True):
                    k = load.index(min(load)); parts[k] += p; load[k] += len(p)
                print(f"{v}: {nfr} кадров, {w} браузера параллельно", flush=True)
                with mp.get_context("spawn").Pool(w) as pool:
                    errors = [e for r in pool.map(_shoot_part, [(src, part, fdir) for part in parts]) for e in r]
            for scene, e in errors: print(v, scene, "JS:", e, file=sys.stderr)
            print(f"{v}: кадры {nfr}/{total} за {time.time() - t0:.0f} с", flush=True)
            if stills is not None: continue
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(fdir, "%05d.jpg"), "-i", wav,
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", mp4], check=True)
            print(mp4, f"{total / FPS:.2f} с")
        br.close()


if __name__ == "__main__":
    main()
