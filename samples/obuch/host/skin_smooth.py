"""Ретушь кожи ведущего: убрать мелкую фактуру (поры, ямки, неровности), как у образца, не трогая глаза, брови, губы, волосы, одежду.
Маска кожи — MediaPipe selfie multiclass (лицо + кожа тела, без волос). Сглаживание — частотное разделение: средняя полоса
(поры/ямки, σ≈1,5–8 px на 2,6K) ослабляется; крупная форма лица и самые мелкие детали (резкость) остаются; на сильных контурах
(глаза, брови, губы) сглаживание гасится. Плюс лёгкое зерно, чтобы кожа не была «пластиковой».
    python3 samples/obuch/host/skin_smooth.py <in.jpg> <out_prefix>   → <out>_{1,2,3}.png (PNG без сжатия, разрешение исходника; вне кожи пиксели не меняются)"""
import sys, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

img = cv2.imread(sys.argv[1]); H, W = img.shape[:2]
rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpt.BaseOptions(model_asset_path="models/selfie_multiclass_256x256.tflite"), output_confidence_masks=True))
cm = [m.numpy_view().astype(np.float32).copy() for m in seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))).confidence_masks]
up = lambda m: cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
skin = np.clip(up(cm[2]) + up(cm[3]), 0, 1)                       # кожа тела + лицо, без волос и одежды
skin = cv2.erode((skin > .5).astype(np.float32), np.ones((5, 5)), iterations=2)
skin = cv2.GaussianBlur(skin, (0, 0), 6); skin[skin < 2e-3] = 0

f = img.astype(np.float32)
lo = cv2.GaussianBlur(f, (0, 0), 8)        # форма лица, свет
mid_hi = cv2.GaussianBlur(f, (0, 0), 1.4)  # без самых мелких деталей
band = mid_hi - lo                          # поры, ямки, неровности
fine = f - mid_hi                           # резкость (ресницы, щетина по краю, блики в глазах)
# защита контуров: глаза, брови, губы — сильный локальный перепад
g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
edge = cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.GaussianBlur(g, (0, 0), 2.5), cv2.CV_32F)), (0, 0), 3)
prot_e = np.clip((edge - 1.0) / 2.0, 0, 1)
dark = cv2.GaussianBlur(g, (0, 0), 14) - g                       # глаза, брови, ресницы, губы темнее окружения
prot_d = np.clip((dark - 6) / 8, 0, 1)
protect = cv2.GaussianBlur(cv2.dilate(np.maximum(prot_e, prot_d), np.ones((9, 9))), (0, 0), 4)
protect = np.clip(protect * 1.3, 0, 1)
rng = np.random.default_rng(1); grain = rng.normal(0, 1.6, (H, W, 1)).astype(np.float32)
pre = sys.argv[2]
for k, (cut, fine_keep) in {1: (.45, .85), 2: (.68, .7), 3: (.85, .55)}.items():
    m = (skin * (1 - protect))[..., None]
    out = lo + band * (1 - cut * m) + fine * (1 - (1 - fine_keep) * m) + grain * m * .6
    o = np.clip(np.rint(out), 0, 255).astype(np.uint8); o[(m[..., 0] <= 0)] = img[(m[..., 0] <= 0)]   # вне кожи — исходные пиксели без изменений
    cv2.imwrite(f"{pre}_{k}.png", o)   # без сжатия, исходное разрешение
cv2.imwrite(f"{pre}_mask.png", (np.clip(skin * (1 - protect), 0, 1) * 255).astype(np.uint8))
import os; os._exit(0)
