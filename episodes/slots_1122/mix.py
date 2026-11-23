"""Сведение озвучки слотов с записью OBS.

python3 episodes/slots_1122/mix.py --video 1122.mov --out final.mp4 [--placeholder]

- Реплики: audio/lines/NN_A/voice.mp3 (их делает workflow tts из dialogue.txt + voice.json).
- Каждая реплика ставится на своё время из cues.json; если предыдущая ещё звучит — сдвигается следом (+0.2 с).
- Звук слота приглушается целиком и ещё сильнее — под голосом (sidechain).
- Субтитры: текст реплик без тегов [..], кусками до 7 слов, вшиты внизу кадра.
- Если голос длиннее видео — последний кадр продлевается.
--placeholder: вместо голоса — тон нужной примерной длины (проверить тайминг до озвучки).
"""
import argparse, json, os, re, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode().strip())


def clean(t):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", t)).strip()


def ts(s):
    h, s = divmod(s, 3600); m, s = divmod(s, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def chunks(text, n=7):
    w = text.split(); out, cur = [], []
    for x in w:
        cur.append(x)
        if len(cur) >= n or re.search(r"[.!?…]$", x) and len(cur) >= 3:
            out.append(" ".join(cur)); cur = []
    if cur:
        if out and len(cur) < 3: out[-1] += " " + " ".join(cur)
        else: out.append(" ".join(cur))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--placeholder", action="store_true"); ap.add_argument("--game-vol", type=float, default=0.55)
    ap.add_argument("--clean", action="store_true", help="без обработки «под гарнитуру»")
    ap.add_argument("--sfx", help="звук слота из pipeline/slot_sfx.py вместо звука записи (если запись без звука)")
    a = ap.parse_args()
    lines = [l[2:].strip() for l in open(os.path.join(HERE, "dialogue.txt"), encoding="utf-8") if l.startswith("A:")]
    cues = json.load(open(os.path.join(HERE, "cues.json")))
    starts, cuts = cues["starts"], cues.get("cuts", {})
    assert len(lines) == len(starts), (len(lines), len(starts))
    tmp = tempfile.mkdtemp(prefix="slots_mix_")
    clips = []
    for i, t in enumerate(lines):
        if a.placeholder:
            d = max(1.2, len(clean(t).split()) / 2.6)
            p = os.path.join(tmp, f"{i:02d}.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=440:duration={d:.2f}", "-af", "volume=0.2", p], check=True)
        else:
            p = os.path.join(HERE, "audio", "lines", f"{i:02d}_A", "voice.mp3")
            if not os.path.exists(p): raise SystemExit(f"нет озвучки реплики {i}: {p}")
            if str(i) in cuts:                      # вырезать паузы внутри реплики: [[с, по], ...] в секундах
                expr = "*".join(f"not(between(t,{x},{y}))" for x, y in cuts[str(i)])
                q = os.path.join(tmp, f"{i:02d}_cut.wav")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-af", f"aselect='{expr}',asetpts=N/SR/TB", q], check=True)
                p = q
        clips.append(p)
    vdur = dur(a.video)
    place, prev_end = [], 0.0
    for i, (p, s) in enumerate(zip(clips, starts)):
        d = dur(p); st = max(s, prev_end + 0.2)
        if st - s > 1.5: print(f"реплика {i}: сдвинута на {st - s:.1f} с (предыдущая длинная)")
        place.append((st, d)); prev_end = st + d
    total = max(vdur, prev_end + 1.2)
    # субтитры
    ass = os.path.join(tmp, "subs.ass")
    with open(ass, "w", encoding="utf-8") as f:
        f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n\n[V4+ Styles]\n"
                "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
                "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
                "Style: Sub,Inter,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,4,2,2,120,120,150,1\n\n"
                "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
        for i, (t, (st, d)) in enumerate(zip(lines, place)):
            rj = os.path.join(HERE, "audio", "lines", f"{i:02d}_A", "result.json")
            words = None
            if not a.placeholder and os.path.exists(rj):      # точные тайминги слов из озвучки (с учётом вырезанных пауз)
                cut = cuts.get(str(i), [])
                def shift(x):
                    return x - sum(min(max(x - p, 0), q - p) for p, q in cut)
                words = [(w["word"], shift(w["start"]), shift(w["end"])) for w in json.load(open(rj, encoding="utf-8"))["words"]
                         if not re.fullmatch(r"\[[^\]]*\]", w["word"])]
            if not words:
                parts = chunks(clean(t)); tot = sum(len(x) for x in parts); c = st
                for x in parts:
                    e = c + d * len(x) / tot
                    f.write(f"Dialogue: 0,{ts(c)},{ts(e)},Sub,,0,0,0,,{x}\n"); c = e
                continue
            k = 0
            for x in chunks(" ".join(w[0] for w in words)):
                n = len(x.split()); grp = words[k:k + n]; k += n
                nxt = words[k][1] if k < len(words) else grp[-1][2] + 0.3
                f.write(f"Dialogue: 0,{ts(st + grp[0][1])},{ts(st + max(grp[-1][2] + 0.15, nxt))},Sub,,0,0,0,,{x}\n")
    # звук: голос из реплик + приглушённый слот
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", a.video]
    for p in clips: cmd += ["-i", p]
    has_audio = bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", a.video],
                                    capture_output=True, text=True).stdout.strip())
    if a.sfx: cmd += ["-i", a.sfx]; game_in = f"[{len(clips) + 1}:a]"
    elif has_audio: game_in = "[0:a]"
    else: cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]; game_in = f"[{len(clips) + 1}:a]"
    n = len(clips); fc = []
    for i, (st, d) in enumerate(place):
        ms = int(st * 1000)
        fc.append(f"[{i + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[v{i}]")
    if a.clean:
        fc.append("".join(f"[v{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,apad=whole_dur={total:.2f},volume=1.6,asplit=2[voice][sc]")
    else:   # «гарнитура стримера»: узкая полоса, присутствие, компрессия, немного комнаты + постоянный тихий шум микрофона
        fc.append("".join(f"[v{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,apad=whole_dur={total:.2f},"
                  "highpass=f=140,lowpass=f=7500,equalizer=f=2800:t=q:w=1.2:g=3,equalizer=f=400:t=q:w=1:g=-2,"
                  "acompressor=threshold=0.08:ratio=3:attack=5:release=90:makeup=1.6,aecho=0.85:0.5:17|36:0.10|0.06,volume=3.6[vraw]")
        fc.append(f"anoisesrc=color=pink:amplitude=0.0035:duration={total:.2f}:sample_rate=48000,highpass=f=120,lowpass=f=5000,"
                  "aformat=channel_layouts=stereo[hiss]")
        fc.append("[vraw][hiss]amix=inputs=2:normalize=0,asplit=2[voice][sc]")
    fc.append(f"{game_in}aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={total:.2f},volume={a.game_vol}[game]")
    fc.append("[game][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=400[duck]")
    fc.append(f"[duck][voice]amix=inputs=2:normalize=0,alimiter=limit=0.95,atrim=0:{total:.2f}[aout]")
    pad = max(0.0, total - vdur)
    fc.append(f"[0:v]tpad=stop_mode=clone:stop_duration={pad:.2f},ass={ass}:fontsdir=/usr/share/fonts,format=yuv420p[vout]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
    tmp_out = a.out + ".part.mp4"
    subprocess.run(cmd + [tmp_out], check=True); os.replace(tmp_out, a.out)
    print("готово:", a.out, f"{total:.1f} с")


if __name__ == "__main__":
    main()
