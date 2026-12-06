"""Подбор b-roll со стоков под фразы сценария (Pexels, Pixabay, Mixkit) — для монтажа в стиле образца.

jobs/broll/<name>.json:
  {"out": "samples/broll/<name>", "per_query": 3, "max_per_item": 9, "sources": ["pexels", "pixabay", "mixkit"],
   "items": [{"id": "h01", "phrase": "фраза сценария", "queries": ["hand putting cash into envelope", "..."],
              "mixkit": ["money", "envelope"],   # необязательно: теги Mixkit (иначе — из слов запросов)
              "pick": "pexels:123456"}]}

Без "pick" — поиск: для каждой фразы собирает кандидатов (по каждому запросу — по per_query с каждого стока),
скачивает лёгкое превью, режет 3 кадра и пишет лист <out>/sheet_<id>.jpg (строка = кандидат: 3 кадра + источник,
id, длительность, размер, средняя яркость) и <out>/candidates.json. Готовые листы пропускаются (force: true — заново).
С "pick" — скачивает выбранный клип в HD (до 1920 по ширине) в <out>/clips/<id>__<источник>_<номер>.mp4
(mp4 в .gitignore — workflow выкладывает их в ветку media/broll-<run>).

Ключи — только из окружения (GitHub Secrets): PEXELS_API_KEY, PIXABAY_API_KEY. Без ключа сток пропускается.
Лицензии: Pexels и Pixabay — бесплатно для коммерции без указания автора; Mixkit — только клипы с Free License
(клипы с Restricted License отбрасываются: их нельзя в монетизированные ролики).
"""
import glob
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(n):
    try:
        return ImageFont.truetype(FONT, n)
    except Exception:
        return ImageFont.load_default()


def get(url, headers=None, timeout=30):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def get_json(url, headers=None):
    return json.loads(get(url, headers).decode("utf-8"))


# ---------- источники ----------
def pexels(q, n):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return []
    u = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
        {"query": q, "orientation": "landscape", "per_page": n, "size": "medium"})
    out = []
    for v in get_json(u, {"Authorization": key}).get("videos", []):
        files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("width")]
        if not files:
            continue
        prev = min(files, key=lambda f: abs(f["width"] - 640))
        hd = min(files, key=lambda f: (f["width"] > 1920, abs(f["width"] - 1920)))
        out.append({"src": "pexels", "vid": str(v["id"]), "page": v.get("url"), "dur": v.get("duration"),
                    "w": v.get("width"), "h": v.get("height"), "preview": prev["link"], "hd": hd["link"],
                    "author": (v.get("user") or {}).get("name"), "license": "Pexels License"})
    return out


def pixabay(q, n):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return []
    u = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
        {"key": key, "q": q[:100], "per_page": max(3, n), "safesearch": "true"})
    out = []
    for v in get_json(u).get("hits", [])[:n]:
        vs = v.get("videos", {})
        prev = (vs.get("small") or vs.get("tiny") or {}).get("url")
        hd = (vs.get("large") if (vs.get("large") or {}).get("url") else vs.get("medium") or {}).get("url")
        big = vs.get("large") or vs.get("medium") or {}
        if not prev or not hd:
            continue
        out.append({"src": "pixabay", "vid": str(v["id"]), "page": v.get("pageURL"), "dur": v.get("duration"),
                    "w": big.get("width"), "h": big.get("height"), "preview": prev, "hd": hd,
                    "author": v.get("user"), "license": "Pixabay Content License"})
    return out


MIXKIT_CACHE = "data/ext/mixkit_licenses.json"
_mixkit_lic = json.load(open(MIXKIT_CACHE)) if os.path.exists(MIXKIT_CACHE) else {}
_STOP = {"a", "an", "the", "of", "on", "in", "into", "with", "and", "dark", "moody", "cinematic", "night", "close", "up",
         "closeup", "shot", "slow", "motion", "view", "his", "her", "at", "to", "from", "for", "by"}


def get_slow(url, tries=4):
    """Mixkit режет частые запросы (429) — пауза между запросами, при 429 ждём Retry-After или 45–90 с."""
    import time
    time.sleep(1.5)
    for k in range(tries):
        try:
            return get(url).decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            wait = int(e.headers.get("Retry-After") or 0) or 45 * (k + 1)
            print(f"::warning::mixkit {e.code} {url} — жду {wait} с")
            time.sleep(min(wait, 120))
        except Exception as e:
            print(f"::warning::mixkit {type(e).__name__} {url}")
            time.sleep(5)
    return None


def mixkit_tags(q):
    w = [x for x in re.sub(r"[^a-z0-9 ]", " ", q.lower()).split() if x not in _STOP]
    return list(dict.fromkeys(["-".join(w[:3]), "-".join(w[:2])] + ["-".join(w[i:i + 2]) for i in range(1, len(w) - 1)] + w))


def mixkit(q, n, tags=None):
    """Mixkit без API: страницы тегов /free-stock-video/<тег>/. Берём только клипы с Mixkit Stock Video Free License
    (клипы с Mixkit Restricted License — только для личного, в монетизированный ролик нельзя). Лицензии кэшируются."""
    out, seen = [], set()
    for slug in (tags or mixkit_tags(q)):
        if not slug or len(out) >= n:
            continue
        page = get_slow(f"https://mixkit.co/free-stock-video/{slug}/")
        if not page:
            continue
        for m in re.finditer(r'href="(/free-stock-video/[a-z0-9-]+-(\d+)/)"', page):
            path, vid = m.group(1), m.group(2)
            if vid in seen:
                continue
            seen.add(vid)
            info = _mixkit_lic.get(vid)
            if info is None:
                item = get_slow("https://mixkit.co" + path)
                if item is None:
                    continue
                lic = "free" if re.search(r"Stock Video Free License", item) and not re.search(r"Mixkit Restricted License", item) else "restricted"
                t = re.search(r"<title>(.*?)</title>", item, re.S)
                info = {"lic": lic, "title": html.unescape(t.group(1).split("|")[0].strip()) if t else ""}
                _mixkit_lic[vid] = info
                os.makedirs(os.path.dirname(MIXKIT_CACHE), exist_ok=True)
                json.dump(_mixkit_lic, open(MIXKIT_CACHE, "w"), ensure_ascii=False, indent=0)
            if info["lic"] != "free":
                continue
            base = f"https://assets.mixkit.co/videos/{vid}/{vid}"
            out.append({"src": "mixkit", "vid": vid, "page": "https://mixkit.co" + path, "dur": None,
                        "w": None, "h": None, "preview": base + "-360.mp4", "hd": base + "-1080.mp4",
                        "hd_alt": [base + "-720.mp4"], "author": "Mixkit", "license": "Mixkit Stock Video Free License",
                        "title": info.get("title", ""), "tag": slug})
            if len(out) >= n:
                break
    return out


SOURCES = {"pexels": pexels, "pixabay": pixabay, "mixkit": mixkit}


# ---------- превью и лист ----------
def probe_frames(path, k=3):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout.strip() or 0)
    ims = []
    for j in range(k):
        t = dur * (0.15 + 0.7 * j / max(1, k - 1))
        png = path + f".{j}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
                        "-vf", "scale=360:-2", png])
        if os.path.exists(png):
            ims.append(Image.open(png).convert("RGB"))
    return dur, ims


def green_share(im):
    """Доля «хромакейного» зелёного в кадре (зелёный фон за объектом)."""
    sm = im.resize((96, 54))
    px = list(sm.getdata())
    g = sum(1 for r, gg, b in px if gg > 120 and gg > 1.35 * r and gg > 1.35 * b)
    return g / len(px)


def sheet(item, cands, out_path):
    W, H = 360, 203
    rows = max(1, len(cands))
    img = Image.new("RGB", (3 * (W + 6) + 6, 40 + rows * (H + 34)), (18, 18, 18))
    d = ImageDraw.Draw(img)
    d.text((8, 8), f"{item['id']}: {item.get('phrase', '')[:110]}", fill=(255, 220, 90), font=font(18))
    for r, c in enumerate(cands):
        y = 40 + r * (H + 34)
        for j, im in enumerate(c.get("_frames", [])[:3]):
            im = im.resize((W, int(im.height * W / im.width)))
            img.paste(im.crop((0, 0, W, min(H, im.height))), (6 + j * (W + 6), y))
        lab = (f"{r + 1}. {c['src']}:{c['vid']}  {c.get('dur') or '?'} с  {c.get('w') or '?'}×{c.get('h') or '?'}  "
               f"яркость {c.get('bright', 0):.0f}  · «{c['q']}»")
        d.text((8, y + H + 6), lab[:150], fill=(220, 220, 220), font=font(15))
    img.save(out_path, quality=84)


def search(job, out):
    per_q = job.get("per_query", 3)
    max_i = job.get("max_per_item", 9)
    allc = json.load(open(f"{out}/candidates.json")) if os.path.exists(f"{out}/candidates.json") else {}
    srcs = job.get("sources", ["pexels", "pixabay", "mixkit"])
    for item in job["items"]:
        sp = f"{out}/sheet_{item['id']}.jpg"
        if os.path.exists(sp) and not job.get("force"):
            continue
        cands, seen = [], set()
        for q in item["queries"]:
            for s in srcs:
                if s == "mixkit" and item.get("mixkit") and q != item["queries"][0]:
                    continue  # свои теги Mixkit задаются один раз на фразу
                try:
                    res = mixkit(q, per_q * 2, item.get("mixkit")) if s == "mixkit" else SOURCES[s](q, per_q)
                except Exception as e:
                    print(f"::warning::{s} «{q}»: {type(e).__name__} {e}")
                    res = []
                for c in res:
                    k = f"{c['src']}:{c['vid']}"
                    if k in seen:
                        continue
                    seen.add(k)
                    c["q"] = q
                    cands.append(c)
        cands = cands[:max_i]
        with tempfile.TemporaryDirectory() as td:
            for c in cands:
                p = f"{td}/{c['src']}_{c['vid']}.mp4"
                try:
                    for u in [c["preview"]] + c.get("hd_alt", []):
                        try:
                            open(p, "wb").write(get(u, timeout=60))
                            break
                        except Exception:
                            continue
                    dur, ims = probe_frames(p)
                    c["dur"] = c.get("dur") or round(dur, 1)
                    c["_frames"] = ims
                    c["bright"] = sum(sum(im.convert("L").getdata()) / (im.width * im.height) for im in ims) / max(1, len(ims))
                except Exception as e:
                    print(f"::warning::превью {c['src']}:{c['vid']}: {type(e).__name__}")
                    c["_frames"] = []
            # правило владельца 06.12.2026: футажи на зелёном фоне (хромакей) не берём вообще
            for c in cands:
                if c["_frames"] and max(green_share(im) for im in c["_frames"]) > 0.25:
                    print(f"::notice::{item['id']}: {c['src']}:{c['vid']} — зелёный фон, выкинут")
                    c["_frames"] = []
            cands = [c for c in cands if c["_frames"]]
            sheet(item, cands, sp)
        allc[item["id"]] = [{k: v for k, v in c.items() if not k.startswith("_")} for c in cands]
        print(f"::notice::{item['id']}: {len(cands)} кандидатов → {sp}")
        json.dump(allc, open(f"{out}/candidates.json", "w"), ensure_ascii=False, indent=1)


def pick(job, out):
    allc = json.load(open(f"{out}/candidates.json")) if os.path.exists(f"{out}/candidates.json") else {}
    os.makedirs(f"{out}/clips", exist_ok=True)
    picked = json.load(open(f"{out}/picked.json")) if os.path.exists(f"{out}/picked.json") else {}
    for item in job["items"]:
        for key in ([item["pick"]] if isinstance(item.get("pick"), str) else item.get("pick") or []):
            src, vid = key.split(":")
            c = next((c for c in allc.get(item["id"], []) if c["src"] == src and c["vid"] == vid), None)
            if not c:
                print(f"::warning::{item['id']}: {key} нет среди кандидатов")
                continue
            dst = f"{out}/clips/{item['id']}__{src}_{vid}.mp4"
            if os.path.exists(dst):
                continue
            for u in [c["hd"]] + c.get("hd_alt", []):
                try:
                    open(dst, "wb").write(get(u, timeout=180))
                    break
                except Exception as e:
                    print("miss", u, type(e).__name__)
            if os.path.exists(dst):
                # облегчить: первые 15 с, до 1920 по ширине, без звука — иначе GitHub не примет файлы >100 МБ
                tmp = dst + ".tmp.mp4"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", dst, "-t", "15", "-vf", "scale='min(1920,iw)':-2",
                                "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-an", tmp])
                if os.path.exists(tmp) and os.path.getsize(tmp) > 10000:
                    os.replace(tmp, dst)
                picked.setdefault(item["id"], {})[key] = {**c, "file": os.path.basename(dst)}
                print(f"::notice::{dst} ({os.path.getsize(dst) // 1024} КБ)")
    json.dump(picked, open(f"{out}/picked.json", "w"), ensure_ascii=False, indent=1)


def main(paths):
    for jf in paths:
        job = json.load(open(jf))
        out = job.get("out") or f"samples/broll/{os.path.splitext(os.path.basename(jf))[0]}"
        os.makedirs(out, exist_ok=True)
        if any(i.get("pick") for i in job["items"]):
            pick(job, out)
        search(job, out)


if __name__ == "__main__":
    main(sys.argv[1:] or sorted(glob.glob("jobs/broll/*.json")))
