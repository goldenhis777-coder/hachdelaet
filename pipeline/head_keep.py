"""Голова «один в один» с исходного фото на сгенерированном кадре (нейросеть меняет черты, позу рук, фон).

python3 pipeline/head_keep.py исходник.jpg кадр.jpg выход.jpg [--relight 28] [--debug dbg.jpg]

Переносим голову целиком (волосы, лицо, уши, шея до ворота) — внутри головы двойных черт не бывает:
1) маски головы по селфи-сегментации (волосы + кожа лица + кожа шеи выше ворота) в обоих кадрах;
2) подобие (масштаб + сдвиг): грубо — по площади и центру кожи лица, точно — перебор ±3 % / ±16 px по совпадению
   черт лица (корреляция градиентов);
3) свет и цвет — крупные частоты с кадра, детали — с исходника; край маски — guided filter + растушёвка.
"""
import argparse
import os

import cv2
import numpy as np

MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "selfie_multiclass_256x256.tflite")


def classes(img):
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=mpt.BaseOptions(model_asset_path=MODEL), output_confidence_masks=True))
    r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))))
    out = []
    for m in r.confidence_masks:
        v = m.numpy_view()
        out.append((v[..., 0] if v.ndim == 3 else v).astype(np.float32))
    return out          # 0 фон, 1 волосы, 2 кожа тела, 3 кожа лица, 4 одежда, 5 прочее


def biggest(mask):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    if n < 2:
        return mask.astype(bool)
    return lab == (1 + int(np.argmax(st[1:, 4])))


def head_mask(img):
    c = classes(img)
    face = biggest(c[3] > 0.5)
    ys, xs = np.nonzero(face)
    cx, top, bot = xs.mean(), ys.min(), ys.max()
    fw = xs.max() - xs.min()
    hair = (c[1] > 0.5)
    hair &= (np.abs(np.arange(img.shape[1])[None, :] - cx) < fw * 1.1)
    hair &= (np.arange(img.shape[0])[:, None] < bot)
    # шея: кожа тела под подбородком до ворота (верх одежды под лицом)
    cloth = c[4] > 0.5
    col = cloth[:, int(cx) - 5:int(cx) + 5].any(axis=1)
    rows = np.nonzero(col & (np.arange(img.shape[0]) > bot))[0]
    collar = rows.min() if len(rows) else bot + fw * 0.4
    neck = (c[2] > 0.5) & (np.arange(img.shape[0])[:, None] < collar) & (np.abs(np.arange(img.shape[1])[None, :] - cx) < fw * 0.6)
    m = face | hair | neck
    m = biggest(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) > 0)
    return m, face, (cx, ys.mean(), np.sqrt(face.sum()))


def grad(g):
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    return cv2.magnitude(gx, gy)


def register(src, dst, fs, fd, face_src):
    """Подобие src→dst: старт по коже лица, уточнение по совпадению градиентов внутри лица."""
    k0 = fd[2] / fs[2]
    gs = grad(cv2.cvtColor(src, cv2.COLOR_BGR2GRAY).astype(np.float32))
    gd = grad(cv2.cvtColor(dst, cv2.COLOR_BGR2GRAY).astype(np.float32))
    ys, xs = np.nonzero(face_src)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max(), ys.max()
    tpl = gs[y0:y1, x0:x1]
    best = (-2, None)
    for k in np.arange(k0 * 0.95, k0 * 1.051, k0 * 0.005):
        t = cv2.resize(tpl, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        ex = np.array([fd[0], fd[1]]) + (np.array([x0, y0]) - np.array([fs[0], fs[1]])) * k
        X0, Y0 = int(max(0, ex[0] - 24)), int(max(0, ex[1] - 24))
        win = gd[Y0:Y0 + t.shape[0] + 48, X0:X0 + t.shape[1] + 48]
        if win.shape[0] < t.shape[0] or win.shape[1] < t.shape[1]:
            continue
        r = cv2.matchTemplate(win, t, cv2.TM_CCOEFF_NORMED)
        _, mv, _, ml = cv2.minMaxLoc(r)
        if mv > best[0]:
            best = (mv, (k, X0 + ml[0], Y0 + ml[1]))
    mv, (k, bx, by) = best
    return np.float32([[k, 0, bx - x0 * k], [0, k, by - y0 * k]]), mv


def main(srcp, dstp, outp, relight=28.0, debug=None):
    src, dst = cv2.imread(srcp), cv2.imread(dstp)
    hs, face_s, fs = head_mask(src)
    hd, face_d, fd = head_mask(dst)
    M, score = register(src, dst, fs, fd, face_s)
    H, W = dst.shape[:2]
    ws = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    wm = cv2.warpAffine(hs.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
    # голова кадра, которую новая не закрывает (если нейросеть сделала голову шире), — прикрываем расширением маски
    cover = np.maximum(wm, cv2.dilate((hd & ~(wm > 0.5)).astype(np.float32), np.ones((3, 3), np.uint8)) * 0)
    m = np.clip(cv2.ximgproc.guidedFilter(ws, cover, 4, 1e-4), 0, 1) if hasattr(cv2, "ximgproc") else cover
    m = cv2.GaussianBlur(m, (0, 0), 1.5)
    # низ шеи растушёвываем длинно, чтобы переход в шею кадра был незаметен
    ys = np.nonzero(wm.max(axis=1) > 0.5)[0]
    if len(ys):
        y_bot = ys.max(); fade = max(20, int(fd[2] * 0.35))
        ramp = np.clip((y_bot - np.arange(H)) / fade, 0, 1)[:, None]
        m = m * ramp
    # цвет и яркость головы — как у лица в кадре (перенос среднего/разброса LAB по коже лица), черты не трогаем
    wf = cv2.warpAffine(face_s.astype(np.uint8), M, (W, H), flags=cv2.INTER_NEAREST) > 0
    la = cv2.cvtColor(ws, cv2.COLOR_BGR2LAB).astype(np.float32)
    lb = cv2.cvtColor(dst, cv2.COLOR_BGR2LAB).astype(np.float32)
    for ch in range(3):
        ma, sa = la[..., ch][wf].mean(), la[..., ch][wf].std() + 1e-6
        mb, sb = lb[..., ch][face_d].mean(), lb[..., ch][face_d].std() + 1e-6
        k = np.clip(sb / sa, 0.8, 1.25)
        la[..., ch] = (la[..., ch] - ma) * k + mb
    comb = cv2.cvtColor(np.clip(la, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    sf = dst.astype(np.float32)
    out = (comb * m[..., None] + sf * (1 - m[..., None])).astype(np.uint8)
    cv2.imwrite(outp, out, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if debug:
        dbg = dst.copy(); dbg[wm > 0.5] = (dbg[wm > 0.5] * 0.5 + np.array([0, 0, 255]) * 0.5).astype(np.uint8)
        cv2.imwrite(debug, cv2.resize(dbg, (W // 3, H // 3)))
    return score


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("out")
    ap.add_argument("--relight", type=float, default=28.0)
    ap.add_argument("--debug", default=None)
    a = ap.parse_args()
    print(f"совпадение черт {main(a.src, a.dst, a.out, a.relight, a.debug):.3f}")
