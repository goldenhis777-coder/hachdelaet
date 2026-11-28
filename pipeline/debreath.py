"""Приглушение вдохов в озвучке (Eleven v3 любит громко «дышать»). Длину и тайминг не меняет — монтаж и губы не съезжают.

Вдох = кусок ≥ 80 мс без тона (нет периодичности), «шипящий» (центр спектра > 2,5 кГц, мало низа) и тихий относительно
речи (ниже уровня речи на 18+ дБ). Ищем только у границ фраз (после знаков препинания или пауз) — так не задеваем
«с/ш/ф/х» внутри слов. Найденное опускаем на depth_db (−20 дБ) с плавными скатами.

    from debreath import debreath; y, n = debreath(x, sr, words)     # x — float32 моно, words — [{word, start, end}]
    python3 pipeline/debreath.py in.mp3 result.json out.wav          # для проверки
"""
import json, subprocess, sys
import numpy as np

PUNCT = ".,!?:;—…»\""


def frames(x, sr, hop, n):
    nf = max(1, (len(x) - n) // hop + 1)
    idx = np.arange(n)[None, :] + hop * np.arange(nf)[:, None]
    return np.pad(x, (0, n))[idx]


def debreath(x, sr, words, depth_db=-20.0, below_db=18.0, min_run=0.08, around=0.35, ramp=0.02):
    hop, n = int(0.010 * sr), 1024
    F = frames(x, sr, hop, n)
    rms = 20 * np.log10(np.sqrt((F ** 2).mean(1)) + 1e-9)
    sp = np.abs(np.fft.rfft(F * np.hanning(n), axis=1)) + 1e-9
    f = np.fft.rfftfreq(n, 1 / sr)
    cen = (sp * f).sum(1) / sp.sum(1); low = sp[:, f < 400].sum(1) / sp.sum(1)
    # периодичность (тон): максимум автокорреляции в диапазоне 70–400 Гц
    ac = np.fft.irfft(np.abs(np.fft.rfft(F, 2 * n, axis=1)) ** 2, axis=1)[:, :n]
    ac = ac / (ac[:, :1] + 1e-9); voic = ac[:, sr // 400:sr // 70].max(1)
    speech = np.percentile(rms[rms > rms.max() - 40], 70)              # типичный уровень речи
    cand = (voic < 0.32) & (low < 0.18) & (cen > 2500) & (rms < speech - below_db) & (rms > speech - 60)
    # только у границ фраз
    zone = np.zeros(len(rms), bool)
    for a, b in zip(words, words[1:]):
        if a["word"][-1:] in PUNCT or b["start"] - a["end"] > 0.1:
            i0, i1 = int((a["end"] - 0.05) * sr / hop), int((b["start"] + around) * sr / hop)
            zone[max(0, i0):i1] = True
    if words: zone[:int((words[0]["start"] + around) * sr / hop)] = True
    m = cand & zone
    gain = np.ones(len(rms), np.float32); found = 0
    d = np.diff(np.r_[0, m.astype(int), 0]); st, en = np.where(d == 1)[0], np.where(d == -1)[0]
    for a, b in zip(st, en):
        if (b - a) * hop / sr >= min_run: gain[a:b] = 10 ** (depth_db / 20); found += 1
    r = max(1, int(ramp * sr / hop))
    g = np.minimum(np.convolve(np.pad(gain, r, mode="edge"), np.ones(2 * r + 1) / (2 * r + 1), "valid"), gain.clip(max=1) * 0 + 1)
    g = np.minimum(g, np.convolve(np.pad(gain, r, mode="edge"), np.ones(2 * r + 1) / (2 * r + 1), "valid"))
    env = np.interp((np.arange(len(x)) - n / 2) / hop, np.arange(len(g)), g).astype(np.float32)
    return (x * env).astype(np.float32), found


if __name__ == "__main__":
    src, rj, out = sys.argv[1:4]; sr = 44100
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).copy()
    y, n = debreath(x, sr, json.load(open(rj))["words"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", out], input=y.tobytes(), check=True)
    print("вдохов приглушено:", n)


def debreath_deep(x, sr, depth_db=-32.0, below_db=8.0, min_run=0.14, keep_l=0.06, keep_r=0.09, ramp=0.025):
    """Сильнее, чем debreath(): вдохи ищутся по всему файлу, а не только у границ фраз (Eleven v3 «дышит» и посреди
    фраз — владелец Мэда 29.11.2026: «дышит, задыхается»). Вдох = ≥ 140 мс без тона, шум 0,9–5 кГц, ниже речи на 8+ дБ,
    и хотя бы с одной стороны тишина или длина ≥ 0,3 с (так не трогаем согласные внутри слов). У краёв, где вплотную
    речь, оставляем 60/90 мс — там может быть «с/ш/х» соседнего слова. Длину не меняет."""
    hop, n = int(0.010 * sr), 1024
    F = frames(x, sr, hop, n)
    rms = 20 * np.log10(np.sqrt((F ** 2).mean(1)) + 1e-9)
    sp = np.abs(np.fft.rfft(F * np.hanning(n), axis=1)) + 1e-9
    f = np.fft.rfftfreq(n, 1 / sr); cen = (sp * f).sum(1) / sp.sum(1)
    ac = np.fft.irfft(np.abs(np.fft.rfft(F, 2 * n, axis=1)) ** 2, axis=1)[:, :n]
    ac = ac / (ac[:, :1] + 1e-9); voic = ac[:, sr // 400:sr // 70].max(1)
    speech = np.percentile(rms[rms > rms.max() - 40], 70)
    voiced = (voic >= 0.45) & (rms > speech - 30)
    quiet = rms < speech - 38
    cand = (voic < 0.30) & (rms < speech - below_db) & (rms > speech - 55) & (cen > 900) & (cen < 5000)
    d = np.diff(np.r_[0, cand.astype(int), 0]); st, en = np.where(d == 1)[0], np.where(d == -1)[0]
    gain = np.ones(len(rms), np.float32); found = 0; cut = 0.0
    L, R, K = int(0.03 * sr / hop), int(0.03 * sr / hop), len(rms)
    for a, b in zip(st, en):
        dur = (b - a) * hop / sr
        if dur < min_run: continue
        vl = voiced[max(0, a - L):a].any(); vr = voiced[b:min(K, b + R)].any()
        ql = quiet[max(0, a - L):a].any(); qr = quiet[b:min(K, b + R)].any()
        if vl and vr and dur < 0.3 and not (ql or qr): continue          # зажато речью — согласные в слове
        a2 = a + (int(keep_l * sr / hop) if vl else 0); b2 = b - (int(keep_r * sr / hop) if vr else 0)
        if (b2 - a2) * hop / sr < 0.08: continue
        gain[a2:b2] = 10 ** (depth_db / 20); found += 1; cut += (b2 - a2) * hop / sr
    r = max(1, int(ramp * sr / hop))
    g = np.convolve(np.pad(gain, r, mode="edge"), np.ones(2 * r + 1) / (2 * r + 1), "valid")
    g = np.minimum(g, 1.0)
    env = np.interp((np.arange(len(x)) - n / 2) / hop, np.arange(len(g)), g).astype(np.float32)
    debreath_deep.stats = dict(found=found, seconds=round(cut, 1))
    return (x * env).astype(np.float32), found
