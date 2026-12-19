"""Рендер моушн-сцен (HTML+SVG, время управляется извне) через headless Chrome → mp4 / png.

Сцена — styles/<стиль>.html, внутри window.SCENE = {init(B), render(t,B), keys(B)}; общий движок — lib/motion.js.
Тайминг — список стартов битов в секундах от начала места (6 битов) + конец места:

    # полное видео места 1920×1080 30 к/с
    python3 pipeline/mk/motion/render.py a_risovka --beats 0,6,7.8,14,15.6,19 --end 22 --out /tmp/a.mp4
    # кусок (t0..t1) — например превью
    python3 pipeline/mk/motion/render.py a_risovka --t0 0 --t1 6 --out /tmp/prev.mp4
    # стоп-кадры: ключевые (k1..k6 — середины битов, задаются сценой) или произвольные секунды
    python3 pipeline/mk/motion/render.py a_risovka --stills k1,k3,k5 --outdir /tmp/out --prefix A
    python3 pipeline/mk/motion/render.py a_risovka --stills 4.5,12.2 --outdir /tmp/out
    # места ролика в стиле A (длительность и тайминг слов зашиты в сцену: SCENE.dur, WORDS)
    python3 pipeline/mk/motion/render.py a_btc12m --crf 16 --out /tmp/btc12m.mp4

Биты этого места («постквантовая защита», 22 с исходного голоса): 1 новые шифры · 2 стандарты уже есть ·
3 весь интернет = все квартиры · 4 долго, дорого · 5 дверь в подвал · 6 АНБ торопит.
Тайминги брать из разметки слов TTS (начало первого слова бита), в исходной скорости голоса;
ускорение 1.2× делается потом на всём ролике.
"""
import argparse, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
DEF_BEATS = [0.0, 6.0, 7.8, 14.0, 15.6, 19.0]
DEF_END = 22.0
CHROME_ARGS = ["--disable-gpu", "--font-render-hinting=none", "--no-first-run", "--disable-sync",
               "--disable-background-networking", "--disable-component-update", "--disable-default-apps",
               "--hide-scrollbars", "--force-color-profile=srgb", "--no-pings",
               "--proxy-server=127.0.0.1:9", "--proxy-bypass-list=<-loopback>"]


def style_path(name):
    if os.path.isfile(name):
        return os.path.abspath(name)
    p = os.path.join(HERE, "styles", name if name.endswith(".html") else name + ".html")
    if not os.path.isfile(p):
        sys.exit(f"нет стиля: {p}")
    return p


class Scene:
    def __init__(self, style, beats, end):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=CHROME_ARGS)
        self.page = self.browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        errs = []
        self.page.on("pageerror", lambda e: errs.append(str(e)))
        self.page.on("console", lambda m: m.type == "error" and errs.append(m.text))
        self.page.goto("file://" + style_path(style))
        self.page.wait_for_function("window.M && typeof SCENE !== 'undefined'", timeout=10000)
        if end is None:   # место со своей длительностью (SCENE.dur) — берём её
            end = self.page.evaluate("typeof SCENE.dur === 'number' ? SCENE.dur : null") or DEF_END
        self.end = end
        self.keys = self.page.evaluate("cfg => M.boot(cfg)", {"beats": beats, "end": end})
        if errs:
            print("JS:", *errs, sep="\n  ", file=sys.stderr)
        self.errs = errs

    def shot(self, t, path=None, fmt="png", alpha=False):
        n0 = len(self.errs)
        self.page.evaluate("t => M.frame(t)", t)
        if len(self.errs) > n0:
            print(f"JS t={t:.2f}:", *self.errs[n0:], sep="\n  ", file=sys.stderr)
        kw = {"type": fmt}
        if alpha: kw["omit_background"] = True
        if fmt == "jpeg":
            kw["quality"] = 95
        return self.page.screenshot(path=path, **kw)

    def close(self):
        self.browser.close()
        self._pw.stop()


def render_video(sc, t0, t1, fps, out, crf=18, alpha=False):
    """alpha=True — прозрачный фон: out .mov (кодек png, RGBA) для наложения поверх ведущего/видео (lazy_ep "over": anim)."""
    n = int((t1 - t0) * fps + .5)
    enc = (["-c:v", "png", "-pix_fmt", "rgba"] if alpha else
           ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart"])
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "png", "-i", "-"]
                          + enc + ["-r", str(fps), out], stdin=subprocess.PIPE)
    st = time.time()
    for i in range(n):
        ff.stdin.write(sc.shot(t0 + i / fps, alpha=alpha))
        if i % 30 == 0:
            print(f"  кадр {i}/{n}  {time.time() - st:.0f} с", flush=True)
    ff.stdin.close()
    ff.wait()
    print(f"готово: {out}  ({n} кадров, {time.time() - st:.0f} с)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("style")
    ap.add_argument("--beats", default=",".join(map(str, DEF_BEATS)), help="старты 6 битов, с")
    ap.add_argument("--end", type=float, default=None, help="конец места, с (по умолчанию SCENE.dur или 22)")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, default=None)
    ap.add_argument("--out", help="mp4")
    ap.add_argument("--stills", help="k1,k3,k5 или секунды через запятую")
    ap.add_argument("--outdir", default=".")
    ap.add_argument("--prefix", default=None)
    ap.add_argument("--alpha", action="store_true", help="прозрачный фон → .mov (png, RGBA)")
    a = ap.parse_args()
    beats = [float(x) for x in a.beats.split(",")]
    sc = Scene(a.style, beats, a.end)
    try:
        if a.stills:
            os.makedirs(a.outdir, exist_ok=True)
            pre = a.prefix or os.path.splitext(os.path.basename(a.style))[0]
            for s in a.stills.split(","):
                t = sc.keys[s] if s in sc.keys else float(s)
                p = os.path.join(a.outdir, f"{pre}_{s}.png")
                sc.shot(t, p)
                print(f"{p}  t={t:.2f}")
        if a.out:
            render_video(sc, a.t0, a.t1 if a.t1 is not None else sc.end, a.fps, a.out, a.crf, alpha=a.alpha)
    finally:
        sc.close()


if __name__ == "__main__":
    main()
