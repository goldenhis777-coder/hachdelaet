"""MaksFX премиум-проба: 4 варианта подачи × 6 типовых блоков → листы и видео в samples/obuch/premium/.

    python3 samples/obuch/premium/src/render.py stills [v ...]     # сильный кадр каждого блока → /tmp/prem/s_<v>_<блок>.jpg
    python3 samples/obuch/premium/src/render.py current            # текущая версия (e02.html) — кадры тех же 6 блоков
    python3 samples/obuch/premium/src/render.py sheets             # premium_<N>.jpg и premium_all.jpg
    python3 samples/obuch/premium/src/render.py video [v ...]      # кадры + звук → premium_variants.mp4 (1080p, crf 16)
    python3 samples/obuch/premium/src/render.py bench              # мс на кадр: текущая сцена vs каждый вариант
"""
import json, os, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../../.."))
OUT = os.path.abspath(os.path.join(HERE, ".."))
SRC = os.path.join(HERE, "premium.html")
TMP = "/tmp/prem"
FPS = 30
BLOCKS = ["compare", "bignum", "formula", "chart", "list", "growth"]
BNAME = {"compare": "А против Б", "bignum": "большая цифра", "formula": "формула по частям", "chart": "график: вход/стоп/цель", "list": "шпаргалка", "growth": "рост (сложный %)"}
VNAME = {0: "СЕЙЧАС (стиль A)", 1: "1 · ГЛУБИНА 2.5D", 2: "2 · СТЕКЛО ПОВЕРХ КОМНАТЫ", 3: "3 · КИНЕТИКА", 4: "4 · 3D-ОБЪЕКТЫ",
         5: "5 · ТЁМНЫЙ ФИНТЕХ", 6: "6 · МАРКЕР ОТ РУКИ", 7: "7 · ИЗОМЕТРИЯ", 8: "8 · БУМАЖНЫЙ КОЛЛАЖ", 9: "9 · ПОЛНЫЙ 3D-МИР"}
ARGS = ["--disable-gpu", "--font-render-hinting=none", "--no-first-run", "--hide-scrollbars", "--force-color-profile=srgb",
        "--proxy-server=127.0.0.1:9", "--proxy-bypass-list=<-loopback>", "--allow-file-access-from-files"]
X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", "60", "-profile:v", "high", "-level", "4.2"]
# текущая версия: (id куска, старт куска в сек голоса, секунда голоса для кадра)
CUR = {"compare": ("g_m1cards", 120.62, 141.5), "bignum": ("g_m1grid", 170.54, 184.0), "formula": ("g_f1b", None, None), "chart": ("tv1h", None, None),
       "list": ("g_cheat", 978.68, 982.6), "growth": ("g_ch4", None, None)}


def browser():
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    return pw, pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS)


def open_block(br, v, b, label=False):
    pg = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.goto(f"file://{SRC}?v={v}&b={b}&t=0" + ("&label=1" if label else ""))
    pg.wait_for_function("document.body.dataset.ready === '1'", timeout=60000)
    pg.wait_for_timeout(150)
    info = pg.evaluate("window.INFO")
    return pg, info, errs


def stills(vs):
    os.makedirs(TMP, exist_ok=True)
    pw, br = browser()
    meta = {}
    for v in vs:
        for b in BLOCKS:
            pg, info, errs = open_block(br, v, b)
            pg.evaluate(f"SEEK({info['strong']})"); pg.wait_for_timeout(60)
            p = os.path.join(TMP, f"s_{v}_{b}.jpg"); pg.screenshot(path=p, type="jpeg", quality=93)
            meta[f"{v}_{b}"] = info["strong"]
            for e in errs: print(v, b, "JS:", e)
            pg.close()
            print(p, flush=True)
    br.close(); pw.stop()


def current():
    """кадры текущей версии e02.html с тем же смыслом блока (сильный момент ближе к концу куска)"""
    os.makedirs(TMP, exist_ok=True)
    e02 = os.path.join(ROOT, "samples/obuch/e02/e02.html")
    pw, br = browser()
    pg = br.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto(f"file://{e02}?s=none&t0=0&f=0"); pg.wait_for_function("document.body.dataset.ready === '1'", timeout=60000)
    shots = pg.evaluate("window.SHOTS.map(s => [s[0], s[1]])"); pg.close()
    st = {sid: (t, shots[i + 1][1] if i + 1 < len(shots) else t + 8) for i, (sid, t) in enumerate(shots)}
    for b, (sid, _, t) in CUR.items():
        T0, T1 = st[sid]
        tt = t if t is not None else T0 + (T1 - T0) * .85
        pg = br.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(f"file://{e02}?s={sid}&t0={T0}&f=0")
        pg.wait_for_function("document.body.dataset.ready === '1' && !!window.G.seek", timeout=60000)
        pg.wait_for_function("[...document.images].every(i => i.complete && i.naturalWidth > 0)", timeout=60000)
        pg.evaluate(f"G.seek({(tt - T0) * FPS:.3f})"); pg.wait_for_timeout(80)
        pg.screenshot(path=os.path.join(TMP, f"s_0_{b}.jpg"), type="jpeg", quality=93); pg.close()
        print("текущая:", b, sid, round(tt, 2))
    br.close(); pw.stop()


def label(im, txt, sub=None, size=34):
    from PIL import ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(ROOT, "assets/fonts/Montserrat-VF.ttf"), size); f.set_variation_by_axes([800])
    dr = ImageDraw.Draw(im); dr.text((0, 0), "", font=f)
    return f


def sheets(vs=(1, 2, 3, 4), rows=(0, 1, 2, 3, 4), allname="premium_all.jpg"):
    from PIL import Image, ImageDraw, ImageFont
    fnt = lambda s, w=800: (lambda f: (f.set_variation_by_axes([w]), f)[1])(ImageFont.truetype(os.path.join(ROOT, "assets/fonts/Montserrat-VF.ttf"), s))
    # лист варианта: 3 × 2 кадра по 960×540 + подписи
    for v in vs:
        W, H, pad, top = 960, 540, 24, 110
        sh = Image.new("RGB", (3 * W + 4 * pad, top + 2 * (H + 60) + pad), (16, 18, 22))
        d = ImageDraw.Draw(sh); d.text((pad, 30), f"ВАРИАНТ {VNAME[v]}", font=fnt(52, 900), fill=(255, 255, 255))
        for i, b in enumerate(BLOCKS):
            x, y = pad + (i % 3) * (W + pad), top + (i // 3) * (H + 60)
            im = Image.open(os.path.join(TMP, f"s_{v}_{b}.jpg")).convert("RGB").resize((W, H), Image.LANCZOS)
            sh.paste(im, (x, y)); d.text((x, y + H + 12), f"{i + 1}. {BNAME[b]}", font=fnt(30, 700), fill=(200, 206, 214))
        p = os.path.join(OUT, f"premium_{v}.jpg"); sh.save(p, quality=90); print(p)
    # общий лист: строки — текущая + 4 варианта, столбцы — 6 блоков
    W, H, pad, lw, top = 560, 315, 14, 300, 80
    rows = list(rows)
    sh = Image.new("RGB", (lw + 6 * (W + pad) + pad, top + len(rows) * (H + pad) + pad), (16, 18, 22))
    d = ImageDraw.Draw(sh)
    for i, b in enumerate(BLOCKS): d.text((lw + i * (W + pad) + 6, 26), f"{i + 1}. {BNAME[b]}", font=fnt(28, 700), fill=(200, 206, 214))
    for r, v in enumerate(rows):
        y = top + r * (H + pad)
        nm = VNAME[v].split(" · ")
        if v == 0: d.text((pad + 6, y + H / 2 - 40), "СЕЙЧАС", font=fnt(40, 900), fill=(255, 214, 10)); d.text((pad + 6, y + H / 2 + 10), "стиль A, e02", font=fnt(26, 600), fill=(200, 206, 214))
        else:
            d.text((pad + 6, y + H / 2 - 70), nm[0], font=fnt(80, 900), fill=(255, 214, 10))
            words = nm[1].split(" "); line, yy = "", y + H / 2 + 20
            for w in words:
                if len(line + " " + w) > 12 and line: d.text((pad + 6, yy), line, font=fnt(30, 800), fill=(255, 255, 255)); yy += 38; line = w
                else: line = (line + " " + w).strip()
            d.text((pad + 6, yy), line, font=fnt(30, 800), fill=(255, 255, 255))
        for i, b in enumerate(BLOCKS):
            p = os.path.join(TMP, f"s_{v}_{b}.jpg")
            if os.path.exists(p): sh.paste(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), (lw + i * (W + pad), y))
    p = os.path.join(OUT, allname); sh.save(p, quality=90); print(p)


def frames_variant(br, v, fdir, k0):
    """кадры одного варианта: блоки подряд; возвращает (число кадров, события звука, мс на кадр)"""
    k, ev, tt, nn = k0, [], 0.0, 0
    for b in BLOCKS:
        pg, info, errs = open_block(br, v, b, label=True)
        n = int(round(info["dur"] * FPS)); t0 = (k - k0) / FPS
        for e in info["sfx"]: ev.append({"t": ((k - k0) / FPS) + e[0], "k": e[1], "db": e[2], "pan": e[3] if len(e) > 3 else 0, "p": e[4] if len(e) > 4 else 1})
        ts = time.time()
        for j in range(n):
            pg.evaluate(f"SEEK({j / FPS:.5f})")
            pg.screenshot(path=os.path.join(fdir, f"{k:06d}.jpg"), type="jpeg", quality=94); k += 1
        tt += time.time() - ts; nn += n
        for e in set(errs): print(v, b, "JS:", e)
        pg.close()
        print(f"  вариант {v} · {b}: {n} кадров", flush=True)
    return k - k0, ev, 1000 * tt / max(1, nn)


def video(vs, build=True, order=(1, 2, 3, 4), outname="premium_variants.mp4"):
    """кадры вариантов vs → /tmp/prem/frames/v<N>/ (+ звук и мс/кадр в json); затем сборка всех готовых вариантов подряд"""
    if build:
        pw, br = browser()
        for v in vs:
            fdir = os.path.join(TMP, "frames", f"v{v}"); os.makedirs(fdir, exist_ok=True)
            for f in os.listdir(fdir): os.remove(os.path.join(fdir, f))
            n, ev, ms = frames_variant(br, v, fdir, 0)
            json.dump({"n": n, "ev": ev, "ms": ms}, open(os.path.join(fdir, "meta.json"), "w"))
            print(f"вариант {v}: {n} кадров, {ms:.0f} мс/кадр", flush=True)
        br.close(); pw.stop()
    # сборка
    sys.path.insert(0, os.path.join(ROOT, "pipeline", "mk"))
    import sfx as S
    lst, ev, k = os.path.join(TMP, "frames", f"list_{outname}.txt"), [], 0
    with open(lst, "w") as f:
        for v in order:
            fdir = os.path.join(TMP, "frames", f"v{v}"); mp = os.path.join(fdir, "meta.json")
            if not os.path.exists(mp): continue
            m = json.load(open(mp))
            for j in range(m["n"]): f.write(f"file '{os.path.join(fdir, f'{j:06d}.jpg')}'\nduration {1 / FPS:.6f}\n")
            ev += [dict(e, t=e["t"] + k / FPS) for e in m["ev"]]; k += m["n"]
    dur = k / FPS
    st = S.render(ev, dur, gain_db=4.0)
    wav = os.path.join(TMP, f"sfx_{outname}.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(S.SR), "-ac", "2", "-i", "-", "-af", "volume=6dB,alimiter=limit=0.89:level=false", "-c:a", "pcm_s16le", wav],
                   input=np.ascontiguousarray(st, np.float32).tobytes(), check=True)
    out = os.path.join(OUT, outname)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a", "-vf", f"fps={FPS}",
                    *X264, "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, f"{dur:.1f} с")


def bench(vs=(1, 2, 3, 4)):
    """мс на кадр (скриншот после SEEK) — текущая сцена e02 vs варианты; по 30 кадров середины блока «А против Б»"""
    res = {}
    pw, br = browser()
    e02 = os.path.join(ROOT, "samples/obuch/e02/e02.html")
    pg = br.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto(f"file://{e02}?s=g_m1cards&t0=120.62&f=0"); pg.wait_for_function("document.body.dataset.ready === '1' && !!window.G.seek", timeout=60000)
    ts = time.time()
    for j in range(30): pg.evaluate(f"G.seek({240 + j})"); pg.screenshot(path="/tmp/prem_b.jpg", type="jpeg", quality=94)
    res[0] = 1000 * (time.time() - ts) / 30; pg.close()
    for v in vs:
        tot, nn = 0.0, 0
        for b in BLOCKS:
            pg, info, _ = open_block(br, v, b)
            ts = time.time()
            for j in range(15): pg.evaluate(f"SEEK({info['dur'] * .3 + j / FPS})"); pg.screenshot(path="/tmp/prem_b.jpg", type="jpeg", quality=94)
            tot += time.time() - ts; nn += 15; pg.close()
        res[v] = 1000 * tot / nn
    br.close(); pw.stop()
    for v, ms in res.items(): print(f"{VNAME[v]}: {ms:.0f} мс/кадр ({ms / res[0]:.1f}×)")
    json.dump(res, open(os.path.join(TMP, "bench_%s.json" % "".join(map(str, vs))), "w"))


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "stills"
    vs = [int(x) for x in a[1:]] or [1, 2, 3, 4]
    {"stills": lambda: stills(vs), "current": current, "sheets": sheets, "video": lambda: video(vs), "assemble": lambda: video([], False), "bench": lambda: bench(vs),
     "video2": lambda: video(vs, True, (5, 6, 7, 8, 9), "premium_variants_2.mp4"), "assemble2": lambda: video([], False, (5, 6, 7, 8, 9), "premium_variants_2.mp4"),
     "sheets2": lambda: sheets((5, 6, 7, 8, 9), (0, 2, 5, 6, 7, 8, 9), "premium_all_2.jpg")}[cmd]()
