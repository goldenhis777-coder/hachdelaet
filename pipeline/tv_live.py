"""ЖИВОЙ график TradingView: компьютер сам «работает» с настоящим графиком (двигает, приближает, рисует трендовую и сетап)
и снимает каждый кадр — получается запись экрана, как у ютуберов-трейдеров. Запуск — в GitHub Actions (workflow tv_live.yml).
    python3 pipeline/tv_live.py             # все jobs/tv_live/*.json без готового видео
job: {"out_dir": "samples/tv_live/<name>", "items": [{"id": "btc", "symbol": "BITSTAMP:BTCUSD", "interval": "D", "range": "6M",
       "theme": "dark", "script": ["pan", "zoom", "trend", "long"]}]}
На выходе <id>.mp4 (30 к/с, без курсора) и <id>.json: положение курсора в каждом кадре (курсор дорисовывается при монтаже)."""
import glob, http.server, json, os, shutil, subprocess, sys, threading, time
from functools import partial
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

FPS = 30; SCALE = 2; VIEW = {"width": 1600, "height": 932}     # график (iframe) ровно 1600×900 = 16:9 → на весь кадр 1920×1080
WIDGET = """<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;height:100%;background:#000}</style></head><body>
<div class="tradingview-widget-container" style="height:100%;width:100%">
 <div class="tradingview-widget-container__widget" style="height:calc(100% - 32px);width:100%"></div>
 <div class="tradingview-widget-copyright"><a href="https://www.tradingview.com/" rel="noopener nofollow" target="_blank"><span class="blue-text">Track all markets on TradingView</span></a></div>
 <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>CFG</script>
</div></body></html>"""


def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


class Rec:
    def __init__(self, page, clip, d):
        self.p, self.clip, self.d = page, clip, d; self.n = 0; self.cur = []; self.pos = (clip["x"] + clip["width"] * 0.8, clip["y"] + clip["height"] * 0.5)
        self.down = []; self.log = []
        os.makedirs(d, exist_ok=True); self.p.mouse.move(*self.pos)

    def snap(self, wait=0):
        if wait: self.p.wait_for_timeout(wait)
        f = os.path.join(self.d, f"f_{self.n:05d}.jpg"); self.p.screenshot(path=f, clip=self.clip, type="jpeg", quality=92)
        self.cur.append([round(self.pos[0] - self.clip["x"], 1), round(self.pos[1] - self.clip["y"], 1), int(bool(self.down))]); self.n += 1; return f

    def hold(self, sec):
        f = self.snap(60)
        for _ in range(int(sec * FPS) - 1):
            g = os.path.join(self.d, f"f_{self.n:05d}.jpg"); shutil.copy(f, g); self.cur.append(self.cur[-1]); self.n += 1

    def move(self, to, sec, wait=0):
        x0, y0 = self.pos; k = max(1, int(sec * FPS))
        for i in range(1, k + 1):
            u = ease(i / k); self.pos = (x0 + (to[0] - x0) * u, y0 + (to[1] - y0) * u); self.p.mouse.move(*self.pos); self.snap(wait)

    def drag(self, to, sec):
        self.p.mouse.down(); self.down = [1]; self.move(to, sec, wait=15); self.p.mouse.up(); self.down = []

    def click(self):
        self.p.mouse.down(); self.down = [1]; self.snap(30); self.p.mouse.up(); self.down = []

    def wheel(self, total, sec):
        k = max(1, int(sec * FPS))
        for i in range(k): self.p.mouse.wheel(0, total / k); self.snap(25)


def analyze(png, scale=SCALE):
    """Свечи на снимке (в css-пикселях клипа): по каждому столбцу верх/низ; последний столбец со свечой."""
    a = np.asarray(Image.open(png).convert("RGB")).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    col = ((g > r + 40) & (g > 100) & (b > 60) & (b < g)) | ((r > g + 120) & (r > 150) & (b < 140) & (b > g - 40))
    H, W = col.shape; col[: int(70 * scale)] = False; col[H - int(40 * scale):] = False; col[:, W - int(75 * scale):] = False; col[:, : int(56 * scale)] = False
    cnt = col.sum(0); xs = np.where(cnt >= 5)[0]
    if not len(xs): return None
    top = {int(x): int(np.where(col[:, x])[0].min()) for x in xs}; bot = {int(x): int(np.where(col[:, x])[0].max()) for x in xs}
    return {"xs": xs, "top": top, "bot": bot, "W": W, "H": H, "s": scale}


def swing_high(an, f0, f1):
    W = an["W"]; cand = [x for x in an["xs"] if f0 * W <= x <= f1 * W]
    if not cand: return None
    x = min(cand, key=lambda x: an["top"][x]); return (x / an["s"], an["top"][x] / an["s"])


def record(page, it, od):
    rid = it["id"]; d = os.path.join("/tmp/tvlive", rid); shutil.rmtree(d, ignore_errors=True)
    box = page.query_selector("iframe").bounding_box(); clip = {"x": box["x"], "y": box["y"], "width": box["width"], "height": box["height"]}
    R = Rec(page, clip, d); fr = page.frames[1] if len(page.frames) > 1 else page.main_frame
    cx, cy = clip["x"] + clip["width"] * 0.55, clip["y"] + clip["height"] * 0.5
    back = int(it.get("back_px", 0))                  # тихо уехать в прошлое (без кадров): тянем график вправо порциями
    while back > 0:
        step = min(700, back); page.mouse.move(cx - step / 2, cy); page.mouse.down()
        for j in range(1, 15): page.mouse.move(cx - step / 2 + step * j / 14, cy)
        page.mouse.up(); page.wait_for_timeout(350); back -= step
    if it.get("back_px"): page.wait_for_timeout(2500)
    R.hold(0.6)
    script = it.get("script", ["pan", "zoom", "trend", "long"])
    if "pan" in script:
        R.move((cx, cy), 0.6); R.drag((cx + 430, cy + 10), 1.7); R.hold(0.3); R.drag((cx - 10, cy), 1.5); R.hold(0.2)
    if "zoom" in script:
        R.move((clip["x"] + clip["width"] * 0.82, cy), 0.4); R.wheel(-900, 1.1); R.hold(0.3)
    an = analyze(R.snap()); Wc = clip["width"]
    to_page = lambda x, y: (clip["x"] + x / SCALE, clip["y"] + y / SCALE)
    if "trend" in script and an:                      # трендовая: от главной вершины к следующей, более низкой
        cand = [x for x in an["xs"] if 0.25 * an["W"] <= x <= 0.85 * an["W"]]
        p1x = min(cand, key=lambda x: an["top"][x]) if cand else None
        later = [x for x in an["xs"] if p1x is not None and p1x + 0.06 * an["W"] <= x <= 0.95 * an["W"] and an["top"][x] > an["top"][p1x] + 6]
        btn = fr.query_selector('[data-name="linetool-group-trend-line"]')
        if p1x is not None and later and btn:
            # вторая точка — самая высокая из более поздних вершин (касание сверху)
            p2x = min(later, key=lambda x: an["top"][x])
            a1 = to_page(p1x, an["top"][p1x] - 3 * SCALE); a2 = to_page(p2x, an["top"][p2x] - 3 * SCALE)
            k = (clip["x"] + Wc * 0.93 - a1[0]) / max(1, a2[0] - a1[0]); e = (a1[0] + (a2[0] - a1[0]) * k, a1[1] + (a2[1] - a1[1]) * k)
            bb = btn.bounding_box(); R.move((bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2), 0.6); R.click(); R.hold(0.1)
            R.move(a1, 0.7); R.click(); R.move(e, 1.3, wait=10); R.click(); R.hold(0.3); R.log.append({"trend": [a1, e]})
        else: R.log.append({"trend": "нет точек/кнопки", "p1x": p1x})
    if "long" in script and an:                       # сетап «как заходил»: вход у минимума, стоп под ним, цель — следующая вершина
        names = fr.evaluate("""() => [...document.querySelectorAll('[data-name]')].map(e => e.getAttribute('data-name'))""")
        lows = [x for x in an["xs"] if 0.30 * an["W"] <= x <= 0.62 * an["W"]]
        btn = fr.query_selector('[data-name="linetool-group-prediction-and-measurement"]')
        if lows and btn:
            lx = max(lows, key=lambda x: an["bot"][x]); ly = an["bot"][lx]
            later = [x for x in an["xs"] if lx + 0.05 * an["W"] <= x <= 0.90 * an["W"]]
            hx = min(later, key=lambda x: an["top"][x]) if later else lx; hy = an["top"][hx]
            entry = to_page(lx + 10 * SCALE, ly - 22 * SCALE); stop_y = to_page(0, ly + 16 * SCALE)[1]; tgt_y = to_page(0, hy + 8 * SCALE)[1]
            bb = btn.bounding_box(); R.move((bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2), 0.6); R.click(); R.hold(0.15)
            R.move(entry, 0.8); R.click(); R.hold(0.2)
            img = np.asarray(Image.open(R.snap())).astype(int); r, g, b = img[..., 0], img[..., 1], img[..., 2]
            blue = (b > 180) & (r < 90) & (g > 70) & (g < 160)              # ручки выделенной фигуры TradingView
            cx = int((entry[0] - clip["x"]) * SCALE); band = blue[:, max(0, cx - 14 * SCALE): cx + 14 * SCALE]
            ys = np.where(band.any(1))[0]
            if len(ys) >= 2:
                top_h, bot_h = ys.min() / SCALE + clip["y"], ys.max() / SCALE + clip["y"]
                xs_h = np.where(band[ys.min()])[0]; hxp = clip["x"] + (max(0, cx - 14 * SCALE) + xs_h.mean()) / SCALE
                R.log.append({"long": {"entry": entry, "handles": [top_h, bot_h], "target_y": tgt_y, "stop_y": stop_y}})
                R.move((hxp, top_h), 0.4); R.drag((hxp, tgt_y), 0.9); R.hold(0.15)            # цель — следующая вершина
                R.move((hxp, bot_h), 0.4); R.drag((hxp, stop_y), 0.6); R.hold(0.2)          # стоп — сразу под минимумом
            else: R.log.append({"long": "ручки не найдены", "entry": entry})
        else: R.log.append({"long": "нет минимума/кнопки", "names": names[:40]})
    R.move((clip["x"] + Wc * 0.5, clip["y"] + clip["height"] * 0.3), 0.5)
    R.hold(1.2)
    print("журнал:", json.dumps([x for x in R.log if "toolbar" not in x], ensure_ascii=False)[:1500])
    tb = [x for x in R.log if "toolbar" in x]
    if tb: print("toolbar:", json.dumps(tb[0]["toolbar"], ensure_ascii=False)[:3000])
    mp4 = os.path.join(od, rid + ".mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(d, "f_%05d.jpg"), "-c:v", "libx264", "-preset", "slow",
                    "-crf", "14", "-pix_fmt", "yuv420p", mp4], check=True)
    meta = {**it, "t_unix": round(time.time(), 1), "fps": FPS, "scale": SCALE, "clip_css": clip, "frames": R.n, "cursor": R.cur, "log": R.log}
    json.dump(meta, open(os.path.join(od, rid + ".json"), "w"), ensure_ascii=False)
    print(f"::notice::{rid}: {R.n} кадров ({R.n / FPS:.1f} с), шаги: " + "; ".join(json.dumps(x, ensure_ascii=False)[:160] for x in R.log if "toolbar" not in x))


def main():
    root = "/tmp/tvw"; os.makedirs(root, exist_ok=True)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8766), partial(http.server.SimpleHTTPRequestHandler, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start(); rc = 0
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        for jf in sorted(glob.glob("jobs/tv_live/*.json")):
            job = json.load(open(jf, encoding="utf-8")); od = job["out_dir"]; os.makedirs(od, exist_ok=True)
            if job.get("done"): continue
            for it in job["items"]:
                if os.path.exists(os.path.join(od, it["id"] + ".json")): continue
                ctx = br.new_context(viewport=VIEW, device_scale_factor=SCALE, locale="ru-RU", timezone_id="Europe/Moscow", color_scheme="dark",
                                     user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
                page = ctx.new_page()
                try:
                    cfg = {"autosize": True, "symbol": it["symbol"], "interval": it.get("interval", "D"), "timezone": it.get("timezone", "Europe/Moscow"),
                           "theme": it.get("theme", "dark"), "style": str(it.get("style", "1")), "locale": it.get("locale", "ru"), "allow_symbol_change": False,
                           "hide_side_toolbar": False, "hide_volume": True, "calendar": False, "save_image": False, "withdateranges": False,
                           "support_host": "https://www.tradingview.com"}
                    if it.get("range"): cfg["range"] = it["range"]
                    if it.get("studies"): cfg["studies"] = it["studies"]
                    open(os.path.join(root, it["id"] + ".html"), "w").write(WIDGET.replace("CFG", json.dumps(cfg)))
                    page.goto(f"http://127.0.0.1:8766/{it['id']}.html", wait_until="load", timeout=60000); page.wait_for_timeout(9000)
                    t = time.time(); record(page, it, od); print(f"{it['id']}: запись {time.time() - t:.0f} с")
                except Exception as e: print(f"::warning::{it['id']}: {type(e).__name__}: {str(e)[:400]}"); rc = 1
                finally: ctx.close()
        br.close()
    srv.shutdown(); return rc


if __name__ == "__main__":
    sys.exit(main())
