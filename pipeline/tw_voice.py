"""Трейд Воркер: голос владельца «как с дорогого микрофона» — тот же рецепт, что у Бобра «Квартира»
(episodes/bobr_kvartira/audio/README.md, владелец 08.12.2026: «все четко берем эту запись»), но без ручных цифр.

    python3 pipeline/tw_voice.py <запись.m4a|wav|mp3> <out.wav> [--lufs -18]

1. Выравнивание: куски речи, записанные тише (дальше от микрофона / другой уровень), поднимаются до общего уровня
   (окна 3 с по речи, плавная кривая усиления, переходы — без скачков). Паузы и дубли НЕ режем.
2. Цепочка Бобра: срез гула ниже 70 Гц, −3 дБ «бубнения» на 180 Гц, шумоподавление, мягкий компрессор, лимитер.
   Перед цепочкой запись приводится к −33 LUFS — к уровню, под который рецепт подбирался.
3. Итог −18 LUFS (вход для HeyGen, как у Бобра), пик ≤ −1 dBFS. В финальном сведении ролика — −14 LUFS.
Печатает отчёт: уровни до/после, какие куски поднимались и на сколько.
"""
import argparse, json, re, subprocess, sys
import numpy as np

SR = 48000
CHAIN = ("highpass=f=70,equalizer=f=180:width_type=o:width=1.2:g=-3,afftdn=nr=8:nf=-62:tn=1,"
         "acompressor=threshold=-34dB:ratio=3:attack=8:release=120:knee=4")


def read(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def write(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "pcm_s24le", path], input=np.asarray(x, np.float32).tobytes(), check=True)


def lufs(x, af=""):
    """Интегральная громкость (EBU R128) через ffmpeg ebur128."""
    f = (af + "," if af else "") + "ebur128=framelog=quiet"
    r = subprocess.run(["ffmpeg", "-v", "info", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f, "-f", "null", "-"],
                       input=np.asarray(x, np.float32).tobytes(), capture_output=True)
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr.decode())
    lra = re.findall(r"LRA:\s+([\d.]+) LU", r.stderr.decode())
    return float(i[-1]) if i else -70.0, float(lra[-1]) if lra else 0.0


def level(x, win=3.0, max_boost=15.0):
    """Плавный выравниватель по кускам речи (как ручные +12,2 дБ у «Квартиры», но сам находит, где тише)."""
    fr = int(0.02 * SR)
    k = len(x) // fr
    db = 10 * np.log10((x[:k * fr].reshape(k, fr) ** 2).mean(1) + 1e-12)
    speech = db > max(np.percentile(db, 30), db.max() - 45)          # кадры речи (паузы и шум не считаем)
    per = int(win / 0.02)
    centers, lv = [], []
    for s in range(0, k, per // 2):
        m = speech[s:s + per]
        if m.sum() > per * 0.25:
            centers.append(s + per / 2)
            lv.append(np.percentile(db[s:s + per][m], 70))
    if len(lv) < 3:
        return x, []
    lv = np.array(lv)
    ref = np.percentile(lv, 75)                                          # уровень «нормальной» речи
    gain = np.clip(ref - lv, 0, max_boost)                              # только поднимаем тихое, громкое не трогаем
    gain[gain < 3] = 0                                                  # разница < 3 дБ — естественная, не трогаем
    # сгладить (медиана по 5 окнам), чтобы не «качало»
    g2 = np.array([np.median(gain[max(0, i - 2):i + 3]) for i in range(len(gain))])
    t_fr = np.arange(k)
    g_fr = np.interp(t_fr, centers, g2)
    g_smp = np.repeat(g_fr, fr)
    g_smp = np.r_[g_smp, np.full(len(x) - len(g_smp), g_smp[-1] if len(g_smp) else 0)]
    # плавность ~0,5 с
    ker = np.ones(int(0.5 * SR) // 64) / (int(0.5 * SR) // 64)
    g_ds = np.convolve(g_smp[::64], ker, mode="same")
    g_smp = np.interp(np.arange(len(x)), np.arange(len(g_ds)) * 64, g_ds)
    raised = []
    on = None
    for i, (c, g) in enumerate(zip(centers, g2)):
        t = c * 0.02
        if g >= 3 and on is None: on = (t, g)
        if (g < 3 or i == len(g2) - 1) and on is not None:
            raised.append({"from_s": round(on[0] - win / 2, 1), "to_s": round(t + win / 2, 1), "boost_db": round(float(on[1]), 1)}); on = None
    return x * (10 ** (g_smp / 20)), raised


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--lufs", type=float, default=-18.0)
    a = ap.parse_args()
    x = read(a.inp)
    l0, lra0 = lufs(x)
    y, raised = level(x)
    l1, _ = lufs(y)
    y = y * 10 ** ((-33.0 - l1) / 20)                                   # уровень, под который подобран рецепт
    proc = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", CHAIN,
                           "-f", "f32le", "-"], input=y.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    z = np.frombuffer(proc, np.float32).copy()
    l2, _ = lufs(z)
    z = z * 10 ** ((a.lufs - l2) / 20)
    # лимитер ≤ −1 dBFS (как alimiter у «Квартиры»)
    lim = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                          "-af", "alimiter=limit=0.85:attack=3:release=60:level=false", "-f", "f32le", "-"],
                         input=z.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    z = np.frombuffer(lim, np.float32).copy()
    write(a.out, z)
    l3, lra3 = lufs(z)
    rep = {"in_lufs": round(l0, 1), "in_lra": lra0, "out_lufs": round(l3, 1), "out_lra": lra3,
           "peak_dbfs": round(float(20 * np.log10(np.abs(z).max() + 1e-9)), 1), "raised": raised}
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
