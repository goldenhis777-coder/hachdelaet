"""Стоп-кадры стилевых проб «макс обуч»: src/<V>.html?s=<сцена>&f=<кадр> → <V>/<NN_имя>.png + sheet_<V>.jpg.

    python3 samples/obuch/style/src/render.py            # все варианты
    python3 samples/obuch/style/src/render.py A C        # выборочно
Кадры каждой сцены задаёт сам html: window.SHOTS = [[файл, сцена, кадр], ...] (30 к/с).
"""
import os, sys
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
FONTS = os.path.abspath(os.path.join(HERE, "../../../../assets/fonts"))
ARGS = ["--disable-gpu", "--font-render-hinting=none", "--no-first-run", "--hide-scrollbars", "--force-color-profile=srgb",
        "--proxy-server=127.0.0.1:9", "--proxy-bypass-list=<-loopback>", "--allow-file-access-from-files"]
NAMES = {"A": "A — Чистый светлый", "B": "B — Тёмный терминал", "C": "C — Маркер на бумаге", "D": "D — Тёплый премиум"}


def shoot(page, url, path):
    page.goto(url)
    page.wait_for_function("document.body.dataset.ready === '1'", timeout=15000)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(120)
    page.screenshot(path=path, type="png")


def sheet(v, files):
    tw, th, gap, pad, lab, head = 600, 338, 28, 44, 46, 104
    W = pad * 2 + tw * 3 + gap * 2
    rows = (len(files) + 2) // 3
    H = head + pad + rows * (th + lab + gap) - gap + pad
    im = Image.new("RGB", (W, H), (24, 25, 28))
    d = ImageDraw.Draw(im)
    fb = ImageFont.truetype(os.path.join(FONTS, "Montserrat-Black.ttf"), 44)
    fr = ImageFont.truetype(os.path.join(FONTS, "InterDisplay-Medium.otf"), 24)
    d.text((pad, 34), "«макс обуч» · стиль " + NAMES[v], font=fb, fill=(240, 240, 240))
    for i, (fn, label) in enumerate(files):
        r, c = divmod(i, 3)
        x = pad + c * (tw + gap)
        y = head + pad + r * (th + lab + gap)
        t = Image.open(fn).convert("RGB").resize((tw, th), Image.LANCZOS)
        im.paste(t, (x, y))
        d.text((x, y + th + 10), label, font=fr, fill=(190, 192, 198))
    im.save(os.path.join(OUT, f"sheet_{v}.jpg"), quality=90)


def main():
    vs = sys.argv[1:] or ["A", "B", "C", "D"]
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS)
        page = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: m.type == "error" and errs.append(m.text))
        for v in vs:
            src = os.path.join(HERE, f"{v}.html")
            page.goto("file://" + src + "?s=none&f=0")
            shots = page.evaluate("window.SHOTS")
            os.makedirs(os.path.join(OUT, v), exist_ok=True)
            files = []
            for name, scene, f, label in shots:
                path = os.path.join(OUT, v, name + ".png")
                n0 = len(errs)
                shoot(page, f"file://{src}?s={scene}&f={f}", path)
                if len(errs) > n0:
                    print(v, name, "JS:", errs[n0:], file=sys.stderr)
                files.append((path, label))
                print(path)
            sheet(v, files)
        br.close()


if __name__ == "__main__":
    main()
