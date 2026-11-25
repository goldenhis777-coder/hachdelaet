"""Снимки НАСТОЯЩИХ графиков TradingView для монтажа (GitHub Actions: Playwright + Chromium + tesseract).
    python3 pipeline/tv_shot.py            # все jobs/tv/*.json: пункты без готового PNG
job: {"out_dir": "samples/tv/<name>", "items": [{"id": "btc_1d", "symbol": "BITSTAMP:BTCUSD", "interval": "D", "range": "12M",
       "theme": "light", "mode": "widget" | "page", "locale": "ru"}]}
widget — официальный виджет TradingView «Advanced Chart» (подпись TradingView остаётся, как требуют их правила);
page — сама страница tradingview.com/chart. На выходе <id>.png (2×) и <id>.json: шкала цены (price = a·y + b по распознанным
подписям оси), область графика, координаты свечей (самая высокая точка, последняя свеча)."""
import glob, http.server, json, os, re, subprocess, sys, threading, time
from functools import partial
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

SCALE = 2
VIEW = {"width": 1600, "height": 900}

WIDGET = """<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;height:100%;background:BG}</style></head><body>
<div class="tradingview-widget-container" style="height:100%;width:100%">
 <div class="tradingview-widget-container__widget" style="height:calc(100% - 32px);width:100%"></div>
 <div class="tradingview-widget-copyright"><a href="https://www.tradingview.com/" rel="noopener nofollow" target="_blank"><span class="blue-text">Track all markets on TradingView</span></a></div>
 <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>CFG</script>
</div></body></html>"""


def serve(root):
    h = partial(http.server.SimpleHTTPRequestHandler, directory=root)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), h); threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv


def ocr_axis(png, x0, x1, y0, y1):
    """Распознать подписи шкалы цены справа → линейная связь цена↔y (в пикселях PNG)."""
    im = Image.open(png).convert("L").crop((x0, y0, x1, y1))
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS); a = np.asarray(im)
    if a.mean() < 128: im = Image.fromarray(255 - a)            # тёмная тема → инвертировать
    p = "/tmp/axis.png"; im.save(p)
    tsv = subprocess.run(["tesseract", p, "stdout", "--psm", "6", "-c", "tessedit_char_whitelist=0123456789., ", "tsv"],
                         capture_output=True, text=True).stdout.splitlines()
    rows = {}
    for ln in tsv[1:]:
        f = ln.split("\t")
        if len(f) < 12 or not f[11].strip(): continue
        key = (f[2], f[3], f[4]); top, h = int(f[7]), int(f[9])
        rows.setdefault(key, []).append((int(f[6]), f[11], top + h / 2))
    pts = []
    for toks in rows.values():
        toks.sort(); s = "".join(t[1] for t in toks)
        s = re.sub(r"[.,]\d{1,2}$", "", s); s = re.sub(r"[^\d]", "", s)
        if len(s) >= 3:
            yc = np.mean([t[2] for t in toks]) / 2 + y0; pts.append((float(s), float(yc)))
    if len(pts) < 3: return None, pts
    P = np.array(pts)
    for _ in range(3):                                             # отбросить ошибки OCR: линейная регрессия + выбросы
        A = np.vstack([P[:, 1], np.ones(len(P))]).T; (a, b), *_ = np.linalg.lstsq(A, P[:, 0], rcond=None)
        err = np.abs(A @ [a, b] - P[:, 0]); keep = err < max(np.median(err) * 3, abs(a) * 3)
        if keep.all() or keep.sum() < 3: break
        P = P[keep]
    return {"a": float(a), "b": float(b), "n": int(len(P))}, pts


def candles(png, box, theme):
    """Пиксели свечей (зелёные/красные) в области графика: самая высокая точка, самая низкая, последняя свеча."""
    a = np.asarray(Image.open(png).convert("RGB")).astype(int)[box[1]:box[3], box[0]:box[2]]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    up = (g > r + 40) & (g > 100) & (b > 60) & (b < g)             # бирюзово-зелёные свечи TV (#089981 / #26a69a)
    dn = (r > g + 120) & (r > 150) & (b < 140) & (b > g - 40)      # красные (#f23645 / #ef5350), не оранжевый значок
    m = up | dn; ys, xs = np.where(m)
    if not len(xs): return None
    top = int(np.argmin(ys)); bot = int(np.argmax(ys)); xr = xs.max()
    last = ys[xs >= xr - 3]
    return {"high": [int(xs[top] + box[0]), int(ys[top] + box[1])], "low": [int(xs[bot] + box[0]), int(ys[bot] + box[1])],
            "last": [int(xr + box[0]), int(np.median(last) + box[1])], "x_first": int(xs.min() + box[0])}


def shoot(ctx, it, od, root):
    png = os.path.join(od, it["id"] + ".png"); dark = it.get("theme") == "dark"
    page = ctx.new_page()
    try:
        if it.get("mode", "widget") == "widget":
            cfg = {"autosize": True, "symbol": it["symbol"], "interval": it.get("interval", "D"), "timezone": "Europe/Moscow",
                   "theme": it.get("theme", "light"), "style": "1", "locale": it.get("locale", "ru"), "allow_symbol_change": False,
                   "hide_side_toolbar": True, "hide_volume": True, "calendar": False, "save_image": False, "withdateranges": False,
                   "support_host": "https://www.tradingview.com"}
            if it.get("range"): cfg["range"] = it["range"]
            html = WIDGET.replace("CFG", json.dumps(cfg)).replace("BG", "#131722" if dark else "#ffffff")
            open(os.path.join(root, it["id"] + ".html"), "w").write(html)
            page.goto(f"http://127.0.0.1:8765/{it['id']}.html", wait_until="load", timeout=60000); page.wait_for_timeout(9000)
        else:
            page.goto(f"https://www.tradingview.com/chart/?symbol={it['symbol']}&interval={it.get('interval', 'D')}", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(9000)
            page.keyboard.press("Escape"); page.wait_for_timeout(500)
            page.evaluate("""() => { for (const el of document.querySelectorAll('[data-dialog-name], [class*=dialog], [class*=toast], [class*=popup], [class*=banner]')) {
                const r = el.getBoundingClientRect(); if (r.width * r.height < innerWidth * innerHeight * 0.6) el.style.setProperty('display','none','important'); } }""")
            page.wait_for_timeout(800)
        page.screenshot(path=png)
    finally: page.close()
    W, H = VIEW["width"] * SCALE, VIEW["height"] * SCALE
    # шкала цены — узкая колонка справа; область графика — всё левее неё
    ax_x0, ax_x1 = W - 74 * SCALE, W - 4 * SCALE
    y_top, y_bot = (40 if it.get("mode", "widget") == "widget" else 80) * SCALE, H - 70 * SCALE
    mp, pts = ocr_axis(png, ax_x0, ax_x1, y_top, y_bot)
    plot = [4 * SCALE, y_top, ax_x0 - 4 * SCALE, y_bot]
    cd = candles(png, plot, it.get("theme", "light"))
    meta = {**it, "scale": SCALE, "plot": plot, "axis": [ax_x0, y_top, ax_x1, y_bot], "price_map": mp, "axis_ocr": pts[:30], "candles": cd}
    if mp and cd:
        f = lambda y: mp["a"] * y + mp["b"]
        meta["prices"] = {"high": round(f(cd["high"][1])), "low": round(f(cd["low"][1])), "last": round(f(cd["last"][1]))}
    json.dump(meta, open(os.path.join(od, it["id"] + ".json"), "w"), ensure_ascii=False, indent=1)
    print(f"::notice::{it['id']}: шкала {'ок' if mp else 'НЕ распознана'} ({len(pts)} подписей), свечи {'ок' if cd else 'не найдены'}, цены {meta.get('prices')}")


def main():
    root = "/tmp/tvw"; os.makedirs(root, exist_ok=True); srv = serve(root); rc = 0
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        for jf in sorted(glob.glob("jobs/tv/*.json")):
            job = json.load(open(jf, encoding="utf-8")); od = job["out_dir"]; os.makedirs(od, exist_ok=True)
            if job.get("done"): continue
            for it in job["items"]:
                if os.path.exists(os.path.join(od, it["id"] + ".png")): continue
                ctx = br.new_context(viewport=VIEW, device_scale_factor=SCALE, locale="ru-RU", timezone_id="Europe/Moscow",
                                     color_scheme="dark" if it.get("theme") == "dark" else "light",
                                     user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
                try: shoot(ctx, it, od, root)
                except Exception as e: print(f"::warning::{it['id']}: {type(e).__name__}: {str(e)[:300]}"); rc = 1
                finally: ctx.close()
        br.close()
    srv.shutdown(); return rc


if __name__ == "__main__":
    sys.exit(main())
