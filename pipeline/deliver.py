"""Send finished work (video, cover, description, any files) to the owner's Telegram bot.

    python3 pipeline/deliver.py --title "vasya.dengi №9 — Эффект приманки" \\
        --video out.mp4 --cover cover.jpg --desc description.md [--file extra.jpg ...] [--note "text"] [--slug vasya09]

How it works: the files are committed (git plumbing, your working tree and current branch are NOT touched) on top of
origin/main and pushed to a fresh branch outbox/<slug>-<timestamp>. The GitHub Actions workflow telegram.yml sends them
to the chats in config/telegram.json and deletes the branch. The bot token lives only in the repo secret TELEGRAM_BOT_TOKEN.
Check delivery:  gh run list --workflow telegram.yml -L 3
"""
import argparse, datetime, html, json, os, re, shutil, subprocess, sys, tempfile

ROOT = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=os.path.dirname(os.path.abspath(__file__)), text=True).strip()
LIMIT = 48 * 1024 * 1024                                     # Telegram bot upload limit is 50 MB

def git(*a, env=None, inp=None):
    return subprocess.run(["git", *a], cwd=ROOT, env=env, input=inp, capture_output=True, text=True, check=True).stdout.strip()

def probe(path):
    try:
        out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                                       "-of", "json", path], text=True)
        j = json.loads(out); st = j["streams"][0]
        return dict(width=st["width"], height=st["height"], duration=int(round(float(j["format"]["duration"]))))
    except Exception: return {}

def fit_video(path, tmp):
    if os.path.getsize(path) <= LIMIT: return path
    dur = probe(path).get("duration") or 60; kbps = int(LIMIT * 8 / 1024 / dur * .9) - 192
    out = os.path.join(tmp, os.path.basename(path))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-c:v", "libx264", "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
    print(f"video re-encoded to fit Telegram: {os.path.getsize(path) >> 20} MB -> {os.path.getsize(out) >> 20} MB")
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--title", required=True); ap.add_argument("--video"); ap.add_argument("--cover", action="append", default=[])
    ap.add_argument("--desc"); ap.add_argument("--file", action="append", default=[]); ap.add_argument("--note"); ap.add_argument("--slug")
    ap.add_argument("--to", action="append", type=int, default=[], help="send only to these chat ids (default: config/telegram.json)")
    a = ap.parse_args()
    slug = a.slug or re.sub(r"[^a-z0-9]+", "-", os.path.splitext(os.path.basename(a.video or (a.file or a.cover or ["delivery"])[0]))[0].lower()).strip("-")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S"); did = f"{slug}-{stamp}"; branch = f"outbox/{did}"
    tmp = tempfile.mkdtemp(); items = [{"type": "text", "html": f"{'🎬' if a.video else '📦'} <b>{html.escape(a.title, quote=False)}</b>"}]
    files = []
    if a.note: items.append({"type": "text", "text": a.note})
    if a.video:
        from clean_meta import clean
        v = clean(fit_video(a.video, tmp)); files.append(v); items.append({"type": "video", "file": os.path.basename(v), "caption": a.title, **probe(v)})
    for c in a.cover: files.append(c); items.append({"type": "document", "file": os.path.basename(c), "caption": "Обложка / превью"})
    for f in a.file: files.append(f); items.append({"type": "document", "file": os.path.basename(f)})
    if a.desc: files.append(a.desc); items.append({"type": "text", "file": os.path.basename(a.desc), "format": "md"})
    names = [os.path.basename(f) for f in files]
    if len(set(names)) != len(names): sys.exit("two files have the same name — rename one")
    mf = os.path.join(tmp, "manifest.json"); json.dump({"title": a.title, "items": items, **({"chats": a.to} if a.to else {})}, open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    git("fetch", "-q", "origin", "main"); base = git("rev-parse", "FETCH_HEAD^{commit}")
    env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))
    git("read-tree", base, env=env)
    for f in files + [mf]:
        sha = git("hash-object", "-w", os.path.abspath(f))
        git("update-index", "--add", "--cacheinfo", f"100644,{sha},outbox/{did}/{os.path.basename(f)}", env=env)
    tree = git("write-tree", env=env)
    commit = git("commit-tree", tree, "-p", base, "-m", f"outbox: {a.title}")
    git("push", "-q", "origin", f"{commit}:refs/heads/{branch}")
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"pushed {branch} ({len(files)} file(s)); Telegram delivery starts in ~1 min. Check: gh run list --workflow telegram.yml -L 3")

if __name__ == "__main__":
    main()
