#!/usr/bin/env python3
"""Скачать большое видео по ссылке (прямой mp4 или страница HeyGen Share), разрезать (без пережатия) на куски < 95 МБ для ветки.

    python3 pipeline/fetch_media.py jobs/bigvideo/<name>.json
job: {"url": "...", "out": "media/<name>.mp4"[, "reencode": true, "crf": 16, "height": 1080]} — по умолчанию оригинал без пережатия
Ссылки — только те, что дал владелец; ключей не нужно.
"""
import json, os, re, subprocess, sys, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60)


def find_video(url):
    if re.search(r"\.(mp4|mov|webm)(\?|$)", url):
        return url
    try:
        html = get(url).read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 — страница app.heygen.com может требовать вход: идём в API по id
        print("страница не открылась:", e); html = ""
    m = re.search(r'<meta[^>]+property="og:video(?::url|:secure_url)?"[^>]+content="([^"]+)"', html)
    if m:
        return m.group(1).replace("&amp;", "&")
    cands = re.findall(r'https?:[^"\'\s<>]+?\.mp4[^"\'\s<>]*', html.replace("\\u002F", "/").replace("\\/", "/"))
    if cands:
        return max(cands, key=len).replace("&amp;", "&")
    # HeyGen share: id из ссылки → публичный API
    vid = re.search(r"/(?:share|videos)/(?:[^/?#]*-)?([0-9a-f]{20,})", url)   # /share/<id> и /videos/<имя>-<id>
    if vid:
        for api in (f"https://api2.heygen.com/v1/video.share.get?id={vid.group(1)}",
                    f"https://api2.heygen.com/v1/pacific/collaboration/video.details?item_id={vid.group(1)}"):
            try:
                txt = get(api).read().decode("utf-8", "replace").replace("\\/", "/")
                c = re.findall(r'https?:[^"\s]+?\.mp4[^"\s]*', txt)
                if c:
                    return max(c, key=len)
                print("API без mp4:", api, txt[:300])
            except Exception as e:  # noqa: BLE001
                print("API не ответил:", api, e)
    print("Страница без ссылки на видео; начало HTML:\n", html[:1500])
    sys.exit(1)


def main(jf):
    job = json.load(open(jf))
    out = job["out"]
    if os.path.exists(out + ".done"):
        print("skip", out)
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    src = find_video(job["url"])
    print("видео:", src[:120])
    subprocess.run(["curl", "-L", "--fail", "--retry", "3", "-A", UA["User-Agent"], "-o", "/tmp/src.mp4", src], check=True)
    subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=width,height,r_frame_rate,codec_name",
                    "-of", "compact", "/tmp/src.mp4"], check=True)
    if job.get("reencode"):  # по умолчанию — НЕ пережимаем: оригинал байт в байт, без потери качества
        h = job.get("height", 1080)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/src.mp4", "-vf", f"scale=-2:'min({h},ih)'",
                        "-c:v", "libx264", "-preset", "slow", "-crf", str(job.get("crf", 16)), "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    else:
        os.replace("/tmp/src.mp4", out)
    print("файл:", os.path.getsize(out) // 2**20, "МБ")
    subprocess.run(["split", "-b", "95m", "-d", "-a", "2", out, out + ".part"], check=True)
    os.remove(out)
    open(out + ".done", "w").write(src)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
