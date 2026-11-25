"""Сборка озвучки из дублей по предложениям (схема из гайда): на каждое предложение — лучший дубль,
паузы короткие между предложениями и длиннее только в важных местах, вдохи приглушены, лёгкий эквалайзер.

Лучший дубль: меньше вдохов, живее интонация (разброс высоты), длина без выбросов (нет «зажёванных»
и растянутых дублей), нет длинных провалов тишины внутри.

    python3 pipeline/mk/takes_pick.py jobs/takes/<name>.json <voice_key> out.wav [--first-take]
--first-take — без выбора (всегда дубль 0): для сравнения, что даёт выбор."""
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from debreath import debreath

SR = 44100
GAP, GAP_PARA, GAP_KEY = 0.20, 0.42, 0.65          # пауза между предложениями / в конце абзаца / в важных местах
KEY_AFTER = ("?", "всё.")                           # после вопроса-крючка и «решается всё» — держим паузу
EQ = ("highpass=f=80,equalizer=f=180:t=q:w=1:g=1,equalizer=f=3500:t=q:w=1.2:g=2,equalizer=f=8000:t=q:w=2:g=-1.5,"
      "acompressor=threshold=-20dB:ratio=2.2:attack=10:release=160:makeup=1.5")


def load(p):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).copy()


def trim(x, words):
    """Обрезаем тишину по краям (по таймингам слов + запас)."""
    if words:
        a = max(0, int((words[0]["start"] - 0.06) * SR)); b = min(len(x), int((words[-1]["end"] + 0.12) * SR))
        return x[a:b]
    e = np.abs(x) > 0.01; i = np.where(e)[0]
    return x[max(0, i[0] - 2000):i[-1] + 4000] if len(i) else x


def liveliness(x):
    y = np.interp(np.arange(0, len(x), SR / 16000), np.arange(len(x)), x); s = 16000; n, hop = 640, 160; f = []
    for i in range(0, len(y) - n, hop):
        fr = y[i:i + n] * np.hanning(n)
        if np.sqrt((fr ** 2).mean()) < 0.01: continue
        ac = np.correlate(fr, fr, "full")[n - 1:]; ac /= ac[0] + 1e-9; k = s // 300 + np.argmax(ac[s // 300:s // 60])
        if ac[k] > 0.45: f.append(s / k)
    f = np.array(f)
    return float(np.std(12 * np.log2(f / np.median(f)))) if len(f) > 10 else 0.0


def max_gap(words):
    return max([b["start"] - a["end"] for a, b in zip(words, words[1:])] or [0])


def pick(job, key, first=False):
    od = os.path.join(job["out_dir"], key); chosen = []
    for i, s in enumerate(job["sentences"]):
        cands = []
        for t in range(job.get("takes", 3)):
            base = os.path.join(od, f"{i:02d}_{t}")
            if not os.path.exists(base + ".mp3"): continue
            x = load(base + ".mp3"); w = (json.load(open(base + ".json")).get("words") if os.path.exists(base + ".json") else []) or []
            x = trim(x, w); w = [dict(q, start=q["start"] - (w[0]["start"] - 0.06), end=q["end"] - (w[0]["start"] - 0.06)) for q in w] if w else w
            y, nb = debreath(x, SR, w) if w else (x, 0)
            cands.append(dict(t=t, x=y, dur=len(x) / SR, breaths=nb, live=liveliness(x), gap=max_gap(w)))
        if not cands: print("нет дублей для", i); continue
        med = np.median([c["dur"] for c in cands])
        for c in cands:
            c["score"] = c["live"] - 0.8 * c["breaths"] - 6 * abs(c["dur"] / med - 1) - (3 if c["gap"] > 0.7 else 0)
        best = cands[0] if first else max(cands, key=lambda c: c["score"])
        chosen.append((i, s, best))
        print(f"{i:02d} дубль {best['t']} | {best['dur']:.2f} с | живость {best['live']:.2f} | вдохов {best['breaths']} | {s[:60]}")
    parts = []
    for k, (i, s, c) in enumerate(chosen):
        parts.append(c["x"])
        if k + 1 < len(chosen):
            g = GAP_KEY if s.rstrip().endswith(KEY_AFTER) else GAP_PARA if job["paragraph_end"][i] >= 0 else GAP
            parts.append(np.zeros(int(g * SR), np.float32))
    return np.concatenate(parts)


if __name__ == "__main__":
    job = json.load(open(sys.argv[1])); key, out = sys.argv[2], sys.argv[3]
    a = pick(job, key, "--first-take" in sys.argv)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", EQ + ",loudnorm=I=-16:TP=-1.5:LRA=9", out],
                   input=a.astype(np.float32).tobytes(), check=True)
    print(f"готово: {out} — {len(a) / SR:.1f} с")
