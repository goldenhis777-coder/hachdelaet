"""Пакет для финальной приёмки ролика командой агентов (продюсер по удержанию, моушн-дизайнер, звукорежиссёр).
Из готового final.mp4 + таймлайна эпизода делает папку, которую агенты смотрят без «ушей»:
  sheets/sheet_NN.jpg  — раскадровка: кадр каждые 2 с, 6×5 на лист, таймкод на каждом кадре (время готового видео);
  shots.tsv            — список кусков: таймкод, длительность, тип кадра, переход, текст голоса;
  static.tsv           — места, где картинка почти не меняется дольше 4 с;
  audio.tsv            — громкость по секундам: общий микс (LUFS кратковременная), голос, музыка; места, где музыка близко к голосу;
  transcript.txt       — текст голоса с таймкодами готового видео.
    python3 pipeline/mk/review_pack.py episodes/<ep> <render_dir> <out_dir> [--speed 1.1]
"""
import json, os, subprocess, sys
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(__file__))
import lazy_ep as L
import trans as TR


def tc(t): return f"{int(t // 60)}:{t % 60:04.1f}"


def main():
    ep, rd, od = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
    speed = float(sys.argv[sys.argv.index("--speed") + 1]) if "--speed" in sys.argv else 1.1
    os.makedirs(os.path.join(od, "sheets"), exist_ok=True)
    mp4 = os.path.join(rd, "final.mp4")
    out, beats, res = L.timeline(ep); styles = TR.pick(out)
    # куски
    with open(os.path.join(od, "shots.tsv"), "w") as f:
        f.write("таймкод\tдлит_с\tтип\tпереход\tтекст\n")
        for k, p in enumerate(out):
            kind = p["kind"] if p["v0"] is not None else p["spec"]["kind"]
            sp = p["spec"]; det = "anim:" + sp["anim"] if sp.get("anim") else ("seq" if sp.get("seq") else (sp.get("video") or sp.get("id") or sp.get("type") or ""))
            txt = beats[p["i"]]["voice"][:160] if p["v0"] is not None else ""
            f.write(f"{tc(p['t0'] / speed)}\t{p['dur'] / speed:.1f}\t{kind}:{det}\t{styles[k]}\t{txt}\n")
    with open(os.path.join(od, "transcript.txt"), "w") as f:
        for p in out:
            if p["v0"] is None: continue
            f.write(f"[{tc(p['t0'] / speed)}] {beats[p['i']]['voice']}\n")
    # раскадровка: кадр каждые 2 с
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", "fps=0.5,scale=320:180", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 180, 320, 3)
    per = 30
    for s in range(0, len(fr), per):
        sheet = np.zeros((5 * 180, 6 * 320, 3), np.uint8)
        for i, im in enumerate(fr[s:s + per]):
            im = im.copy(); cv2.putText(im, tc((s + i) * 2.0), (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            sheet[(i // 6) * 180:(i // 6 + 1) * 180, (i % 6) * 320:(i % 6 + 1) * 320] = im
        cv2.imwrite(os.path.join(od, "sheets", f"sheet_{s // per:02d}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 80])
    # статичные места (по 2 к/с, маленький кадр)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", "fps=2,scale=160:90,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    g = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160).astype(np.int16)
    d = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2)); st = d < 1.2; runs = []; s0 = None
    for i, v in enumerate(np.r_[st, False]):
        if v and s0 is None: s0 = i
        if not v and s0 is not None:
            if i - s0 >= 8: runs.append((s0 / 2, i / 2))
            s0 = None
    with open(os.path.join(od, "static.tsv"), "w") as f:
        f.write("с\tпо\tдлит_с\n"); [f.write(f"{tc(a)}\t{tc(b)}\t{b - a:.1f}\n") for a, b in runs]
    # звук: микс по секундам (кратковременная громкость), голос и музыка отдельно, если есть в render_dir
    def lufs_series(path, step=1.0):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=metadata=1,ametadata=print:key=lavfi.r128.S",
                            "-f", "null", "-"], capture_output=True, text=True).stderr
        vals = []; t = None
        for line in r.splitlines():
            if "pts_time" in line: t = float(line.split("pts_time:")[1].split()[0])
            elif "lavfi.r128.S=" in line and t is not None: vals.append((t, float(line.split("=")[1])))
        out_ = {}
        for t, v in vals: out_.setdefault(int(t / step), v)
        return out_
    mix = lufs_series(mp4)
    with open(os.path.join(od, "audio.tsv"), "w") as f:
        f.write("сек\tмикс_LUFS_S\n")
        for s in sorted(mix): f.write(f"{tc(s)}\t{mix[s]:.1f}\n")
    mj = os.path.join(ep, "music.json")
    if os.path.exists(mj):
        with open(os.path.join(od, "music.txt"), "w") as f:
            for m in json.load(open(mj)):
                f.write(f"{m.get('role', '')}: {os.path.basename(m['file'])} {tc(m['t0'] / speed)}–{tc(m['t1'] / speed)} "
                        f"db {m.get('db')} duck {m.get('duck')} {m.get('note', '')}\n")
    print(f"пакет приёмки: {od} — листов {len(os.listdir(os.path.join(od, 'sheets')))}, кусков {len(out)}, статичных мест {len(runs)}")


if __name__ == "__main__":
    main()
