import sys, numpy as np, cv2
from PIL import Image
src_p, dst_p, out_p = sys.argv[1:4]
src = cv2.cvtColor(np.asarray(Image.open(src_p).convert("RGB")), cv2.COLOR_RGB2BGR)
dst = cv2.cvtColor(np.asarray(Image.open(dst_p).convert("RGB")), cv2.COLOR_RGB2BGR)
H, W = dst.shape[:2]
# выравнивание исходника (обложка владельца) к новой картинке: ORB + аффинное преобразование по верхней половине (лицо, документ)
g1 = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY); g2 = cv2.cvtColor(dst, cv2.COLOR_BGR2GRAY)
m1 = np.zeros_like(g1); m1[: int(g1.shape[0] * 0.55)] = 255; m2 = np.zeros_like(g2); m2[: int(H * 0.55)] = 255
orb = cv2.ORB_create(6000); k1, d1 = orb.detectAndCompute(g1, m1); k2, d2 = orb.detectAndCompute(g2, m2)
mt = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2), key=lambda m: m.distance)[:800]
A, inl = cv2.estimateAffinePartial2D(np.float32([k1[m.queryIdx].pt for m in mt]), np.float32([k2[m.trainIdx].pt for m in mt]), ransacReprojThreshold=4)
print("аффинное:", np.round(A, 4).tolist(), "inliers", int(inl.sum()))
sw = cv2.warpAffine(src, A, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
# ядра букв: белые (верхняя строка) и красные (нижняя) — в зоне текста
f = sw.astype(np.int32); b, g, r = f[..., 0], f[..., 1], f[..., 2]
zone = np.zeros((H, W), bool); zone[int(H * 0.56):, int(W * 0.44):] = True
white = (r > 215) & (g > 215) & (b > 215) & ((np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)) < 45)
red = (r > 170) & (g < 90) & (b < 90) & (r - g > 110)
core = ((white & (np.arange(H)[:, None] < H * 0.80)) | (red & (np.arange(H)[:, None] > H * 0.72))) & zone
core = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(core)
keep = np.zeros_like(core)
for i in range(1, n):
    if st[i, cv2.CC_STAT_AREA] > 1500: keep[lab == i] = 1          # только крупные буквы, без бликов монет
letters = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
# буквы + обводка/бортик/тень: расширяем и берём там, где исходник заметно отличается от новой картинки
diff = np.abs(sw.astype(np.int16) - dst.astype(np.int16)).sum(2)
near = cv2.dilate(letters, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))).astype(bool)
lum_s = sw.astype(np.int32).sum(2) / 3; lum_d = dst.astype(np.int32).sum(2) / 3
sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
shadow = lum_s < lum_d - 22                                  # тень/обводка — темнее нового фона
bevel = (sat < 40) & (lum_s > 80)                            # серый бортик белых букв
dred = (r > 80) & (r - g > 45) & (r - b > 35)                # тёмно-красный бортик
m = (letters.astype(bool) | (near & (diff > 45) & (shadow | bevel | dred))).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((31, 61), np.uint8))   # заполнить рваные края полосы тени между строк
m = cv2.erode(m, np.ones((3, 3), np.uint8))
alpha = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 4.0)[..., None]
out = (sw * alpha + dst * (1 - alpha)).astype(np.uint8)
Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)).resize((2560, 1440), Image.LANCZOS).save(out_p, quality=93)
Image.fromarray((m * 255).astype(np.uint8)).resize((960, 540)).save("/tmp/tmask.png")
print(out_p)
