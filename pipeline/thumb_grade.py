"""Доводка обложки: перекраска одежды главного человека в точный цвет и цветокор «как у образца».

python3 pipeline/thumb_grade.py вход.jpg образец.jpg выход.jpg [--hoodie "#9C3F12"] [--strength 0.8] [--ref-crop 0,0,1,0.55]

- одежда главного человека (класс «clothes» селфи-сегментации, связная область по центру кадра) перекрашивается
  в заданный оттенок с сохранением светотени и фактуры (меняем тон и насыщенность в LAB, яркость оставляем);
- цветокор: перенос статистики LAB (среднее/разброс по каналам) и кривой яркости с образца; область образца без
  текста задаётся --ref-crop (доли кадра x0,y0,x1,y1).
"""
import argparse
import os

import cv2
import numpy as np

MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "selfie_multiclass_256x256.tflite")


def seg_classes(img):
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=mpt.BaseOptions(model_asset_path=MODEL), output_confidence_masks=True))
    r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))))
    ms = [m.numpy_view() for m in r.confidence_masks]
    ms = [m[..., 0] if m.ndim == 3 else m for m in ms]
    return ms   # 0 фон, 1 волосы, 2 кожа тела, 3 кожа лица, 4 одежда, 5 прочее


def main_clothes_mask(img):
    """Одежда главного человека = самая большая связная область его цвета (худи), растущая от центра низа кадра.
    Селфи-сегментация тут не годится: в толпе она хватает одежду всех людей."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    H, W = img.shape[:2]
    cy, cx = int(H * 0.85), W // 2
    seed = hsv[cy - 20:cy + 20, cx - 60:cx + 60].reshape(-1, 3).astype(np.float32)
    h0 = np.median(seed[:, 0])
    dh = np.minimum(np.abs(hsv[..., 0].astype(np.float32) - h0), 180 - np.abs(hsv[..., 0].astype(np.float32) - h0))
    cand = ((dh < 9) & (hsv[..., 1] > 90) & (hsv[..., 2] > 40)).astype(np.uint8)
    ms = seg_classes(img)                                   # вычитаем волосы и кожу (лицо, руки), они тоже рыжие
    skin = (np.maximum(np.maximum(ms[1], ms[2]), ms[3]) > 0.3).astype(np.uint8)
    skin = cv2.dilate(skin, np.ones((7, 7), np.uint8))
    cand[skin > 0] = 0
    cand = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(cand, 8)
    best = max(range(1, n), key=lambda i: stats[i][4] * (1 - abs(stats[i][0] + stats[i][2] / 2 - W / 2) / W))
    comp = (lab == best).astype(np.uint8)
    # заливаем дырки внутри области (складки и тени худи), потом снова вычитаем кожу (дырки в ткани)
    ff = comp.copy(); pad = np.zeros((H + 2, W + 2), np.uint8)
    cv2.floodFill(ff, pad, (0, 0), 1)
    comp = comp | (1 - ff)
    comp[skin > 0] = 0
    m = comp.astype(np.float32)
    m = cv2.ximgproc.guidedFilter(img, m, 6, 1e-3) if hasattr(cv2, "ximgproc") else cv2.GaussianBlur(m, (0, 0), 2)
    return np.clip(m, 0, 1)


def recolor(img, mask, hex_col):
    c = np.uint8([[[int(hex_col[5:7], 16), int(hex_col[3:5], 16), int(hex_col[1:3], 16)]]])
    tl = cv2.cvtColor(c, cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    m = mask > 0.5
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    # яркость: сдвигаем среднее к целевой, фактуру (отклонения) сохраняем
    dl = tl[0] - L[m].mean()
    out = lab.copy()
    out[..., 0] = np.clip(L + dl, 0, 255)
    out[..., 1] = tl[1] + (A - A[m].mean()) * 0.6
    out[..., 2] = tl[2] + (B - B[m].mean()) * 0.6
    rec = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    k = mask[..., None]
    return (rec * k + img * (1 - k)).astype(np.uint8)


def grade(img, ref, strength=0.8):
    a = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    b = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).astype(np.float32)
    out = a.copy()
    for ch in range(3):
        ma, sa = a[..., ch].mean(), a[..., ch].std() + 1e-6
        mb, sb = b[..., ch].mean(), b[..., ch].std() + 1e-6
        t = (a[..., ch] - ma) * (sb / sa) + mb
        out[..., ch] = a[..., ch] * (1 - strength) + t * strength
    # кривая яркости: квантильное совпадение L
    qa = np.percentile(out[..., 0], np.linspace(0, 100, 33))
    qb = np.percentile(b[..., 0], np.linspace(0, 100, 33))
    lut = np.interp(np.arange(256), qa, qb)
    L = out[..., 0]
    out[..., 0] = L * (1 - strength) + np.interp(L, np.arange(256), lut) * strength
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("ref"); ap.add_argument("dst")
    ap.add_argument("--hoodie", default=None)
    ap.add_argument("--strength", type=float, default=0.8)
    ap.add_argument("--ref-crop", default="0,0,1,1")
    a = ap.parse_args()
    img = cv2.imread(a.src)
    ref = cv2.imread(a.ref)
    x0, y0, x1, y1 = [float(v) for v in a.ref_crop.split(",")]
    h, w = ref.shape[:2]
    ref = ref[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    out = grade(img, ref, a.strength)
    if a.hoodie:
        out = recolor(out, main_clothes_mask(img), a.hoodie)   # маску считаем по исходнику, красим после цветокора
    cv2.imwrite(a.dst, out, [cv2.IMWRITE_JPEG_QUALITY, 95])     # OpenCV не пишет метаданные
