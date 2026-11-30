"""Контраст и «дорогой» вид лица на обложке: правка ТОЛЬКО по маске человека (MediaPipe selfie multiclass), фон не трогаем.

    python3 pipeline/mk/face_grade.py <src.jpg> <out.png> --preset soft|punch|cine

soft  — лёгкий: немного «clarity» и S-кривой на лице, волосах и руках, чуть резче;
punch — сильнее: «clarity» (крупный нерезкий контур), S-кривая, глубже тени, ярче блики на лице;
cine  — «дорого»: S-кривая + тёплые светлые участки кожи, чуть меньше насыщенность красного на коже, затемнение фона
        вокруг (виньетка по маске), лицо выходит вперёд.
Классы маски: 1 волосы, 2 кожа тела (руки), 3 лицо, 4 одежда."""
import argparse
import numpy as np, cv2
from PIL import Image


def masks(rgb):
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=mpt.BaseOptions(model_asset_path="models/selfie_multiclass_256x256.tflite"), output_confidence_masks=True))
    r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    cm = [m.numpy_view().astype(np.float32) for m in r.confidence_masks]
    H, W = rgb.shape[:2]
    up = lambda m: cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
    skin = np.clip(up(cm[1]) + up(cm[2]) + up(cm[3]), 0, 1)          # волосы + кожа + лицо
    person = np.clip(skin + up(cm[4]) + up(cm[5]), 0, 1)
    feather = lambda m, k: cv2.GaussianBlur(m, (0, 0), k)
    return feather(skin, 6), feather(person, 10), up(cm[3])


PIVOT = [0.5]


def s_curve(x, k):
    """Контраст вокруг средней яркости лица (PIVOT), без общего осветления; k — сила (0 — без изменений)."""
    p = PIVOT[0]; d = x - p
    return np.clip(p + d * (1 + 2 * k) / (1 + 2 * k * np.abs(d) / max(p, 1 - p)), 0, 1)


def grade(rgb, preset):
    f = rgb.astype(np.float32) / 255
    skin, person, face = masks(rgb)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    L = lab[..., 0]
    PIVOT[0] = float((L.astype(np.float32) / 255 * face).sum() / max(face.sum(), 1))   # средняя яркость именно лица
    if preset == "soft":
        Lf = L.astype(np.float32) / 255
        blur = cv2.GaussianBlur(Lf, (0, 0), 25)
        Lc = s_curve(np.clip(Lf + 0.3 * (Lf - blur), 0, 1), 0.12)
        out = cv2.cvtColor(np.dstack([(Lc * 255).astype(np.uint8), lab[..., 1], lab[..., 2]]), cv2.COLOR_LAB2RGB).astype(np.float32) / 255
        out = cv2.addWeighted(out, 1.25, cv2.GaussianBlur(out, (0, 0), 1.5), -0.25, 0)
        m = skin[..., None]
        return np.clip(f * (1 - m) + out * m, 0, 1)
    if preset == "punch":
        Lf = L.astype(np.float32) / 255
        blur = cv2.GaussianBlur(Lf, (0, 0), 25)
        clar = np.clip(Lf + 0.55 * (Lf - blur), 0, 1)                  # clarity
        clar = s_curve(clar, 0.22)
        L2 = (clar * 255).astype(np.uint8)
        out = cv2.cvtColor(np.dstack([L2, lab[..., 1], lab[..., 2]]), cv2.COLOR_LAB2RGB).astype(np.float32) / 255
        out = cv2.addWeighted(out, 1.3, cv2.GaussianBlur(out, (0, 0), 1.4), -0.3, 0)
        m = np.clip(skin * 1.0 + (person - skin) * 0.5, 0, 1)[..., None]
        return np.clip(f * (1 - m) + out * m, 0, 1)
    if preset == "cine":
        Lf = L.astype(np.float32) / 255
        blur = cv2.GaussianBlur(Lf, (0, 0), 30)
        Lc = s_curve(np.clip(Lf + 0.45 * (Lf - blur), 0, 1), 0.34)
        a = lab[..., 1].astype(np.float32); b = lab[..., 2].astype(np.float32)
        a2 = 128 + (a - 128) * 0.86                                     # меньше красного на коже
        b2 = b + 3 * Lc                                                  # тёплые света
        out = cv2.cvtColor(np.dstack([(Lc * 255).astype(np.uint8), np.clip(a2, 0, 255).astype(np.uint8),
                                      np.clip(b2, 0, 255).astype(np.uint8)]), cv2.COLOR_LAB2RGB).astype(np.float32) / 255
        out = cv2.addWeighted(out, 1.3, cv2.GaussianBlur(out, (0, 0), 1.5), -0.3, 0)
        m = skin[..., None]
        res = f * (1 - m) + out * m
        # фон чуть темнее вокруг человека → лицо выходит вперёд
        H, W = rgb.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        vig = 1 - 0.22 * np.clip(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * 0.4) / (H * 0.75)) ** 2, 0, 1)
        bgm = (1 - cv2.GaussianBlur(person, (0, 0), 25))[..., None]
        res = res * (1 - bgm) + res * vig[..., None] * bgm
        return np.clip(res, 0, 1)
    raise SystemExit(f"нет пресета {preset}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--preset", required=True)
    a = ap.parse_args()
    rgb = np.array(Image.open(a.src).convert("RGB"))
    Image.fromarray((grade(rgb, a.preset) * 255 + 0.5).astype(np.uint8)).save(a.out)
    print(a.out, a.preset)


if __name__ == "__main__":
    main()
