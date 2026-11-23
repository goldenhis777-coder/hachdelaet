"""Фоновая музыка для роликов «Слоты» — синтез с нуля (без чужих треков и сэмплов).

python3 pipeline/slot_bed.py --out bed.wav --dur 1538.7 --segments '[["dh",0],["west",398],["cafe",871]]'

Темы: dh — светлая, мажор, 100 bpm; west — «ковбойская», ми минор, 90 bpm; cafe — «парижское кафе», ре минор, вальс.
Пэд + мягкое арпеджио + бас, между темами плавный переход 2 с. Уровень невысокий — это подложка под звуки слота и голос.
"""
import argparse, json, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name, octave):
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octave + 1) - 69) / 12)


THEMES = {
    "dh":   dict(bpm=100, beats=4, chords=[("C", "E", "G"), ("A", "C", "E"), ("F", "A", "C"), ("G", "B", "D")],
                 roots=["C", "A", "F", "G"], arp=[0, 1, 2, 1, 0, 2, 1, 2], bright=1800),
    "west": dict(bpm=90, beats=4, chords=[("E", "G", "B"), ("C", "E", "G"), ("D", "F#", "A"), ("B", "D", "F#")],
                 roots=["E", "C", "D", "B"], arp=[0, 2, 1, 2, 0, 2, 1, 2], bright=1500),
    "cafe": dict(bpm=126, beats=3, chords=[("D", "F", "A"), ("G", "A#", "D"), ("A", "C#", "E"), ("D", "F", "A")],
                 roots=["D", "G", "A", "D"], arp=[0, 1, 2, 1, 2, 1], bright=2200),
}


def lp(x, f):
    return sosfilt(butter(2, f, btype="low", fs=SR, output="sos"), x)


def theme_track(name, dur):
    th = THEMES[name]; beat = 60 / th["bpm"]; bar = beat * th["beats"]
    n = int(dur * SR); t_all = np.arange(n) / SR
    pad = np.zeros(n); arp = np.zeros(n); bass = np.zeros(n)
    nb = int(np.ceil(dur / bar)) + 1
    for b in range(nb):
        k = b % 4; t0 = b * bar
        a, z = int(t0 * SR), min(n, int((t0 + bar + 0.3) * SR))
        if a >= n: break
        tt = t_all[a:z] - t0
        env = np.clip(tt / 0.25, 0, 1) * np.clip((bar + 0.3 - tt) / 0.35, 0, 1)
        for note in th["chords"][k]:                                   # пэд: три слегка расстроенных голоса
            f = hz(note, 4)
            for det in (-0.004, 0, 0.004):
                ph = 2 * np.pi * f * (1 + det) * tt
                pad[a:z] += (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * env * 0.05
        rf = hz(th["roots"][k], 2)                                       # бас на сильные доли
        for j in range(0, th["beats"], 2 if th["beats"] == 4 else 3):
            s = int((t0 + j * beat) * SR); m = min(n - s, int(0.6 * SR))
            if m <= 0: continue
            x = np.arange(m) / SR
            bass[s:s + m] += np.sin(2 * np.pi * rf * x) * np.exp(-x / 0.22) * np.clip(x / 0.01, 0, 1) * 0.35
        step = beat / 2                                                  # арпеджио восьмыми, мягкий «щипок»
        for j, idx in enumerate(th["arp"]):
            s = int((t0 + j * step) * SR); m = min(n - s, int(0.5 * SR))
            if m <= 0 or j * step >= bar: continue
            f = hz(th["chords"][k][idx], 5 if j % 4 != 3 else 6)
            x = np.arange(m) / SR
            arp[s:s + m] += (np.sin(2 * np.pi * f * x) + 0.25 * np.sin(4 * np.pi * f * x)) * np.exp(-x / 0.18) * np.clip(x / 0.004, 0, 1) * 0.12
    mix = lp(pad, th["bright"]) + lp(arp, th["bright"] * 2.5) + lp(bass, 300)
    return mix


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--segments", required=True); ap.add_argument("--rms-db", type=float, default=-26)
    a = ap.parse_args()
    segs = json.loads(a.segments) + [[None, a.dur]]
    out = np.zeros(int(a.dur * SR)); xf = 2.0
    for i in range(len(segs) - 1):
        name, t0 = segs[i]; t1 = segs[i + 1][1]
        s0 = max(0, t0 - (xf if i else 0)); s1 = min(a.dur, t1 + (xf if segs[i + 1][0] else 0))
        tr = theme_track(name, s1 - s0)
        L = len(tr); w = np.ones(L); f = int(xf * SR)
        if i: w[:f] = np.linspace(0, 1, f)
        if segs[i + 1][0]: w[-f:] = np.linspace(1, 0, f)
        p = int(s0 * SR); out[p:p + L] += (tr * w)[:len(out) - p]
    rms = np.sqrt(np.mean(out ** 2)); out *= 10 ** (a.rms_db / 20) / max(rms, 1e-9)
    out = np.clip(out, -0.98, 0.98)
    with wave.open(a.out, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((out * 32767).astype(np.int16).tobytes())
    print("фон:", a.out, f"{a.dur:.1f} с, темы:", [s[0] for s in segs[:-1]])


if __name__ == "__main__":
    main()
