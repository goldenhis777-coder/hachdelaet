"""MaksFX выпуск 3: samples/obuch/e03/e03.html → episodes/obuch_e03_s_nulya/render/final.mp4 (1920×1080, 30 к/с, уже 1.1×).

    python3 samples/obuch/e03/render.py                      # всё: кадры графики и слоёв поверх, куски, звук, сборка (параллельно по кускам)
    python3 samples/obuch/e03/render.py --heygen <mp4>       # живой ведущий HeyGen: пересобираются ТОЛЬКО куски с ведущим; сдвиг HeyGen
                                                             #   относительно heygen_audio меряется по звуку сам (или --hg-offset 0.8)
    python3 samples/obuch/e03/render.py --demo <mp4> --demo-at d1=12.0 d_order=40.5 d_final=95.0
                                                             # запись экрана демо-счёта владельца: d1 — баланс 1 000 USDT (≈4 с),
                                                             #   d_order — окно ордера: лимит, количество, TP/SL (≈22 с), d_final — цена
                                                             #   ликвидации, нажатие, ордер в списке (≈7 с); число — секунда записи, где кусок начинается
    python3 samples/obuch/e03/render.py --screens            # скрины Bybit из samples/news/obuch_e03/ (bybit_liq_before_stop.png, bybit_demo.png):
                                                             #   маркер ищется по фразе сам (tesseract), заглушки заменяются, звук и сборка заново
    python3 samples/obuch/e03/render.py --stills 120.5 333   # стоп-кадры по секундам голоса → /tmp/e03_stills/
    python3 samples/obuch/e03/render.py --audio-only         # только звук + сборка
    python3 samples/obuch/e03/render.py --redo tv_rr g_ten   # перерисовать отдельные куски (по id) и пересобрать
    Ключи --heygen и --demo можно давать вместе и с --redo; без них куски с ведущим — host_v1.jpg с лёгким наездом, демо — заглушка.

Как устроено:
- Монтаж в e03.html: SHOTS (секунды голоса voice_final) и GAPS (вставки без голоса: заставки уроков, паузы под чек-лист и итог).
  Программное время = голос + вставки; кадр k готового видео = момент программы k·1,1/30 (ускорение 1.1× сразу в кадрах).
- Куски без ведущего (графика, TradingView, скрины, рисовки) — PNG-кадры из браузера (без потерь) → LUT obrazec_30 → кусок mp4.
- Куски записи экрана (demo) — так же два слоя: окно с прозрачным «экраном» (PNG) поверх записи владельца или заглушки; цвет — на всём.
- Куски с ведущим — ДВА слоя: (1) ведущий: сейчас host_v1.jpg с лёгким наездом (кроп общий/крупный/сдвиг), с --heygen — кадры
  HeyGen по карте heygen/heygen_map.json (время HeyGen = h0 + (голос − a)/1.1, без ускорения); на ведущего — LUT;
  (2) слой поверх (плашка Telegram, надписи, карточки) — PNG с прозрачностью, хранится в render/overlays/<кусок>.mov
  (поэтому --heygen не перерисовывает графику). Слой поверх — после цвета.
- Все куски кодируются одинаково (x264 crf 16 preset slow) и склеиваются без перекодирования; звук — отдельно:
  голос 1.1× → −13,5 LUFS → alimiter 0.79; эффекты на t/1.1 после обработки голоса; логотип — пик −17 dBFS с хвостом.
"""
import json, os, re, shutil, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
EP = os.path.join(ROOT, "episodes", "obuch_e03_s_nulya")
OUT = os.path.join(EP, "render")
SEG = os.path.join(OUT, "segments")
OVL = os.path.join(OUT, "overlays")
SRC = os.path.join(HERE, "e03.html")
FR = "/tmp/e03_frames"
NEWS = os.path.join(ROOT, "samples", "news", "obuch_e03")
DEMO_FILE, DEMO_AT = None, {}
HOLE = (160, 139, 1600, 858)            # «экран» окна записи в кадре: x, y, ширина, высота
FPS, SPEED = 30, 1.1
LUT = os.path.join(ROOT, "assets", "grade", "obrazec_30.cube")
HOSTIMG = os.path.join(ROOT, "samples", "obuch", "host", "host_v1.jpg")
FACE = (969 / 1920, 298 / 1080)                     # лицо в кадре (доли)
CROPS = {"wide": (0, 0, 1), "close": (0.1202, 0, 1 / 1.3), "sh1": (0.00694, 0, 1 / 1.35), "sh2": (0.0341, 0.0064, 1 / 1.45)}   # x0, y0, ширина (доля)
VOICE_LUFS, SFX_GAIN, LOGO = -13.5, 4.0, "glass_chime"
HG_OFFSET = None        # HeyGen = время heygen_audio + сдвиг; меряется по звуку при --heygen (в выпуске 2 было +0,80 с), или --hg-offset
X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", "60", "-profile:v", "high", "-level", "4.2"]
sys.path.insert(0, os.path.join(ROOT, "pipeline", "mk"))
sys.path.insert(0, os.path.join(ROOT, "samples", "obuch", "style", "src"))
ARGS = ["--disable-gpu", "--font-render-hinting=none", "--no-first-run", "--hide-scrollbars", "--force-color-profile=srgb",
        "--proxy-server=127.0.0.1:9", "--proxy-bypass-list=<-loopback>", "--allow-file-access-from-files"]


# ---------------- монтаж ----------------
def load():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS)
        pg = br.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(f"file://{SRC}?s=none&t0=0&f=0")
        pg.wait_for_function("document.body.dataset.ready === '1'", timeout=60000)
        d = pg.evaluate("({shots: window.SHOTS, gaps: window.GAPS, gapshots: window.GAPSHOTS, aud: window.AUD, end: window.END, errs: window.ERRS})")
        br.close()
    for e in d["errs"]: print("  ОШИБКА МОНТАЖА:", e)
    return d


def pieces(d):
    """Программа: [{id, kind, o, T0, v0, v1, p0, p1, gap}] — подряд, без дыр."""
    shots, end = d["shots"], d["end"]
    starts = [s[1] for s in shots]
    gaps = sorted(d["gaps"], key=lambda g: g[0])
    pts = sorted(set(starts + [g[0] for g in gaps] + [end]))
    out, p = [], 0.0
    gi = 0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        while gi < len(gaps) and abs(gaps[gi][0] - a) < 1e-6:
            anchor, dur, gid = gaps[gi]
            sh = next((s for s in shots if s[0] == gid), None)
            if sh: out.append(dict(id=gid, kind=sh[2], o=(sh[3] if len(sh) > 3 else None) or {}, T0=sh[1], v0=anchor, v1=anchor + dur, p0=p, p1=p + dur, gap=True))
            else: k, o = d["gapshots"][gid]; out.append(dict(id=gid, kind=k, o=o, T0=0.0, v0=0.0, v1=dur, p0=p, p1=p + dur, gap=True))
            p += dur; gi += 1
        if b <= a: continue
        idx = max(j for j, s in enumerate(shots) if s[1] <= a + 1e-9)
        s = shots[idx]
        if out and not out[-1]["gap"] and out[-1]["id"] == s[0]: out[-1]["v1"] = b; out[-1]["p1"] = p + (b - a)
        else: out.append(dict(id=s[0], kind=s[2], o=(s[3] if len(s) > 3 else None) or {}, T0=s[1], v0=a, v1=b, p0=p, p1=p + (b - a), gap=False))
        p += b - a
    n = int(p / SPEED * FPS)
    for i, q in enumerate(out):
        q["k0"] = int(np.ceil(q["p0"] / SPEED * FPS - 1e-6)); q["k1"] = int(np.ceil(q["p1"] / SPEED * FPS - 1e-6)) if i + 1 < len(out) else n
        q["n"] = q["k1"] - q["k0"]; q["name"] = f"{i:03d}_{q['id']}"
    return [q for q in out if q["n"] > 0], n


def prog_time(d, v, gap=None):
    """Секунда голоса (или секунда внутри вставки gap) → секунда программы (до ускорения)."""
    gaps = sorted(d["gaps"], key=lambda g: g[0])
    if gap:
        p = 0.0
        for anchor, dur, gid in gaps:
            if gid == gap: return anchor + p + v
            p += dur
    return v + sum(dur for anchor, dur, gid in gaps if anchor <= v + 1e-6)


# ---------------- кадры из браузера ----------------
_W = {}


def _init():
    from playwright.sync_api import sync_playwright
    _W["pw"] = sync_playwright().start()
    _W["br"] = _W["pw"].chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS)


def _chunk(task):
    sid, t0, png, frames = task
    pg = _W["br"].new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"file://{SRC}?s={sid}&t0={t0}&f=0")
    pg.wait_for_function("document.body.dataset.ready === '1' && !!window.G.seek", timeout=60000)
    pg.evaluate("document.fonts.ready")
    pg.wait_for_function("[...document.images].every(i => i.complete && i.naturalWidth > 0)", timeout=60000)
    pg.evaluate("G.seek(0)")
    for name, f in frames:
        pg.evaluate(f"G.seek({f:.4f})")
        pg.screenshot(path=name, type="png", omit_background=png)     # кадры без потерь: одна кодировка — сам мастер
    pg.close()
    return sid, len(frames), errs


def shoot(tasks, jobs):
    import multiprocessing as mp
    t0, done, tot = time.time(), 0, sum(len(t[3]) for t in tasks)
    with mp.get_context("spawn").Pool(jobs, initializer=_init) as pool:
        for sid, n, errs in pool.imap_unordered(_chunk, tasks):
            done += n
            for e in set(errs): print(sid, "JS:", e, file=sys.stderr)
            if done % 600 < n or done == tot: print(f"  кадры {done}/{tot} ({time.time() - t0:.0f} с)", flush=True)


def frame_tasks(ps, only=None, stills=None):
    tasks = []
    for q in ps:
        if q["kind"] == "stock" or (only and q["id"] not in only): continue
        png = q["kind"] in ("host", "demo")
        fr = []
        for k in range(q["k0"], q["k1"]):
            v = q["v0"] + (k * SPEED / FPS - q["p0"])
            fr.append((os.path.join(FR, f"{k:06d}.png"), (v - q["T0"]) * FPS))
        for i in range(0, len(fr), 150): tasks.append((q["id"], q["T0"], png, fr[i:i + 150]))
    return sorted(tasks, key=lambda x: -len(x[3]))


# ---------------- ведущий ----------------
def heygen_map():
    m = json.load(open(os.path.join(EP, "heygen", "heygen_map.json")))
    return m["segments"]


def check_host(ps):
    segs = heygen_map()
    for q in ps:
        if q["kind"] != "host": continue
        ok = any(s["voice_final"][0] - .3 <= q["v0"] and q["v1"] <= s["voice_final"][1] + .05 for s in segs)
        if not ok: print(f"  ВНИМАНИЕ: ведущий {q['id']} {q['v0']:.2f}–{q['v1']:.2f} вне кусков HeyGen")
    hl = [q for q in ps if q["kind"] == "host"]
    print(f"  ведущий: {len(hl)} кусков, {sum(q['n'] for q in hl) / FPS:.0f} с из {sum(q['n'] for q in ps) / FPS:.0f} с")


def crop_rect(crop, W, H, z=1.0):
    x0, y0, w = CROPS[crop]
    cw, ch = w * W, w * H
    fx, fy = FACE[0] * W, FACE[1] * H
    nx0, ny0 = x0 * W, y0 * H
    # наезд z вокруг лица внутри кропа
    nw, nh = cw / z, ch / z
    rx = fx - (fx - nx0) / z; ry = fy - (fy - ny0) / z
    return rx, ry, nw, nh


def host_base_cmd(q, heygen):
    """ffmpeg-вход базового слоя ведущего: (аргументы входа, фильтр, stdin-генератор или None)."""
    n = q["n"]
    if heygen:
        segs = heygen_map()
        v = q["v0"] + (q["k0"] * SPEED / FPS - q["p0"])
        s = next(s for s in segs if s["voice_final"][0] - .3 <= q["v0"] <= s["voice_final"][1])
        hs = max(0.0, s["heygen"][0] + (v - s["voice_final"][0]) / SPEED + HG_OFFSET)
        W, H = HG_SIZE
        rx, ry, nw, nh = crop_rect(q["o"]["crop"], W, H)
        return ["-ss", f"{hs:.3f}", "-i", heygen], f"[0:v]fps={FPS},crop={nw:.0f}:{nh:.0f}:{rx:.0f}:{ry:.0f},scale=1920:1080:flags=bilinear,setsar=1", None
    from PIL import Image
    im = Image.open(HOSTIMG).convert("RGB"); W, H = im.size

    def gen():
        for j in range(n):
            z = 1 + 0.03 * j / max(1, n - 1)
            rx, ry, nw, nh = crop_rect(q["o"]["crop"], W, H, z)
            sx, sy = nw / 1920, nh / 1080
            yield im.transform((1920, 1080), Image.AFFINE, (sx, 0, rx, 0, sy, ry), resample=Image.BILINEAR).tobytes()
    return ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-"], "[0:v]null", gen


HG_SIZE = (1920, 1080)


def encode_piece(args):
    q, heygen = args
    out = os.path.join(SEG, q["name"] + ".mp4")
    n = q["n"]
    lut = f"lut3d=file={LUT}:interp=tetrahedral"
    if q["kind"] == "stock":
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(q["o"].get("ss", 0)), "-i", q["o"]["file"], "-frames:v", str(n),
               "-vf", f"fps={FPS},scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,{lut},format=yuv420p", "-an", *X264, out]
        subprocess.run(cmd, check=True); return q["name"]
    if q["kind"] not in ("host", "demo"):
        cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-start_number", str(q["k0"]), "-i", os.path.join(FR, "%06d.png"),
               "-frames:v", str(n), "-vf", f"{lut},format=yuv420p", *X264, out]
        subprocess.run(cmd, check=True); return q["name"]
    ov = os.path.join(OVL, q["name"] + ".mov")
    if q["kind"] == "demo":
        if os.path.exists(os.path.join(FR, f"{q['k0']:06d}.png")):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-start_number", str(q["k0"]), "-i", os.path.join(FR, "%06d.png"),
                            "-frames:v", str(n), "-c:v", "png", "-pix_fmt", "rgba", ov], check=True)
        x, y, w, h = HOLE
        if DEMO_FILE:
            inp = ["-ss", f"{DEMO_AT.get(q['o']['id'], 0.0):.3f}", "-i", DEMO_FILE]
            f0 = f"[0:v]fps={FPS},scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,pad=1920:1080:{x}+({w}-iw)/2:{y}+({h}-ih)/2:color=black,setsar=1,format=rgb24[b]"
        else:
            inp = ["-loop", "1", "-framerate", str(FPS), "-i", demo_placeholder(q["o"]["id"])]; f0 = "[0:v]format=rgb24[b]"
        cmd = ["ffmpeg", "-y", "-v", "error", *inp, "-i", ov, "-filter_complex", f"{f0};[b][1:v]overlay=format=auto,{lut},format=yuv420p[o]",
               "-map", "[o]", "-frames:v", str(n), "-an", *X264, out]
        subprocess.run(cmd, check=True); return q["name"]
    if os.path.exists(os.path.join(FR, f"{q['k0']:06d}.png")):        # свежие кадры слоя → в mov (для --heygen потом без перерисовки)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-start_number", str(q["k0"]), "-i", os.path.join(FR, "%06d.png"),
                        "-frames:v", str(n), "-c:v", "png", "-pix_fmt", "rgba", ov], check=True)
    inp, f0, gen = host_base_cmd(q, heygen)
    cmd = ["ffmpeg", "-y", "-v", "error", *inp, "-i", ov, "-filter_complex", f"{f0},{lut},format=rgb24[b];[b][1:v]overlay=format=auto,format=yuv420p[o]",
           "-map", "[o]", "-frames:v", str(n), "-an", *X264, out]
    if gen:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for b in gen(): p.stdin.write(b)
        p.stdin.close(); p.wait()
        if p.returncode: raise SystemExit(f"ошибка куска {q['name']}")
    else:
        subprocess.run(cmd, check=True)
    return q["name"]


DEMO_TXT = {"d1": "демо-счёт: режим демо-торговли, баланс 1 000 USDT", "d_order": "окно ордера: бессрочный BTCUSDT · плечо 1× · лимит · количество · TP/SL",
            "d_final": "цена ликвидации в окне ордера · нажатие · ордер в списке со стопом и тейком"}


def demo_placeholder(did):
    """Заглушка «запись экрана Bybit — будет» (поддельный интерфейс биржи не рисуем)."""
    from PIL import Image, ImageDraw, ImageFont
    path = os.path.join(OUT, f".demo_ph_{did}.png")
    if os.path.exists(path): return path
    im = Image.new("RGB", (1920, 1080), (0, 0, 0)); d = ImageDraw.Draw(im)
    x, y, w, h = HOLE
    d.rectangle([x, y, x + w, y + h], fill=(21, 24, 30))
    for i in range(0, w + h, 44): d.line([(x + i, y), (x + i - h, y + h)], fill=(26, 30, 37), width=18)
    d.rectangle([0, 0, 1919, y - 1], fill=(0, 0, 0))
    fb = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Montserrat-VF.ttf"), 64); fb.set_variation_by_name("ExtraBold")
    fs = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "InterDisplay-SemiBold.otf"), 34)
    for txt, f, yy, col in (("ЗАПИСЬ ЭКРАНА BYBIT — БУДЕТ", fb, y + h / 2 - 60, (154, 164, 178)), (DEMO_TXT.get(did, did), fs, y + h / 2 + 40, (110, 120, 134))):
        tw = d.textlength(txt, font=f); d.text((x + (w - tw) / 2, yy), txt, font=f, fill=col)
    im.save(path); return path


def hg_measure(heygen):
    """Сдвиг HeyGen относительно heygen_audio.wav по огибающей звука (первые 150 с): HeyGen = heygen_audio + сдвиг."""
    sr = 8000
    def env(path):
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-t", "150", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                                         capture_output=True, check=True).stdout, np.float32)
        e = np.abs(x)[: len(x) // 80 * 80].reshape(-1, 80).mean(1)          # 100 Гц
        return (e - e.mean()) / (e.std() + 1e-9)
    a, b = env(os.path.join(EP, "heygen", "heygen_audio.wav")), env(heygen)
    n = min(len(a), len(b)) - 400
    best = max(range(-300, 301), key=lambda L: float(np.dot(a[300:300 + n - 300], b[300 + L:300 + L + n - 300])))
    print(f"  сдвиг HeyGen по звуку: {best / 100:+.2f} с")
    return best / 100


def build_screens():
    """samples/news/obuch_e03/<id>.png → screens.js (размер + маркер по фразе: tesseract rus; явные mk — в screens.json рядом)."""
    import re as _re
    from PIL import Image
    ph = {"liq": ("bybit_liq_before_stop.png", ["Если цена маркировки достигнет вашего уровня ликвидации до того, как LTP достигнет триггера стоп-лосса, ваша позиция будет ликвидирована первой."]),
          "demo": ("bybit_demo.png", ["50 000 USDT, 50 000 USDC, 1 BTC и 1 ETH"])}
    meta = {}
    mj = os.path.join(NEWS, "screens.json")
    if os.path.exists(mj):                       # описания скринов: id или имя файла; marker — фраза для маркера, mk — готовые рамки
        for it in json.load(open(mj)).get("items", []):
            sid = it.get("id") or next((k for k, v in ph.items() if v[0] == it.get("file")), None)
            if sid: meta[sid] = it
    for sid, it in meta.items():
        if it.get("marker"): ph[sid] = (it.get("file", ph[sid][0]), [it["marker"]])
    HG = str.maketrans("авекмнорстух", "abekmhopctyx")          # латиница и кириллица, которые OCR путает (BTC ↔ ВТС)
    nrm = lambda w: _re.sub(r"[^0-9a-zа-я]", "", w.lower().replace("ё", "е")).translate(HG)
    hit = lambda o, x: o == x or (len(x) > 3 and o[:4] == x[:4]) or (len(x) >= 3 and x in o)
    scr = {}
    for sid, (fn, phrases) in ph.items():
        f = os.path.join(NEWS, meta.get(sid, {}).get("file", fn))
        if not os.path.exists(f): print(f"  скрин {sid}: нет {f} — остаётся заглушка"); continue
        w, h = Image.open(f).size
        mk = meta.get(sid, {}).get("mk")
        if not mk:
            tsv = subprocess.run(["tesseract", f, "-", "-l", "rus+eng", "tsv"], capture_output=True, text=True).stdout.splitlines()[1:]
            W = []
            for r in tsv:
                c = r.split("\t")
                if len(c) == 12 and c[11].strip() and nrm(c[11]): W.append((nrm(c[11]), int(c[6]), int(c[7]), int(c[8]), int(c[9]), (c[2], c[3], c[4])))
            mk = []
            for p in phrases:
                pw = [nrm(x) for x in p.split() if nrm(x)]; best, bi, first = 0, None, None
                for i in range(len(W)):
                    sc = sum(1 for j, x in enumerate(pw) if i + j < len(W) and hit(W[i + j][0], x))
                    if sc > best: best, bi = sc, i
                    if first is None and sc >= len(pw) * .7: first = i            # фраза на странице дважды — маркер на первом месте
                if first is not None: bi = first
                if bi is None or best < len(pw) * .5: print(f"  скрин {sid}: фраза не найдена «{p[:40]}…» — задайте mk в {mj}"); continue
                win = W[bi:bi + len(pw)]
                last = max(j for j, o in enumerate(win) if any(hit(o[0], x) for x in pw))
                lines = {}
                for x in win[:last + 1]: lines.setdefault(x[5], []).append(x)
                for ws in lines.values(): mk.append([min(x[1] for x in ws) - 4, min(x[2] for x in ws) - 4, max(x[1] + x[3] for x in ws) + 4, max(x[2] + x[4] for x in ws) + 4])
        scr[sid] = {"file": "../../news/obuch_e03/" + os.path.basename(f), "w": w, "h": h, "mk": mk}
        print(f"  скрин {sid}: {w}×{h}, маркер {mk}")
    with open(os.path.join(HERE, "screens.js"), "w") as fh: fh.write("window.SCR = " + json.dumps(scr, ensure_ascii=False) + ";\n")
    return [k for k in scr]


def seg_ok(q):
    f = os.path.join(SEG, q["name"] + ".mp4")
    if not os.path.exists(f): return False
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip()
    return r.isdigit() and int(r) == q["n"]


def encode(ps, jobs, only_host=False, heygen=None, keep=False, kinds=None):
    import multiprocessing as mp
    os.makedirs(SEG, exist_ok=True); os.makedirs(OVL, exist_ok=True)
    todo = [(q, heygen) for q in ps if (q["kind"] in (kinds or ("host",)) or not only_host) and not (keep and q["kind"] not in ("host", "demo") and seg_ok(q))]
    t0 = time.time()
    with mp.get_context("fork").Pool(jobs) as pool:
        for i, name in enumerate(pool.imap_unordered(encode_piece, sorted(todo, key=lambda x: -x[0]["n"]))):
            if i % 10 == 0: print(f"  куски {i + 1}/{len(todo)} ({time.time() - t0:.0f} с)", flush=True)
    print(f"  куски готовы за {time.time() - t0:.0f} с")


# ---------------- звук ----------------
def lufs(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); p = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", r)
    return float(i[-1]), (float(p[-1]) if p and p[-1] != "-inf" else -99)


def raw(path, sr, ch=2):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ar", str(sr), "-ac", str(ch), "-"],
                                        capture_output=True, check=True).stdout, np.float32).reshape(-1, ch).copy()


def wf32(path, x, sr):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", path],
                   input=np.ascontiguousarray(x, np.float32).tobytes(), check=True)


def build_audio(d, ps, nframes, wav):
    import sfx as S, render_demo as RD
    sr = S.SR
    v = raw(os.path.join(EP, "audio", "voice_final.wav"), sr)
    # голос программы: куски голоса + тишина на месте вставок
    parts, last = [], 0.0
    for anchor, dur, gid in sorted(d["gaps"], key=lambda g: g[0]):
        parts += [v[int(last * sr):int(anchor * sr)], np.zeros((int(dur * sr), 2), np.float32)]; last = anchor
    parts.append(v[int(last * sr):int(d["end"] * sr)])
    prog = np.concatenate(parts)
    total = ps[-1]["p1"]
    if len(prog) < int(total * sr): prog = np.pad(prog, ((0, int(total * sr) - len(prog)), (0, 0)))
    wf32("/tmp/e03_voice_prog.wav", prog, sr)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/e03_voice_prog.wav", "-af", f"atempo={SPEED}", "-ar", str(sr), "-c:a", "pcm_f32le", "/tmp/e03_voice_t.wav"], check=True)
    li, _ = lufs("/tmp/e03_voice_t.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/e03_voice_t.wav", "-af", f"volume={VOICE_LUFS - li:.2f}dB,alimiter=limit=0.79:attack=5:release=50:level=false",
                    "-ar", str(sr), "-c:a", "pcm_f32le", "/tmp/e03_voice_m.wav"], check=True)
    lv, pv = lufs("/tmp/e03_voice_m.wav")
    vm = raw("/tmp/e03_voice_m.wav", sr)
    dur = nframes / FPS
    vm = vm[:int(dur * sr)]
    if len(vm) < int(dur * sr): vm = np.pad(vm, ((0, int(dur * sr) - len(vm)), (0, 0)))
    ev, ex = [], []
    for t, k, db, pan, p, gap in d["aud"]:
        tt = prog_time(d, t, gap) / SPEED
        e = {"t": tt, "k": k, "db": db, "pan": pan, "p": p}
        (ex if k == "logo" or k.startswith("file:") else ev).append(e)
    st = S.render(ev, dur, gain_db=SFX_GAIN)
    RD.LOGO_LUFS, RD.LOGO_PEAK = -22.0, -17.0
    logo = None
    for e in ex:
        if e["k"] == "logo":
            if logo is None:
                x = RD.extra_sound("logo", 0, LOGO); y = np.concatenate([x, np.zeros(int(1.0 * sr), np.float32)])
                for dl, g in ((0.11, .42), (0.23, .30), (0.37, .2), (0.55, .13), (0.78, .08)):
                    k = int(dl * sr); y[k:k + len(x)] += x * g
                y *= np.linspace(1, 0, len(y)) ** 0.5
                logo = (y * 10 ** (-17 / 20) / np.abs(y).max()).astype(np.float32)
            x = logo
        else:
            x = RD.extra_sound(e["k"], e["db"], LOGO)
        k0 = int(e["t"] * sr); x = x[:max(0, len(st) - k0)]; pan = float(e["pan"])
        st[k0:k0 + len(x), 0] += x * np.sqrt(0.5 * (1 - pan)) * 1.414
        st[k0:k0 + len(x), 1] += x * np.sqrt(0.5 * (1 + pan)) * 1.414
    st = st[:len(vm)]
    print(f"  голос {li:.1f} → {lv:.1f} LUFS, true peak {pv:.1f} dBTP; эффектов {len(d['aud'])}, пик {20 * np.log10(np.abs(st).max() + 1e-9):.1f} dBFS")
    wf32("/tmp/e03_sum.wav", vm + st, sr)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/e03_sum.wav", "-af", "alimiter=limit=0.891:attack=5:release=50:level=false", "-c:a", "pcm_s16le", wav], check=True)
    l2, p2 = lufs(wav); print(f"  сумма: {l2:.1f} LUFS, true peak {p2:.1f} dBTP")


def assemble(ps, wav):
    lst = os.path.join(OUT, ".concat.txt")
    with open(lst, "w") as f:
        for q in ps: f.write(f"file '{os.path.join(SEG, q['name'] + '.mp4')}'\n")
    final = os.path.join(OUT, "final.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", final], check=True)
    dd = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", final], capture_output=True, text=True).stdout)
    print(final, f"{dd:.2f} с")


def main():
    global HG_SIZE
    a = sys.argv[1:]
    jobs = 3
    if "--jobs" in a: i = a.index("--jobs"); jobs = int(a[i + 1]); del a[i:i + 2]
    global HG_OFFSET, DEMO_FILE, DEMO_AT
    if "--hg-offset" in a: i = a.index("--hg-offset"); HG_OFFSET = float(a[i + 1]); del a[i:i + 2]
    if "--demo" in a: i = a.index("--demo"); DEMO_FILE = os.path.abspath(a[i + 1]); del a[i:i + 2]
    if "--demo-at" in a:
        i = a.index("--demo-at"); j = i + 1
        while j < len(a) and "=" in a[j]: k, v = a[j].split("="); DEMO_AT[k] = float(v); j += 1
        del a[i:j]
    heygen = None
    if "--heygen" in a:
        i = a.index("--heygen"); heygen = os.path.abspath(a[i + 1]); del a[i:i + 2]
        w, h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", heygen],
                              capture_output=True, text=True).stdout.strip().split(",")[:2]
        HG_SIZE = (int(w), int(h))
        if HG_OFFSET is None: HG_OFFSET = hg_measure(heygen)
    if HG_OFFSET is None: HG_OFFSET = 0.80
    if "--screens" in a:
        ids = build_screens()
        a = [x for x in a if x != "--screens"] + (["--redo"] if "--redo" not in a else []) + ["sc_" + k for k in ids]
    d = load()
    ps, n = pieces(d)
    check_host(ps)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"pieces": [{k: q[k] for k in ("name", "id", "kind", "T0", "v0", "v1", "p0", "p1", "k0", "k1")} | {"crop": q["o"].get("crop")} for q in ps], "frames": n},
              open(os.path.join(OUT, ".timeline.json"), "w"), ensure_ascii=False, indent=0)
    print(f"монтаж: {len(ps)} кусков, {n} кадров, {n / FPS:.1f} с")
    if "--stills" in a:
        ts = [float(x) for x in a[a.index("--stills") + 1:]]
        dd = "/tmp/e03_stills"; shutil.rmtree(dd, ignore_errors=True); os.makedirs(dd)
        tasks = []
        for t in ts:
            q = next(q for q in ps if not q["gap"] and q["v0"] <= t < q["v1"])
            if q["kind"] == "stock": continue
            png = q["kind"] in ("host", "demo")
            tasks.append((q["id"], q["T0"], png, [(os.path.join(dd, f"{t:07.2f}_{q['id']}.{'png' if png else 'jpg'}"), (t - q["T0"]) * FPS)]))
        shoot(tasks, min(jobs, len(tasks)))
        from PIL import Image
        im = Image.open(HOSTIMG).convert("RGB"); W, H = im.size
        for (sid, T0, png, fr) in tasks:
            if not png: continue
            q = next(q for q in ps if q["id"] == sid)
            if q["kind"] == "demo": base = Image.open(demo_placeholder(q["o"]["id"])).convert("RGBA")
            else:
                rx, ry, nw, nh = crop_rect(q["o"]["crop"], W, H)
                base = im.transform((1920, 1080), Image.AFFINE, (nw / 1920, 0, rx, 0, nh / 1080, ry), resample=Image.BILINEAR).convert("RGBA")
            ov = Image.open(fr[0][0]).convert("RGBA"); base.alpha_composite(ov); base.convert("RGB").save(fr[0][0][:-4] + ".jpg", quality=90); os.remove(fr[0][0])
        print(dd); return
    if "--gapstills" in a:
        dd = "/tmp/e03_stills"; os.makedirs(dd, exist_ok=True)
        tasks = [(q["id"], q["T0"], False, [(os.path.join(dd, f"gap_{q['id']}.jpg"), (q["v0"] + (q["v1"] - q["v0"]) * .8 - q["T0"]) * FPS)]) for q in ps if q["gap"]]
        shoot(tasks, jobs); print(dd); return
    wav = os.path.join(OUT, ".audio.wav")
    if "--redo" in a:                 # перерисовать и пересобрать только эти куски (по id), звук прежний
        ids = set(a[a.index("--redo") + 1:])
        shoot(frame_tasks(ps, only=ids), 2)
        for q in ps:
            if q["id"] in ids: encode_piece((q, heygen))
        if heygen: encode(ps, 2, only_host=True, heygen=heygen)
        if DEMO_FILE: encode(ps, 2, only_host=True, kinds=("demo",))
        build_audio(d, ps, n, wav); assemble(ps, wav); return
    if "--encode-only" in a:          # кадры уже сняты: собрать куски (графика — только недостающие), ведущий — HeyGen, если задан
        encode(ps, 2, heygen=heygen, keep=True); build_audio(d, ps, n, wav); assemble(ps, wav); return
    if heygen or DEMO_FILE:           # подстановка: пересобираются только куски с ведущим и/или записью экрана
        encode(ps, 2, only_host=True, heygen=heygen, kinds=(("host",) if heygen else ()) + (("demo",) if DEMO_FILE else ())); build_audio(d, ps, n, wav); assemble(ps, wav); return
    if "--audio-only" not in a:
        shutil.rmtree(FR, ignore_errors=True); os.makedirs(FR)
        t0 = time.time(); shoot(frame_tasks(ps), jobs); print(f"кадры за {time.time() - t0:.0f} с")
        shutil.rmtree(OVL, ignore_errors=True)
        encode(ps, 2)
    build_audio(d, ps, n, wav)
    assemble(ps, wav)


if __name__ == "__main__":
    main()
