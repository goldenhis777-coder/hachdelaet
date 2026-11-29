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
# --drop-last-top: убрать последнюю букву верхней строки (у владельца генератор дописал лишнюю «Ц»: «КРИПТЕЦ» → «КРИПТЕ»)
cut = None
if "--drop-last-top" in sys.argv:
    n2, lab2, st2, cen2 = cv2.connectedComponentsWithStats(letters)
    tops = [i for i in range(1, n2) if cen2[i][1] < H * 0.76 and st2[i, cv2.CC_STAT_AREA] > 1500]
    xa = min(st2[i, cv2.CC_STAT_LEFT] for i in tops); xb = max(st2[i, cv2.CC_STAT_LEFT] + st2[i, cv2.CC_STAT_WIDTH] for i in tops)
    nlet = int(sys.argv[sys.argv.index("--drop-last-top") + 1]) if len(sys.argv) > sys.argv.index("--drop-last-top") + 1 else 7
    thr = xa + (xb - xa) * (nlet - 1) / nlet                 # граница последней буквы (буквы узкого шрифта примерно равной ширины)
    last = [i for i in tops if cen2[i][0] > thr]
    prev = max(st2[i, cv2.CC_STAT_LEFT] + st2[i, cv2.CC_STAT_WIDTH] for i in tops if i not in last)
    x0 = min(st2[i, cv2.CC_STAT_LEFT] for i in last); y0 = min(st2[i, cv2.CC_STAT_TOP] for i in last)
    y1 = max(st2[i, cv2.CC_STAT_TOP] + st2[i, cv2.CC_STAT_HEIGHT] for i in last)
    print("убираю последнюю букву: куски", len(last), "x", x0, "…", xb, "; правый край предыдущей", prev)
    for i in last: letters[lab2 == i] = 0
    cut = (int(prev + max(8, (x0 - prev) * 0.6)), y0 - 80, W, y1 + 10)
# весь блок текста целиком с картинки владельца: буквы + обводка + тень + фон между буквами — без «рваных» краёв.
# маска = буквы, расширенные на ~40 px, дырки залиты; шов — мягкий и далеко от букв.
blk = cv2.dilate(letters, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81)))
cnts, _ = cv2.findContours(blk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
m = np.zeros_like(blk); cv2.drawContours(m, cnts, -1, 1, thickness=-1)
if cut is not None:                                            # там, где была буква, — чистый новый фон (кроме красной строки)
    cx0, cy0, cx1, cy1 = cut; red_blk = cv2.dilate((red & zone & (np.arange(H)[:, None] > H * 0.72)).astype(np.uint8),
                                                   cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    sub = m[max(0, cy0):cy1, cx0:cx1]; sub[:] = 0; m[max(0, cy0):cy1, cx0:cx1] = sub | red_blk[max(0, cy0):cy1, cx0:cx1]
alpha = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 14.0)[..., None]
alpha = np.clip((alpha - 0.15) / 0.7, 0, 1)                     # внутри блока — 100 % оригинал
out = (sw * alpha + dst * (1 - alpha)).astype(np.uint8)
Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)).resize((2560, 1440), Image.LANCZOS).save(out_p, quality=93)
Image.fromarray((m * 255).astype(np.uint8)).resize((960, 540)).save("/tmp/tmask.png")
print(out_p)
