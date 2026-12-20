"""Вернуть лицо «один в один» с исходного фото на сгенерированный кадр (нейросеть слегка меняет черты).

python3 pipeline/face_keep.py исходник.jpg кадр.jpg выход.jpg [--box x0,y0,x1,y1] [--sigma 10]

1) находит лицо исходника в кадре: шаблон (глаза–нос–рот) по масштабам 0.7–1.4, затем уточнение ECC (аффинно);
2) переносит лицо исходника: мелкие детали (черты, кожа) — с исходника, крупный свет и цвет — с кадра
   (разделение частот), по мягкому овалу лица без волос и ушей.
--box — область лица в исходнике (доли кадра), по умолчанию ищется по середине верхней половины.
"""
import argparse

import cv2
import numpy as np


def face_skin(img):
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    import os
    model = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "selfie_multiclass_256x256.tflite")
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=mpt.BaseOptions(model_asset_path=model), output_confidence_masks=True))
    v = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))).confidence_masks[3].numpy_view()
    m = (v[..., 0] if v.ndim == 3 else v) > 0.5
    n, lab, st, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    i = 1 + int(np.argmax(st[1:, 4]))
    ys, xs = np.nonzero(lab == i)
    return np.array([xs.mean(), ys.mean()]), np.sqrt(len(xs)), (xs.min(), ys.min(), xs.max(), ys.max())


def locate(src, dst, box=None):
    """Грубо — по маске кожи лица (центр и площадь), точно — шаблоном черт лица в маленьком окне."""
    cs, ss, bs = face_skin(src)
    cd, sd, _ = face_skin(dst)
    k0 = sd / ss
    x0, y0, x1, y1 = bs
    tpl = cv2.cvtColor(src[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    g = cv2.cvtColor(dst, cv2.COLOR_BGR2GRAY)
    best = (-1, k0, None)
    for kk in np.arange(k0 * 0.92, k0 * 1.081, k0 * 0.01):
        t = cv2.resize(tpl, None, fx=kk, fy=kk, interpolation=cv2.INTER_AREA)
        ex = cd + (np.array([x0, y0]) - cs) * kk          # ожидаемый левый верхний угол шаблона
        X0, Y0 = int(max(0, ex[0] - 60)), int(max(0, ex[1] - 60))
        win = g[Y0:Y0 + t.shape[0] + 120, X0:X0 + t.shape[1] + 120]
        if win.shape[0] < t.shape[0] or win.shape[1] < t.shape[1]:
            continue
        r = cv2.matchTemplate(win, t, cv2.TM_CCOEFF_NORMED)
        _, mv, _, ml = cv2.minMaxLoc(r)
        if mv > best[0]:
            best = (mv, kk, (X0 + ml[0], Y0 + ml[1]))
    mv, kk, (bx, by) = best
    M = np.float32([[kk, 0, bx - x0 * kk], [0, kk, by - y0 * kk]])
    p0 = M @ np.float32([x0, y0, 1]); p1 = M @ np.float32([x1, y1, 1])
    return M, float(mv), float(kk), (p0, p1)


def transplant(src, dst, M, p0, p1, sigma=10.0):
    H, W = dst.shape[:2]
    w = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    of, sf = w.astype(np.float32), dst.astype(np.float32)
    comb = np.clip(of - cv2.GaussianBlur(of, (0, 0), sigma) + cv2.GaussianBlur(sf, (0, 0), sigma), 0, 255)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    ax, ay = (p1[0] - p0[0]) * 0.40, (p1[1] - p0[1]) * 0.44
    m = np.zeros((H, W), np.float32)
    cv2.ellipse(m, (int(cx), int(cy + ay * 0.05)), (int(ax), int(ay)), 0, 0, 360, 1, -1)
    m = cv2.GaussianBlur(m, (0, 0), max(4.0, ax * 0.18))[..., None]
    return (comb * m + sf * (1 - m)).astype(np.uint8), w


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("out")
    ap.add_argument("--box", default="0.445,0.20,0.555,0.40")   # глаза–нос–рот в исходнике
    ap.add_argument("--sigma", type=float, default=10.0)
    a = ap.parse_args()
    src, dst = cv2.imread(a.src), cv2.imread(a.dst)
    M, tm, cc, (p0, p1) = locate(src, dst)
    out, _ = transplant(src, dst, M, p0, p1, a.sigma)
    cv2.imwrite(a.out, out, [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(f"совпадение {tm:.3f}, масштаб {cc:.3f}")
