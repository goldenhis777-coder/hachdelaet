"""Видео-пробы стилей «макс обуч»: src/demo_<V>.html → samples/obuch/style/video/demo_<V>.mp4 (1920×1080, 30 к/с).

    python3 samples/obuch/style/src/render_demo.py B C            # целиком
    python3 samples/obuch/style/src/render_demo.py B --stills 30 400 900   # только кадры (глобальные номера) в video/check_<V>/
    python3 samples/obuch/style/src/render_demo.py B --audio-only

Монтаж и звуки задаёт сам html: window.DEMO = [[сцена, кадров], ...] (прямые склейки),
window.SFX = {сцена: [[кадр, вид, дБ, панорама], ...]} — виды из pipeline/mk/sfx.py (CC0-семплы assets/fx/sfx).
Кадр — чистая функция номера: страница сцены грузится один раз, дальше G.seek(f) + скриншот JPEG.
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


def load_scene(page, src, scene):
    page.goto(f"file://{src}?s={scene}&f=0")
    page.wait_for_function("document.body.dataset.ready === '1' && !!window.G.seek", timeout=20000)
    page.evaluate("document.fonts.ready")


def timeline(page, src):
    page.goto(f"file://{src}?s=none&f=0")
    page.wait_for_function("document.body.dataset.ready === '1'", timeout=20000)
    return page.evaluate("[window.DEMO, window.SFX]")


def audio(v, demo, sfx, wav):
    import sfx as S
    ev, off = [], 0
    for scene, n in demo:
        for f, k, db, pan in sfx.get(scene, []):
            if f < n: ev.append({"t": (off + f) / FPS, "k": k, "db": db, "pan": pan})
        off += n
    st = S.render(ev, off / FPS, gain_db=SFX_GAIN_DB)
    S.write_wav(wav, st)
    import numpy as np
    pk = 20 * np.log10(np.abs(st).max() + 1e-9)
    print(f"{v}: {len(ev)} звуков, пик суммы {pk:.1f} dBFS")
    return ev


def main():
    a = sys.argv[1:]
    stills = None
    if "--stills" in a:
        i = a.index("--stills"); stills = [int(x) for x in a[i + 1:]]; a = a[:i]
    audio_only = "--audio-only" in a
    vs = [x for x in a if not x.startswith("--")] or ["B", "C"]
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS)
        page = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: m.type == "error" and errs.append(m.text))
        for v in vs:
            src = os.path.join(HERE, f"demo_{v}.html")
            demo, sfx = timeline(page, src)
            total = sum(n for _, n in demo)
            wav = os.path.join(OUT, f".demo_{v}.wav")
            audio(v, demo, sfx, wav)
            if audio_only: continue
            if stills is not None:
                fdir = os.path.join(OUT, f"check_{v}"); os.makedirs(fdir, exist_ok=True)
            else:
                fdir = f"/tmp/obuch_demo_{v}"; shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
            t0, off, done = time.time(), 0, 0
            for scene, n in demo:
                want = range(n) if stills is None else [g - off for g in stills if off <= g < off + n]
                if want:
                    load_scene(page, src, scene)
                    for f in want:
                        page.evaluate(f"G.seek({f})")
                        name = f"{off + f:05d}.jpg" if stills is None else f"{off + f:05d}_{scene}_{f}.jpg"
                        page.screenshot(path=os.path.join(fdir, name), type="jpeg", quality=92)
                        done += 1
                    if errs: print(v, scene, "JS:", errs, file=sys.stderr); errs.clear()
                print(f"{v} {scene}: {n} к, начало {off / FPS:.2f} с, готово {done}/{total} ({time.time() - t0:.0f} с)", flush=True)
                off += n
            if stills is not None: continue
            mp4 = os.path.join(OUT, f"demo_{v}.mp4")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(fdir, "%05d.jpg"), "-i", wav,
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", mp4], check=True)
            print(mp4, f"{total / FPS:.2f} с")
        br.close()


if __name__ == "__main__":
    main()
