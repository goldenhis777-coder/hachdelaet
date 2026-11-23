"""Сборка длинного ролика «Слоты»: озвучка абзацами (voice.json → groups) + синтетический звук слота + субтитры.

python3 pipeline/slots_mix.py --ep episodes/<ep> --video <запись> --sfx <sfx.wav> --out final.mp4 \
    [--vf "crop=...,scale=1920:1080"] [--placeholder]

- Каждый абзац озвучен одним заказом (одна интонация). Здесь он режется на фразы по таймингам слов
  (result.json) — только в паузах между словами, сами слова не режутся и не ускоряются.
- Фраза i встаёт не раньше cues.json → starts[i]; если абзац «успевает» — идёт подряд с родной паузой,
  если опережает событие — перед фразой появляется пауза. Опоздания печатаются (> 2 с — стоит сократить текст).
- Голос — обработка «под гарнитуру» + постоянный тихий шум микрофона; звук слота приглушается под голосом.
- --placeholder: вместо голоса тон примерной длины — проверить тайминг сценария до заказа озвучки.
"""
import argparse, glob, json, os, re, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from noir import norm

SR = 48000


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def clean(t):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", t)).strip()


def ts(s):
    h, s = divmod(max(0, s), 3600); m, s = divmod(s, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def chunks(words, n=7):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= n or (re.search(r"[.!?…]$", w[0]) and len(cur) >= 3):
            out.append(cur); cur = []
    if cur:
        if out and len(cur) < 3: out[-1] += cur
        else: out.append(cur)
    return out


def line_pieces(ep, lines, groups, placeholder):
    """→ список (li, audio np.array, слова [(слово, t_start, t_end) от начала куска], natural_gap_before)."""
    pieces = []
    for gi, (a, b) in enumerate(groups):
        if placeholder:
            for li in range(a, b + 1):
                ws = clean(lines[li]).split(); d = max(0.8, len(ws) / 2.7)
                t = np.arange(int(d * SR)) / SR
                tone = 0.05 * np.sin(2 * np.pi * 330 * t)
                step = d / len(ws)
                pieces.append((li, tone.astype(np.float32), [(w, k * step, (k + 1) * step) for k, w in enumerate(ws)],
                               0.35 if li > a else None))
            continue
        d = os.path.join(ep, "audio", "groups", f"{gi:02d}")
        rj = [p for p in glob.glob(os.path.join(d, "*.json")) if not p.endswith("meta.json")][0]
        ws = [w for w in json.load(open(rj, encoding="utf-8"))["words"] if norm(w["word"]) and not re.fullmatch(r"\[[^\]]*\]", w["word"].strip())]
        v = load(glob.glob(os.path.join(d, "voice.*"))[0])
        exp = [(li, norm(x)) for li in range(a, b + 1) for x in clean(lines[li]).split() if norm(x)]
        j, per = 0, {li: [] for li in range(a, b + 1)}
        for w in ws:
            n = norm(w["word"]); k = j
            while k < len(exp) and exp[k][1] != n and k < j + 3: k += 1
            if k < len(exp) and exp[k][1] == n: j = k
            per[exp[min(j, len(exp) - 1)][0]].append(w); j += 1
        order = [li for li in range(a, b + 1) if per[li]]
        for idx, li in enumerate(order):
            lw = per[li]
            prev_end = per[order[idx - 1]][-1]["end"] if idx else 0.0
            next_start = per[order[idx + 1]][0]["start"] if idx + 1 < len(order) else len(v) / SR
            s0 = max(prev_end + 0.02, lw[0]["start"] - 0.08) if idx else max(0, lw[0]["start"] - 0.08)
            s1 = min(next_start - 0.02, lw[-1]["end"] + 0.14)
            seg = v[int(s0 * SR):int(s1 * SR)].copy()
            f = int(0.006 * SR)
            if len(seg) > 2 * f: seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
            gap = (lw[0]["start"] - prev_end) if idx else None
            pieces.append((li, seg, [(w["word"], w["start"] - s0, w["end"] - s0) for w in lw], gap))
        missing = [li for li in range(a, b + 1) if not per[li]]
        if missing: print(f"  ! абзац {gi}: у фраз {missing} нет слов — проверь текст")
    return pieces


def apply_patches(ep, pieces):
    """patches.json: {"номер фразы": ["episodes/<патч>", k]} — фраза берётся из отдельного заказа патча
    (audio/lines/kk_A), родная пауза перед ней из абзаца сохраняется."""
    pp = os.path.join(ep, "patches.json")
    if not os.path.exists(pp): return pieces
    patches = json.load(open(pp))
    out = []
    for li, seg, ws, gap in pieces:
        if str(li) in patches:
            pdir, k = patches[str(li)]
            d = os.path.join(pdir, "audio", "lines", f"{k:02d}_A")
            w = [x for x in json.load(open(os.path.join(d, "result.json"), encoding="utf-8"))["words"]
                 if norm(x["word"]) and not re.fullmatch(r"\[[^\]]*\]", x["word"].strip())]
            v = load(glob.glob(os.path.join(d, "voice.*"))[0])
            s0 = max(0, w[0]["start"] - 0.08); s1 = min(len(v) / SR, w[-1]["end"] + 0.14)
            seg = v[int(s0 * SR):int(s1 * SR)].copy(); f = int(0.006 * SR)
            seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
            ws = [(x["word"], x["start"] - s0, x["end"] - s0) for x in w]
        out.append((li, seg, ws, gap))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True); ap.add_argument("--video", required=True); ap.add_argument("--sfx", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--vf", default=""); ap.add_argument("--placeholder", action="store_true")
    ap.add_argument("--sfx-vol", type=float, default=0.6); ap.add_argument("--bed", help="фон из pipeline/slot_bed.py")
    ap.add_argument("--bed-vol", type=float, default=0.55);
    ap.add_argument("--target-mb", type=float, default=0, help="подогнать битрейт видео под размер файла (МБ), напр. 380")
    ap.add_argument("--preview", type=float, default=0,
                    help="собрать только первые N секунд (проверка)")
    a = ap.parse_args()
    ep = a.ep.rstrip("/")
    lines = [l[2:].strip() for l in open(os.path.join(ep, "dialogue.txt"), encoding="utf-8") if l.startswith("A:")]
    cues = json.load(open(os.path.join(ep, "cues.json")))["starts"]
    groups = json.load(open(os.path.join(ep, "voice.json"), encoding="utf-8"))["groups"]
    assert len(cues) == len(lines), (len(cues), len(lines))
    vdur = dur(a.video); total = vdur
    pieces = line_pieces(ep, lines, groups, a.placeholder)
    if not a.placeholder: pieces = apply_patches(ep, pieces)
    placed, t_end, late = [], 0.0, []
    for li, seg, ws, gap in pieces:
        nat = t_end + (gap if gap is not None else 0.35)
        T = max(cues[li], nat)
        if T - cues[li] > 2: late.append((li, round(T - cues[li], 1)))
        placed.append((li, T, seg, ws)); t_end = T + len(seg) / SR
    total = max(vdur, t_end + 1.5)
    if a.preview: total = min(total, a.preview)
    print(f"фраз {len(placed)}, голос до {t_end:.1f} с, видео {vdur:.1f} с; опоздания > 2 с: {late[:15]}{' …' if len(late) > 15 else ''}")
    voice = np.zeros(int((total + 1) * SR), np.float32)
    for li, T, seg, ws in placed:
        p = int(T * SR)
        if p >= len(voice): continue
        voice[p:p + len(seg)] += seg[:len(voice) - p]
    voice = voice[:int(total * SR)]
    pk = np.abs(voice).max()
    if pk > 0: voice *= 0.89 / pk
    tmp = tempfile.mkdtemp(prefix="slots_mix_")
    vw = os.path.join(tmp, "voice.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", vw],
                   input=voice.tobytes(), check=True)
    ass = os.path.join(tmp, "subs.ass")
    with open(ass, "w", encoding="utf-8") as f:
        f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n\n[V4+ Styles]\n"
                "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
                "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
                "Style: Sub,Inter,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,4,2,2,120,120,150,1\n\n"
                "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
        for li, T, seg, ws in placed:
            ch = chunks([w for w in ws if clean(w[0])])
            for ci, c in enumerate(ch):
                st = T + c[0][1]; en = T + c[-1][2] + 0.15
                if ci + 1 < len(ch): en = max(en, T + ch[ci + 1][0][1])
                if st < total: f.write(f"Dialogue: 0,{ts(st)},{ts(min(en, total))},Sub,,0,0,0,,{' '.join(clean(w[0]) for w in c)}\n")
    vf = (a.vf + "," if a.vf else "") + f"tpad=stop_mode=clone:stop_duration={max(0, total - vdur):.2f},ass={ass}:fontsdir=/usr/share/fonts,format=yuv420p"
    fc = [f"[1:a]aresample={SR},highpass=f=140,lowpass=f=7500,equalizer=f=2800:t=q:w=1.2:g=3,equalizer=f=400:t=q:w=1:g=-2,"
          "acompressor=threshold=0.08:ratio=3:attack=5:release=90:makeup=1.6,aecho=0.85:0.5:17|36:0.10|0.06,volume=3.6,"
          "aformat=channel_layouts=stereo[vraw]",
          f"anoisesrc=color=pink:amplitude=0.0035:duration={total:.2f}:sample_rate={SR},highpass=f=120,lowpass=f=5000,aformat=channel_layouts=stereo[hiss]",
          "[vraw][hiss]amix=inputs=2:normalize=0,asplit=2[voice][sc]",
          f"[2:a]aresample={SR},aformat=channel_layouts=stereo,apad=whole_dur={total:.2f},volume={a.sfx_vol}[game]",
          "[game][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=400[duck]",
          f"[duck][voice]amix=inputs=2:normalize=0,alimiter=limit=0.95,atrim=0:{total:.2f}[aout]",
          f"[0:v]{vf}[vout]"]
    if a.bed:     # фон подмешивается к звуку слота до приглушения под голосом
        fc[3] = fc[3].replace("[game]", "[sfx0]")
        fc.insert(4, f"[3:a]aresample={SR},aformat=channel_layouts=stereo,apad=whole_dur={total:.2f},aecho=1.0:1.0:60|110:0.15|0.08,volume={a.bed_vol}[bed]")
        fc.insert(5, "[sfx0][bed]amix=inputs=2:normalize=0[game]")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", a.video, "-i", vw, "-i", a.sfx] + (["-i", a.bed] if a.bed else []) + ["-filter_complex", ";".join(fc),
           "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "veryfast"] + (
           ["-b:v", f"{int(a.target_mb * 8 * 1024 * 1024 / total / 1000 - 140)}k", "-maxrate", f"{int(a.target_mb * 8 * 1024 * 1024 / total / 1000 * 1.5)}k",
            "-bufsize", f"{int(a.target_mb * 8 * 1024 * 1024 / total / 1000 * 3)}k"] if a.target_mb else ["-crf", "20"]) + [
           "-c:a", "aac", "-b:a", "128k" if a.target_mb else "192k", "-movflags", "+faststart", a.out + ".part.mp4"]
    subprocess.run(cmd, check=True); os.replace(a.out + ".part.mp4", a.out)
    print("готово:", a.out, f"{total:.1f} с")


if __name__ == "__main__":
    main()
