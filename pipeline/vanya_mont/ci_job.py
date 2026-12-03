"""HeyGen → ветка media/heygen-<tag> + задание jobs/render/<tag>.json для render.yml (сборка на GitHub).
usage: python3 pipeline/vanya_mont/ci_job.py <episode_dir> <heygen.mp4> <veo_branch>
Проверяет сдвиг звука HeyGen к озвучке (корреляция огибающих) и пишет его в montage.json (host_offset)."""
import json, os, subprocess, sys, tempfile
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.abs(np.frombuffer(raw, np.float32)); n = len(x) // 80 * 80
    e = x[:n].reshape(-1, 80).mean(1); return (e - e.mean()) / (e.std() + 1e-9)

def offset(heygen, voice):
    a, b = pcm(heygen), pcm(voice); L = min(len(a), len(b))
    best = max(range(-150, 150), key=lambda s: float(np.dot(a[max(0, s):L + min(0, s)], b[max(0, -s):L - max(0, s)])))
    return best / 100

def main():
    ep, hg, veo = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
    m = os.path.join(ep, "montage.json"); P = json.load(open(m))
    tag = P["heygen"].split("/")[2]                                    # data/media/<tag>/heygen.mp4
    off = offset(hg, P["voice"]); P["host_offset"] = round(off, 2); json.dump(P, open(m, "w"), ensure_ascii=False, indent=1)
    os.makedirs(os.path.dirname(P["heygen"]), exist_ok=True); subprocess.run(["cp", hg, P["heygen"]], check=True)
    br = f"media/heygen-{tag}"; url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["cp", hg, os.path.join(t, "heygen.mp4")], check=True)
        g = lambda *a: subprocess.run(["git", *a], cwd=t, check=True, capture_output=True)
        g("init", "-q"); g("checkout", "-q", "-b", br); g("add", "-f", "heygen.mp4")
        g("-c", "user.name=claude", "-c", "user.email=claude@local", "commit", "-qm", f"heygen {tag}"); g("remote", "add", "origin", url); g("push", "-q", "-f", "origin", br)
    media = [{"branch": br, "path": "heygen.mp4", "to": P["heygen"]}]
    have = {}
    for b in veo.split(","):                                           # несколько веток Veo через запятую — берём, где файл есть
        subprocess.run(["git", "fetch", "-q", "origin", b], cwd=ROOT, check=True)
        for f in subprocess.run(["git", "ls-tree", "-r", "--name-only", "FETCH_HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.split():
            have.setdefault(os.path.basename(f), (b, f))
    for s in P["segs"]:
        if s.get("clip"):
            b, f = have[os.path.basename(s["clip"])]
            media.append({"branch": b, "path": f, "to": s["clip"]})
    job = {"montage": m, "out": f"dyadya_{tag}.mp4", "media": media}
    os.makedirs(os.path.join(ROOT, "jobs/render"), exist_ok=True)
    json.dump(job, open(os.path.join(ROOT, "jobs/render", tag + ".json"), "w"), ensure_ascii=False, indent=1)
    print(f"{tag}: сдвиг HeyGen {off:+.2f} с, ветка {br}, задание jobs/render/{tag}.json")

if __name__ == "__main__":
    main()
