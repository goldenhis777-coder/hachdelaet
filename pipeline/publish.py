"""Publish a finished video to the social platforms connected in Upload-Post (Instagram, Facebook, Threads, YouTube …).

    python3 pipeline/publish.py --title "Истории денег №11 — Лисон и Barings" \\
        --video out.mp4 --cover cover.jpg --desc episodes/story18/description.md [--slug istorii11] [--dry-run]

What it does (in this session — no network access to Upload-Post is needed here):
  1. Reads description.md and builds the text for every platform:
     YouTube Shorts title + description (+ #Shorts), Instagram Reels caption + cover, Facebook Reels caption,
     Threads post (short caption, ≤ 500 chars), pinned comment → first comment.
  2. Re-encodes the video if it is larger than 95 MB (GitHub's 100 MB file limit), keeping high quality.
  3. Pushes video + cover + manifest.json to a temporary branch publish/<slug>-<time> (working tree untouched).
The workflow .github/workflows/publish.yml then uploads it via the Upload-Post API (key = repo secret UPLOAD_POST_API_KEY),
polls the status and reports per-platform results with links to the owner's Telegram bot.
Check: gh run list --workflow publish.yml -L 3
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys, tempfile

ROOT = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=os.path.dirname(os.path.abspath(__file__)), text=True).strip()
LIMIT = 95 * 1024 * 1024
CFG = json.load(open(os.path.join(ROOT, "config", "upload_post.json"), encoding="utf-8"))


def git(*a, env=None):
    return subprocess.run(["git", *a], cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout.strip()


def field(md, label):
    m = re.search(r"\*\*" + re.escape(label) + r"[^*]*:\*\*\s*(.+)", md)
    return m.group(1).strip() if m else ""


def block(md, start, stops):
    i = md.find(start)
    if i < 0: return ""
    rest = md[i + len(start):]
    end = min([rest.find(s) for s in stops if rest.find(s) >= 0] or [len(rest)])
    return rest[:end].strip()


def parse_description(path):
    md = open(path, encoding="utf-8").read()
    title = field(md, "Заголовок")
    desc = block(md, "**Описание:**", ["**Закреплённый комментарий", "**Короткая подпись", "**Обложка", "## Факты"])
    pinned = field(md, "Закреплённый комментарий")
    short = field(md, "Короткая подпись")
    if not title or not desc: sys.exit(f"{path}: не нашёл «Заголовок» или «Описание» — формат description.md как в episodes/story09")
    return title, desc, pinned, short


def clip(s, n):
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def captions(title, desc, pinned, short):
    tags = re.findall(r"#\w+", desc)
    ig = desc
    if len(tags) > 30:  # Instagram: max 30 hashtags
        for t in tags[30:]: ig = ig.replace(" " + t, "").replace(t, "")
    th = short or (desc.split("\n\n")[0] + " " + " ".join(tags[:3]))
    yt_desc = desc if "#shorts" in desc.lower() else desc + "\n\n#Shorts"
    return {
        "title": clip(title, 100),
        "youtube_title": clip(title, 100),
        "youtube_description": clip(yt_desc, 4900),
        "instagram_title": clip(ig, 2150),
        "facebook_title": clip(title, 250),
        "facebook_description": clip(desc, 5000),
        "description": clip(desc, 4900),
        "threads_title": clip(th, 500),
        **({"first_comment": clip(pinned, 2000)} if pinned else {}),
    }


def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,codec_type",
                                   "-of", "json", path], text=True)
    j = json.loads(out); v = [s for s in j["streams"] if s.get("codec_type") == "video"][0]
    return float(j["format"]["duration"]), v["width"], v["height"]


def fit(path, tmp):
    if os.path.getsize(path) <= LIMIT: return path
    dur = probe(path)[0]
    kbps = int(LIMIT * 8 / 1000 / dur * .93) - 256
    out = os.path.join(tmp, "video.mp4"); log = os.path.join(tmp, "x264")
    common = ["-c:v", "libx264", "-preset", "slow", "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.6)}k", "-bufsize", f"{kbps * 4}k",
              "-pix_fmt", "yuv420p", "-profile:v", "high", "-passlogfile", log]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, *common, "-pass", "1", "-an", "-f", "mp4", os.devnull], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, *common, "-pass", "2", "-c:a", "copy", "-movflags", "+faststart", out], check=True)
    print(f"video re-encoded for upload: {os.path.getsize(path) >> 20} MB -> {os.path.getsize(out) >> 20} MB ({kbps} kbps)")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--title", required=True, help="label for logs/Telegram report, e.g. «Истории денег №11 — …»")
    ap.add_argument("--video", required=True); ap.add_argument("--cover"); ap.add_argument("--desc")
    ap.add_argument("--platforms", help="comma list; default from config/upload_post.json")
    ap.add_argument("--schedule", help="ISO datetime to schedule instead of publishing now (e.g. 2026-10-29T18:00:00)")
    ap.add_argument("--profile", help="профиль Upload-Post (например spam1); по умолчанию из config/upload_post.json")
    ap.add_argument("--no-caption", action="store_true", help="без подписи (description.md не нужен)")
    ap.add_argument("--slug"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.no_caption:
        title, desc, pinned, short = " ", " ", "", ""
    elif not a.desc: sys.exit("нужен --desc или --no-caption")
    else: title, desc, pinned, short = parse_description(a.desc)
    dur, w, h = probe(a.video)
    if h <= w: print("warning: video is not vertical — YouTube will not treat it as a Short")
    if dur > 180: print("warning: longer than 3 min — YouTube Shorts limit is 3 min, Instagram Reels limit 15 min")
    platforms = [p.strip() for p in (a.platforms or ",".join(CFG["platforms"])).split(",") if p.strip()]
    fields = captions(title, desc, pinned, short)
    slug = a.slug or re.sub(r"[^a-z0-9]+", "-", os.path.splitext(os.path.basename(a.video))[0].lower()).strip("-")
    did = f"{slug}-{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    manifest = {"id": did, "title": a.title, "platforms": platforms, "fields": fields, "video": "video.mp4",
                **({"cover": "cover.jpg"} if a.cover else {}), **({"scheduled_date": a.schedule} if a.schedule else {}),
                "duration": round(dur, 1), **({"profile": a.profile} if a.profile else {})}
    if a.dry_run:
        print(json.dumps(manifest, ensure_ascii=False, indent=1)); return
    tmp = tempfile.mkdtemp()
    from clean_meta import clean
    files = {"video.mp4": clean(fit(a.video, tmp))}
    if a.cover:
        cov = os.path.join(tmp, "cover.jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.cover, "-q:v", "2", cov], check=True)  # JPEG (Instagram needs JPEG ≤ 8 MB)
        files["cover.jpg"] = cov
    mf = os.path.join(tmp, "manifest.json"); json.dump(manifest, open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    files["manifest.json"] = mf
    git("fetch", "-q", "origin", "main"); base = git("rev-parse", "FETCH_HEAD^{commit}")
    env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))
    git("read-tree", base, env=env)
    for name, path in files.items():
        sha = git("hash-object", "-w", os.path.abspath(path))
        git("update-index", "--add", "--cacheinfo", f"100644,{sha},publish/{did}/{name}", env=env)
    tree = git("write-tree", env=env)
    commit = git("commit-tree", tree, "-p", base, "-m", f"publish: {a.title}")
    git("push", "-q", "origin", f"{commit}:refs/heads/publish/{did}")
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"pushed publish/{did} -> {', '.join(platforms)}. Upload starts in ~1 min; report goes to Telegram. "
          f"Check: gh run list --workflow publish.yml -L 3")


if __name__ == "__main__":
    main()
