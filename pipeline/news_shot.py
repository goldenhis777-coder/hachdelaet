"""Скриншоты настоящих новостей с сайтов для вставок в монтаж (запускается в GitHub Actions, Playwright + Chromium).
    python3 pipeline/news_shot.py                  # все jobs/news/*.json: пункты без готового PNG
job: {"out_dir": "samples/news/<name>", "items": [{"id": "trump", "url": "...", "highlight": ["фраза из заголовка"], "full": true}]}
«full»: true — статья целиком до конца текста (а не 6–8 первых абзацев).
«section»: "Подзаголовок" — длинная статья: оставить заголовок и лид, а всё между лидом и этим подзаголовком (и пустые
заглушки рекламы) убрать, чтобы нужный раздел встал сразу под лид (17.12: Т—Ж «Что подорожает в 2027» — проезд в регионах).
«noimg»: true — убрать фото/тизеры с картинками ниже заголовка (чужие лица-стоки, ИИ-портреты; 18.12: news.ru, Т—Ж, РБК).
«squeeze»: true — схлопнуть пустые блоки ниже заголовка (спрятанная реклама оставляла дыры в тексте; 18.12: finance.mail.ru, МСК1)
и убрать комментарии читателей.
На выходе <id>.png (верх страницы: шапка с логотипом, заголовок, лид; масштаб 2×) и <id>.json:
прямоугольники заголовка, лида, логотипа и фраз для жёлтого маркера (в пикселях PNG)."""
import glob, json, os, sys, time, urllib.parse, urllib.request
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
      else el.style.setProperty('position', cs.position === 'sticky' ? 'static' : 'absolute', 'important');   // sticky → в поток, чтобы не наезжал на дату/заголовок
    }
  }
  for (const f of document.querySelectorAll('iframe')) f.style.setProperty('visibility', 'hidden', 'important');
  // реклама/промо/баннеры (правило канала: рекламы бирж, сервисов и баннеров в кадре нет) — убираем из потока
  const AD = /(^|[-_\s])(ad|ads|adv|advert|advertising|adfox|adriver|banner|promo|sponsor|sponsored|partner|teaser|smi2|rtb|yandex_rtb|direct|commercial|marketing|native)([-_\s\d]|$)/i;
  const art = document.querySelector('article, [itemprop=articleBody], main');
  // правка 13.12: у элемента сетки/флекса (колонки сайта, напр. «Лента» Коммерсанта) — только прятать, не вынимать из потока,
  // иначе статья съезжает в узкую колонку (на «Ъ» текст встал по одному слову в строке)
  const hide = el => { const pd = el.parentElement ? getComputedStyle(el.parentElement).display : '';
    if (/grid|flex/.test(pd)) el.style.setProperty('visibility', 'hidden', 'important'); else el.style.setProperty('display', 'none', 'important'); };
  for (const el of document.querySelectorAll('body *')) {
    const id = (el.id || '') + ' ' + (typeof el.className === 'string' ? el.className : '');
    if (AD.test(id) && !(art && (el === art || el.contains(art)))) { hide(el); continue; }
    const t = (el.innerText || '').trim();
    if (t.length < 400 && /^(реклама|advertisement|ad|продолжение после рекламы)\b/i.test(t) && el.getBoundingClientRect().height < 900 && !(art && el.contains(art)))
      hide(el);
  }
  for (const el of document.querySelectorAll('aside, ins, [data-ad], [data-advertising], [id^=yandex_rtb], [id^=adfox]')) if (!(art && (el === art || el.contains(art)))) hide(el);
  // правка 17.12: нативная реклама с подписью «Реклама» внутри блока (vbr.ru «Повышенная ставка…», finance.mail.ru) —
  // от подписи поднимаемся до самого крупного небольшого блока (не статья, не заголовок, ≤ 500 знаков, ≤ 2 абзацев) и прячем его
  const h1t = [...document.querySelectorAll('h1')].find(e => e.getBoundingClientRect().height > 10);
  const y1 = h1t ? h1t.getBoundingClientRect().bottom : 0;
  for (const lb of document.querySelectorAll('body *')) {
    if (lb.children.length || !/^реклама(\s*\d+\+)?$/i.test((lb.textContent || '').trim())) continue;
    if (lb.getBoundingClientRect().top < y1) continue;
    let blk = null;
    for (let a = lb.parentElement; a && a !== document.body; a = a.parentElement) {
      if ((art && (a === art || a.contains(art))) || (h1t && a.contains(h1t))) break;
      const t = (a.innerText || '').trim();
      if (t.length > 500 || a.getBoundingClientRect().height > 900 || a.querySelectorAll('p').length > 2) break;
      blk = a;
    }
    if (blk) hide(blk);
  }
  document.documentElement.style.setProperty('scroll-behavior', 'auto', 'important');
  return true;
}
"""

JS_MEASURE = r"""
(arg) => {
  const phrases = Array.isArray(arg) ? arg : (arg.phrases || []);
  const FULL = !Array.isArray(arg) && !!arg.full;   // «вся статья до конца» (Трейд Воркер, владелец 09.12.2026)
  const R = r => ({x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height});
  const vis = el => { const r = el.getBoundingClientRect(); return r.width > 50 && r.height > 10; };
  let h1 = [...document.querySelectorAll('h1')].filter(vis)[0];
  if (!h1) h1 = [...document.querySelectorAll('[class*=title], [class*=headline]')].filter(vis).sort((a, b) => parseFloat(getComputedStyle(b).fontSize) - parseFloat(getComputedStyle(a).fontSize))[0];
  const out = {h1: h1 ? R(h1.getBoundingClientRect()) : null, h1_text: h1 ? h1.innerText.trim() : null, lede: null, logo: null, date: null, date_text: null, paras: [], marks: []};
  let paraEls = [];
  if (h1) {   // лид и первые абзацы статьи под заголовком (в колонке статьи, не в боковой ленте)
    const hr = h1.getBoundingClientRect(), y0 = hr.bottom;
    const inCol = r => Math.abs(r.left - hr.left) < 160 && r.width > 250;
    const ps = [...document.querySelectorAll('p, [class*=lead], [class*=subtitle], [class*=anons], [class*=announce]')]
      .filter(p => { const r = p.getBoundingClientRect(); return vis(p) && inCol(r) && r.top >= y0 - 5 && r.top < y0 + (FULL ? 12000 : 3200) && (p.innerText || '').trim().length > 60; })
      .filter((p, i, a) => !a.some(q => q !== p && q.contains(p)))
      .sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
    if (ps.length) out.lede = R(ps[0].getBoundingClientRect());
    paraEls = ps.slice(0, FULL ? 60 : 8); out.paras = paraEls.map(p => R(p.getBoundingClientRect()));   // 6–8 абзацев: новость ВСЕГДА листается вниз (владелец 29.11.2026)
    // дата/время публикации рядом с заголовком
    const ds = [...document.querySelectorAll('time, [datetime], [itemprop=datePublished], [class*=date], [class*=time], [class*=publish]')]
      .filter(e => { const r = e.getBoundingClientRect(); const t = (e.innerText || '').trim();
        return vis(e) && t.length > 4 && t.length < 60 && /\d/.test(t) && Math.abs(r.top - hr.top) < 700 && r.left < hr.right && r.right > hr.left - 300; })
      .sort((a, b) => Math.abs(a.getBoundingClientRect().top - hr.top) - Math.abs(b.getBoundingClientRect().top - hr.top));
    if (ds.length) { out.date = R(ds[0].getBoundingClientRect()); out.date_text = ds[0].innerText.trim(); }
  }
  const lg = [...document.querySelectorAll('header a[href="/"], a[href="/"] img, a[href="/"] svg, [class*=logo] img, [class*=logo] svg, img[alt*=logo i], [class*=logo]')].filter(vis)
    .filter(e => e.getBoundingClientRect().top < 200)[0];
  if (lg) out.logo = R(lg.getBoundingClientRect());
  // фразы для маркера: ищем в заголовке, потом в лиде, потом по всей странице
  const norm = s => s.replace(/[ \s]+/g, ' ').toLowerCase();
  const scopes = [h1, ...paraEls, document.body].filter(Boolean);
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
      // правка 18.12: ссылка/span целиком внутри фразы даёт свой прямоугольник поверх текстового — одинаковые не дублируем (иначе двойная заливка)
      for (const r of rg.getClientRects()) { const b = R(r);
        if (r.width > 2 && !out.marks.some(o => o.phrase === ph && Math.abs(o.x - b.x) < 1.5 && Math.abs(o.y - b.y) < 1.5 && Math.abs(o.w - b.w) < 1.5)) out.marks.push({phrase: ph, ...b}); }
      done = true;
    }
  }
  out.page_w = document.documentElement.scrollWidth;
  return out;
}
"""


JS_TEXTS = r"""
() => {
  const skip = new Set(['SCRIPT','STYLE','NOSCRIPT','CODE','PRE','SVG','TEXTAREA','INPUT']);
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  window.__tn = []; const out = [];
  while (w.nextNode()) { const n = w.currentNode; const t = n.nodeValue;
    if (!t || t.trim().length < 2 || !/[A-Za-z]/.test(t)) continue;
    const el = n.parentElement; if (!el || skip.has(el.tagName)) continue;
    const r = el.getBoundingClientRect(); if (r.width === 0 || r.height === 0) continue;
    window.__tn.push(n); out.push(t); if (out.length > 900) break; }
  return out;
}
"""
JS_SECTION = r"""
(sec) => {
  const norm = s => (s || '').replace(/[\s\u00a0]+/g, ' ').trim().toLowerCase();
  const vis = el => { const r = el.getBoundingClientRect(); return r.width > 50 && r.height > 10; };
  let h1 = [...document.querySelectorAll('h1')].filter(vis)[0];   // как в JS_MEASURE: нет <h1> — самый крупный «title»
  if (!h1) h1 = [...document.querySelectorAll('[class*=title], [class*=headline]')].filter(vis).sort((a, b) => parseFloat(getComputedStyle(b).fontSize) - parseFloat(getComputedStyle(a).fontSize))[0];
  const hd = [...document.querySelectorAll('h2, h3, h4')].find(e => norm(e.innerText) === norm(sec));
  if (!h1 || !hd) return 'section: не нашёл ' + (h1 ? 'подзаголовок' : 'h1');
  const Y = el => { const r = el.getBoundingClientRect(); return [r.top + scrollY, r.bottom + scrollY, r.height]; };
  const top = Y(h1)[1];
  const lead = [...document.querySelectorAll('p')].find(p => Y(p)[0] > top && Y(p)[2] > 0 && (p.innerText || '').trim().length > 60);
  const y0 = lead ? Y(lead)[1] + 2 : top, y1 = Y(hd)[0] - 2;
  const inside = (el, a, b) => { const [t, bt, h] = Y(el); return h > 0 && t >= a && bt <= b; };
  const empty = el => !(el.innerText || '').trim() && !el.querySelector('img, svg, video, picture, canvas') && Y(el)[2] > 60;
  const kill = [];
  for (const el of document.querySelectorAll('body *')) {
    if (el.contains(hd) || el.contains(h1) || (lead && el.contains(lead))) continue;
    const pe = el.parentElement;
    if (inside(el, y0, y1) && !(pe && inside(pe, y0, y1))) kill.push(el);
    else if (inside(el, top, 1e9) && empty(el) && !(pe && inside(pe, top, 1e9) && empty(pe))) kill.push(el);   // пустые заглушки рекламы ниже заголовка
  }
  kill.forEach(e => e.style.setProperty('display', 'none', 'important'));
  return 'section: убрано блоков ' + kill.length;
}
"""
JS_SQUEEZE = r"""
(opt) => {
  const vis = el => { const r = el.getBoundingClientRect(); return r.width > 50 && r.height > 10; };
  let h1 = [...document.querySelectorAll('h1')].filter(vis)[0];
  if (!h1) h1 = [...document.querySelectorAll('[class*=title], [class*=headline]')].filter(vis).sort((a, b) => parseFloat(getComputedStyle(b).fontSize) - parseFloat(getComputedStyle(a).fontSize))[0];
  if (!h1) return 'squeeze: нет заголовка';
  const Y = el => { const r = el.getBoundingClientRect(); return [r.top + scrollY, r.bottom + scrollY, r.height]; };
  const top = Y(h1)[1];
  let ni = 0, ng = 0;
  if (opt.noimg) {   // фото и тизеры: от картинки поднимаемся до блока с короткой подписью (≤ 250 знаков, ≤ 1 абзаца), статью не задеваем
    for (const im of document.querySelectorAll('img, picture, video, figure')) {
      const [t, , h] = Y(im); if (h < 80 || t < top - 5) continue;
      let blk = im;
      for (let a = im.parentElement; a && a !== document.body; a = a.parentElement) {
        if (a.contains(h1) || a.querySelectorAll('p').length > 1 || (a.innerText || '').trim().length > 250) break;
        blk = a;
      }
      blk.style.setProperty('display', 'none', 'important'); ni++;
    }
  }
  if (opt.squeeze) {   // блок комментариев читателей (buh.ru: грубый комментарий попадал в кадр) — кроме контейнера со статьёй
    const lead = [...document.querySelectorAll('p')].find(p => Y(p)[0] > top && Y(p)[2] > 0 && (p.innerText || '').trim().length > 60);
    for (const el of document.querySelectorAll('[id*=comment i], [class*=comment i]'))
      if (!el.contains(h1) && !(lead && el.contains(lead)) && Y(el)[0] >= top && Y(el)[2] > 0) { el.style.setProperty('display', 'none', 'important'); ng++; }
  }
  if (opt.squeeze) {   // пустое место ниже заголовка: спрятанная реклама (visibility: hidden) или блок без текста и видимых картинок выше 60 px
    const empty = el => getComputedStyle(el).visibility === 'hidden' ||
      (!(el.innerText || '').trim() && ![...el.querySelectorAll('img, svg, video, picture, canvas')].some(vis));
    for (const el of document.querySelectorAll('body *')) {
      const [t, , h] = Y(el); if (h <= 60 || t < top || el.contains(h1) || !empty(el)) continue;
      el.style.setProperty('display', 'none', 'important'); ng++;
    }
  }
  return 'squeeze: картинок ' + ni + ', пустых блоков ' + ng;
}
"""
JS_SET = r"""(tr) => { tr.forEach((t, i) => { if (t !== null && window.__tn[i]) window.__tn[i].nodeValue = t; }); return true; }"""
JS_DUMP = r"""() => [...document.querySelectorAll('h1, article p, main p, p, li')].filter(e => e.innerText && e.innerText.trim().length > 20)
  .slice(0, 60).map(e => e.innerText.trim())"""
_TR = {}


def tr_ru(text):
    """Перевод на русский (как «перевести страницу» в браузере у Артемьева; владелец 11.12: «делай русским, если он даже англ»)."""
    core = text.strip()
    if not core: return text
    if core in _TR: return text.replace(core, _TR[core])
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=ru&dt=t"
    for a in range(3):
        try:
            data = urllib.parse.urlencode({"q": core}).encode()
            r = json.loads(urllib.request.urlopen(urllib.request.Request(url, data=data, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())
            _TR[core] = "".join(x[0] for x in r[0] if x and x[0]); break
        except Exception as e:
            time.sleep(1 + a); last = e
    else:
        print("перевод не удался:", core[:60], last); return text
    lead = text[:len(text) - len(text.lstrip())]; tail = text[len(text.rstrip()):]
    return lead + _TR[core] + tail


def tr_batch(texts):
    """Пачками до ~3500 знаков через перевод строк (одна строка = один фрагмент); не сошлось число строк — по одному."""
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=ru&dt=t"
    cores = [t.strip().replace("\n", " ") for t in texts]; res = [None] * len(texts); i = 0
    while i < len(cores):
        j, n = i, 0
        while j < len(cores) and n + len(cores[j]) < 3500: n += len(cores[j]) + 1; j += 1
        j = max(j, i + 1); chunk = cores[i:j]
        try:
            data = urllib.parse.urlencode({"q": "\n".join(chunk)}).encode()
            r = json.loads(urllib.request.urlopen(urllib.request.Request(url, data=data, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())
            lines = "".join(x[0] for x in r[0] if x and x[0]).split("\n")
            if len(lines) != len(chunk): raise ValueError(f"строк {len(lines)} ≠ {len(chunk)}")
            for k, ln in enumerate(lines): res[i + k] = ln.strip()
        except Exception as e:
            print("пачка по одному:", e)
            for k in range(i, j): res[k] = tr_ru(cores[k]).strip()
        i = j; time.sleep(0.2)
    out = []
    for t, tr in zip(texts, res):
        lead = t[:len(t) - len(t.lstrip())]; tail = t[len(t.rstrip()):]
        out.append(lead + (tr or t.strip()) + tail)
    return out


def translate_page(page):
    texts = page.evaluate(JS_TEXTS)
    out = tr_batch(texts)
    page.evaluate(JS_SET, out)
    page.wait_for_timeout(500)
    return len(texts)


def shoot(page, item, out_dir):
    page.goto(item["url"], wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3500)
    page.evaluate(JS_PREP); page.wait_for_timeout(800); page.evaluate(JS_PREP)
    if item.get("section"): print(item["id"], page.evaluate(JS_SECTION, item["section"])); page.wait_for_timeout(500)
    sq = {"noimg": bool(item.get("noimg")), "squeeze": bool(item.get("squeeze"))}
    if sq["noimg"] or sq["squeeze"]: print(item["id"], page.evaluate(JS_SQUEEZE, sq)); page.wait_for_timeout(500)
    if item.get("translate") == "ru": print(item["id"], "переведено фрагментов:", translate_page(page))
    arg = {"phrases": item.get("highlight", []), "full": bool(item.get("full"))}
    m = page.evaluate(JS_MEASURE, arg)
    if not m["h1"]: raise RuntimeError("не нашёл заголовок")
    ends = [m["h1"]["y"] + m["h1"]["h"]] + [p["y"] + p["h"] for p in (m.get("paras") or [])]
    ends += [r["y"] + r["h"] + 200 for r in (m.get("marks") or [])]   # правка 13.12: абзацы не нашлись («Эксперт») — кадр обрывался под заголовком, маркеры не попадали
    H = int(min(max(ends) + 160, 12000 if item.get("full") else 8000))
    page.set_viewport_size({"width": VIEW["width"], "height": max(VIEW["height"], H)})
    page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(600); page.evaluate(JS_PREP)
    if sq["noimg"] or sq["squeeze"]: page.evaluate(JS_SQUEEZE, sq)   # после смены размера окна могли догрузиться картинки/реклама
    m = page.evaluate(JS_MEASURE, arg)           # пересчёт после смены размера окна
    png = os.path.join(out_dir, item["id"] + ".png")
    page.screenshot(path=png, clip={"x": 0, "y": 0, "width": VIEW["width"], "height": H})
    sc = lambda r: None if r is None else {k: (v * SCALE if isinstance(v, (int, float)) else v) for k, v in r.items()}
    meta = {"url": item["url"], "title": m["h1_text"], "h1": sc(m["h1"]), "lede": sc(m["lede"]), "logo": sc(m["logo"]),
            "date": sc(m.get("date")), "date_text": m.get("date_text"), "paras": [sc(r) for r in (m.get("paras") or [])],
            "marks": [sc(r) for r in m["marks"]], "scale": SCALE, "height_css": H,
            "translated": item.get("translate") == "ru", "texts": page.evaluate(JS_DUMP)}
    json.dump(meta, open(os.path.join(out_dir, item["id"] + ".json"), "w"), ensure_ascii=False, indent=1)
    found = sorted({r["phrase"] for r in m["marks"]}); miss = [p for p in item.get("highlight", []) if p not in found]
    print(f"::notice::{item['id']}: «{(m['h1_text'] or '')[:80]}» дата: {m.get('date_text')}, абзацев: {len(m.get('paras') or [])}, маркер: {len(m['marks'])} строк" + (f", НЕ найдено: {miss}" if miss else ""))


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
