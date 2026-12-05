"""Свои звуки появления графики для «Бобра» (синтез, без чужих лицензий) — по разбору образца №1:
у Gadzhi на появлении надписи/карточки и на входе в нарезку — тихий короткий «воздушный» звук в верхах (4–15 кГц),
на +2…+4 дБ над речью (docs/channels/bobr_refs.md, «Звук появления»). Пишет assets/fx/sfx_bobr/*.wav."""
import os
import wave

import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fx", "sfx_bobr")


def bandnoise(n, lo, hi, rng):
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, n)


def sweep_noise(dur, f0, f1, att, rel, rng, width=0.6):
    """Шумовой «вжух»: белый шум через полосу, центр которой плавно едет f0→f1 (STFT, без щелчков)."""
    from scipy.signal import stft, istft
    n = int(dur * SR)
    x = rng.standard_normal(n + 2048)
    f, tt, Z = stft(x, SR, nperseg=1024, noverlap=768)
    c = f0 * (f1 / f0) ** np.clip(tt / dur, 0, 1)
    bw = np.maximum(c * width / 2, 200)
    G = np.exp(-0.5 * ((f[:, None] - c[None, :]) / bw[None, :]) ** 2)
    _, y = istft(Z * G, SR, nperseg=1024, noverlap=768)
    y = y[:n]
    t = np.arange(n) / SR
    env = np.minimum(1, t / att) * np.exp(-np.maximum(0, t - att) / rel)
    return y * env


def norm(x, peak=0.9):
    return x / (np.abs(x).max() + 1e-9) * peak


def write(name, x, stereo=0.0):
    x = norm(x)
    d = int(stereo * SR)
    st = np.stack([x, np.r_[np.zeros(d), x[:len(x) - d]] if d else x], -1)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def main():
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(7)
    # appear — появилась надпись/карточка: мягкий воздушный подъём 2,5→9 кГц, 0,22 с
    write("appear", sweep_noise(0.22, 2500, 9000, 0.06, 0.07, rng), 0.004)
    # item — пункт списка/строка: короче и выше, 0,1 с
    write("item", sweep_noise(0.10, 5000, 11000, 0.012, 0.035, rng), 0.002)
    # strike — зачёркивание: быстрый «шшш» вниз 9→3 кГц
    write("strike", sweep_noise(0.26, 9000, 3000, 0.02, 0.09, rng, 0.8), 0.003)
    # key — клавиша при наборе в строке поиска
    n = int(0.03 * SR)
    t = np.arange(n) / SR
    write("key", bandnoise(n, 2500, 7000, rng) * np.exp(-t / 0.006))
    # tick — шаг счётчика
    n = int(0.025 * SR)
    t = np.arange(n) / SR
    write("tick", (np.sin(2 * np.pi * 3200 * t) * 0.6 + bandnoise(n, 4000, 9000, rng) * 0.4) * np.exp(-t / 0.004))
    # whoosh — вход в нарезку (под вспышку): шум 0,45 с, подъём к склейке
    x = sweep_noise(0.45, 800, 7000, 0.33, 0.05, rng, 0.9)
    write("whoosh", x, 0.006)
    # thud — карточка пункта: мягкий низкий удар 55 Гц
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    f = 70 * np.exp(-t / 0.12) + 45
    write("thud", np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.18) + bandnoise(n, 100, 900, rng) * np.exp(-t / 0.02) * 0.3)


if __name__ == "__main__":
    main()
