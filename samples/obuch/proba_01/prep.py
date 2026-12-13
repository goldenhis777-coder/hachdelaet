"""Подготовка картинок пробы №1 (один раз):
  tv_fill.jpg — кадр записи TradingView /tmp/tvl/btc_1h_fill.mp4 (0 с): перекрестие курсора убрано (линии восстановлены по соседним
                 строкам, ярлык 48 472 на шкале заменён подписью «48 500» из соседних подписей), обрезаны панели инструментов и
                 шкала времени; логотип TradingView остаётся. Шкала: 48 000 → y 1016,5 исходника, 248 px на 1 000 $.
  host_<кроп>.png — ведущий заранее уменьшен/увеличен до размера кадра (билинейно, без повышения резкости — без ореолов у волос).
    python3 samples/obuch/proba_01/prep.py"""
import os, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TV_SRC = "/tmp/tvl/btc_1h_fill.mp4"
CROP = (110, 82, 3200, 1740)        # x0, y0, x1, y1 исходника 3200×1800
HOST = os.path.join(HERE, "..", "host", "host_v1_kak_rynki.png")
CROPS = {"wide": 1.0, "close": 1.3, "sh1": 1.35, "sh2": 1.45}


def gray(p):
    return (np.abs(p[..., 0] - p[..., 1]) < 14) & (np.abs(p[..., 1] - p[..., 2]) < 14) & (p.max(-1) > 25)


def tv():
    png = "/tmp/proba01_tvfill.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0", "-i", TV_SRC, "-frames:v", "1", png], check=True)
    a = np.asarray(Image.open(png).convert("RGB")).astype(np.int32).copy()
    # горизонталь перекрестия: строки 899–902 → среднее строк 897 и 904 (только серые пиксели, свечи не трогаем)
    for y in range(899, 903):
        row = a[y, 110:3086]; m = gray(row)
        row[m] = ((a[897, 110:3086] + a[904, 110:3086]) // 2)[m]
    # вертикаль: столбцы 2558–2563
    for x in range(2558, 2564):
        col = a[82:1745, x]; m = gray(col)
        col[m] = ((a[82:1745, 2556] + a[82:1745, 2566]) // 2)[m]
    # ярлык перекрестия на шкале цен → чёрный фон + «48 500» (жирная, как 48 000 / 47 500): «48» из 48 000, «500» из 47 500
    a[876:926, 3086:3200] = 0
    lab = a[1004:1029, 3086:3200].copy()
    right = a[1128:1153, 3086:3200]
    ink = (lab.max(-1) > 90).any(0); xs = np.nonzero(ink)[0]
    gaps = [xs[i] for i in range(len(xs) - 1) if xs[i + 1] - xs[i] > 6]
    cut = gaps[0] + 3 if gaps else 55
    lab[:, cut:] = right[:, cut:]
    a[880:905, 3086:3200] = lab
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).crop(CROP)
    im.save(os.path.join(HERE, "tv_fill.jpg"), quality=95)
    print("tv_fill.jpg", im.size)


def host():
    src = Image.open(HOST).convert("RGB")
    for k, s in CROPS.items():
        w, h = round(1920 * s), round(1080 * s)
        src.resize((w, h), Image.BILINEAR, reducing_gap=None).save(os.path.join(HERE, f"host_{k}.png"))
        print(f"host_{k}.png", w, h)


if __name__ == "__main__":
    tv(); host()
