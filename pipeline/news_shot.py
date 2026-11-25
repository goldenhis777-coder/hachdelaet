"""Скриншоты настоящих новостей с сайтов для вставок в монтаж (запускается в GitHub Actions, Playwright + Chromium).
    python3 pipeline/news_shot.py                  # все jobs/news/*.json: пункты без готового PNG
job: {"out_dir": "samples/news/<name>", "items": [{"id": "trump", "url": "...", "highlight": ["фраза из заголовка"]}]}
На выходе <id>.png (верх страницы: шапка с логотипом, заголовок, лид; масштаб 2×) и <id>.json:
прямоугольники заголовка, лида, логотипа и фраз для жёлтого маркера (в пикселях PNG)."""
import glob, json, os, sys, time
from playwright.sync_api import sync_playwright

SCALE = 2
VIEW = {"width": 1440, "height": 900}

JS_PREP = r"""
() => {
  // согласие на cookies / закрыть всплывашки
  const words = ['принять', 'принимаю', 'согласен', 'согласна', 'понятно', 'хорошо', 'accept', 'agree', 'got it', 'ok', 'закрыть', 'allow'];
  for (const b of document.querySelectorAll('button, a[role=button], div[role=button]')) {
    const t = (b.innerText || '').trim().toLowerCase();
    if (t && t.length < 30 && words.some(w => t === w || t.startsWith(w))) { try { b.click(); } catch (e) {} }
  }
  // убрать то, что перекрывает статью: фиксированные окна не у верхнего края, баннеры, iframe-рекламу
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.position === 'sticky') {
      const r = el.getBoundingClientRect();
      const big = r.width * r.height > 0.25 * innerWidth * innerHeight;
      if (r.top > 120 || big) el.style.setProperty('display', 'none', 'important');
      else el.style.setProperty('position', 'absolute', 'important');
    }
  }
  for (const f of document.querySelectorAll('iframe')) f.style.setProperty('visibility', 'hidden', 'important');
  document.documentElement.style.setProperty('scroll-behavior', 'auto', 'important');
  return true;
}
"""

JS_MEASURE = r"""
(phrases) => {
  const R = r => ({x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height});
  const vis = el => { const r = el.getBoundingClientRect(); return r.width > 50 && r.height > 10; };
  let h1 = [...document.querySelectorAll('h1')].filter(vis)[0];
  if (!h1) h1 = [...document.querySelectorAll('[class*=title], [class*=headline]')].filter(vis).sort((a, b) => parseFloat(getComputedStyle(b).fontSize) - parseFloat(getComputedStyle(a).fontSize))[0];
  const out = {h1: h1 ? R(h1.getBoundingClientRect()) : null, h1_text: h1 ? h1.innerText.trim() : null, lede: null, logo: null, marks: []};
  if (h1) {   // лид: первый заметный абзац под заголовком
    const y0 = h1.getBoundingClientRect().bottom;
    const ps = [...document.querySelectorAll('p, [class*=lead], [class*=subtitle], [class*=anons], [class*=announce]')]
      .filter(p => vis(p) && p.getBoundingClientRect().top >= y0 - 5 && p.getBoundingClientRect().top < y0 + 500 && (p.innerText || '').trim().length > 60);
    if (ps.length) out.lede = R(ps[0].getBoundingClientRect());
  }
  const lg = [...document.querySelectorAll('header a[href="/"], a[href="/"] img, a[href="/"] svg, [class*=logo] img, [class*=logo] svg, img[alt*=logo i], [class*=logo]')].filter(vis)
    .filter(e => e.getBoundingClientRect().top < 200)[0];
  if (lg) out.logo = R(lg.getBoundingClientRect());
  // фразы для маркера: ищем в заголовке, потом в лиде, потом по всей странице
  const norm = s => s.replace(/[ \s]+/g, ' ').toLowerCase();
  const scopes = [h1, document.body].filter(Boolean);
  for (const ph of phrases) {
    let done = false;
    for (const sc of scopes) {
      if (done) break;
      const walker = document.createTreeWalker(sc, NodeFilter.SHOW_TEXT); const nodes = []; let full = '';
      while (walker.nextNode()) { const n = walker.currentNode; nodes.push([n, full.length]); full += n.nodeValue; }
      // нормализуем пробелы, но помним, какой символ исходного текста стоит за каждым символом нормализованного
      let nf = '', map = [], prevSp = false;
      for (let c = 0; c < full.length; c++) {
        const sp = /[\s\u00a0]/.test(full[c]);
        if (sp && prevSp) continue;
        nf += sp ? ' ' : full[c].toLowerCase(); map.push(c); prevSp = sp;
      }
      const q = norm(ph).trim(); const i = nf.indexOf(q);
      if (i < 0) continue;
      const loc = pos => { for (let k = nodes.length - 1; k >= 0; k--) if (nodes[k][1] <= pos) return [nodes[k][0], pos - nodes[k][1]]; };
      const [sn, so] = loc(map[i]), [en, eo] = loc(map[i + q.length - 1] + 1);
      const rg = document.createRange(); rg.setStart(sn, so); rg.setEnd(en, Math.min(eo, en.nodeValue.length));
      for (const r of rg.getClientRects()) if (r.width > 2) out.marks.push({phrase: ph, ...R(r)});
      done = true;
    }
  }
  out.page_w = document.documentElement.scrollWidth;
  return out;
}
"""


def shoot(page, item, out_dir):
    page.goto(item["url"], wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3500)
    page.evaluate(JS_PREP); page.wait_for_timeout(800); page.evaluate(JS_PREP)
    m = page.evaluate(JS_MEASURE, item.get("highlight", []))
    if not m["h1"]: raise RuntimeError("не нашёл заголовок")
    bottom = (m["lede"]["y"] + m["lede"]["h"]) if m["lede"] else (m["h1"]["y"] + m["h1"]["h"])
    H = int(min(bottom + 180, 2600))
    page.set_viewport_size({"width": VIEW["width"], "height": max(VIEW["height"], H)})
    page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(600); page.evaluate(JS_PREP)
    m = page.evaluate(JS_MEASURE, item.get("highlight", []))           # пересчёт после смены размера окна
    png = os.path.join(out_dir, item["id"] + ".png")
    page.screenshot(path=png, clip={"x": 0, "y": 0, "width": VIEW["width"], "height": H})
    sc = lambda r: None if r is None else {k: (v * SCALE if isinstance(v, (int, float)) else v) for k, v in r.items()}
    meta = {"url": item["url"], "title": m["h1_text"], "h1": sc(m["h1"]), "lede": sc(m["lede"]), "logo": sc(m["logo"]),
            "marks": [sc(r) for r in m["marks"]], "scale": SCALE, "height_css": H}
    json.dump(meta, open(os.path.join(out_dir, item["id"] + ".json"), "w"), ensure_ascii=False, indent=1)
    found = sorted({r["phrase"] for r in m["marks"]}); miss = [p for p in item.get("highlight", []) if p not in found]
    print(f"::notice::{item['id']}: «{(m['h1_text'] or '')[:80]}» маркер: {len(m['marks'])} строк" + (f", НЕ найдено: {miss}" if miss else ""))


def main():
    rc = 0
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        ctx = br.new_context(viewport=VIEW, device_scale_factor=SCALE, locale="ru-RU", timezone_id="Europe/Moscow",
                             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        for jf in sorted(glob.glob("jobs/news/*.json")):
            job = json.load(open(jf, encoding="utf-8")); od = job["out_dir"]; os.makedirs(od, exist_ok=True)
            if job.get("done"): continue
            for it in job["items"]:
                if os.path.exists(os.path.join(od, it["id"] + ".png")): continue
                page = ctx.new_page()
                try: shoot(page, it, od)
                except Exception as e: print(f"::warning::{it['id']}: {type(e).__name__}: {str(e)[:300]}"); rc = 1
                finally: page.close()
        br.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
