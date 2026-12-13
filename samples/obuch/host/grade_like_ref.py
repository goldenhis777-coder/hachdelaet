"""Грейд картинки ведущего «как у образца» (контраст, особенно лицо): маски MediaPipe selfie multiclass на обеих картинках →
лицо/кожа: перенос распределения яркости L (перцентили) и цвета a/b образца + «clarity»; фон: мягкое совпадение контраста.
    python3 samples/obuch/host/grade_like_ref.py <host.jpg> <ref.png> <out_prefix>   → <out>_{soft,ref,strong}.jpg"""
import sys, numpy as np, cv2
sys.path.insert(0, 'pipeline/mk')
from face_grade import masks

def lab(x): return cv2.cvtColor(x, cv2.COLOR_RGB2LAB).astype(np.float32)

src = cv2.cvtColor(cv2.imread(sys.argv[1]), cv2.COLOR_BGR2RGB); ref = cv2.cvtColor(cv2.imread(sys.argv[2]), cv2.COLOR_BGR2RGB)
s_skin, s_person, s_face = masks(src); r_skin, r_person, r_face = masks(ref)
S, R = lab(src), lab(ref)
q = np.linspace(1, 99, 99)
def pct(L, m, thr=.6): return np.percentile(L[m > thr], q)
sf, rf = pct(S[..., 0], s_face), pct(R[..., 0], r_face)            # лицо
sb, rb = pct(S[..., 0], 1 - s_person, .7), pct(R[..., 0], 1 - r_person, .7)   # фон
sf = np.maximum.accumulate(sf + np.arange(99) * 1e-3); sb = np.maximum.accumulate(sb + np.arange(99) * 1e-3)
ab_s = S[..., 1:][s_face > .6].mean(0); ab_r = R[..., 1:][r_face > .6].mean(0)
abstd_s = S[..., 1:][s_face > .6].std(0); abstd_r = R[..., 1:][r_face > .6].std(0)
print('лицо L p5/50/95 наш', sf[[4, 49, 94]].round(1), 'образец', rf[[4, 49, 94]].round(1))
print('лицо a,b наш', ab_s.round(1), 'образец', ab_r.round(1))

def grade(k_face, k_bg, clar):
    L = S[..., 0]
    Lf = np.interp(L, sf, rf); Lb = np.interp(L, sb, rb)
    m = np.clip(s_skin, 0, 1)[..., None][..., 0]
    Lt = L + (Lf - L) * k_face * m + (Lb - L) * k_bg * (1 - m)
    ab = S[..., 1:].copy()
    abf = (ab - ab_s) * (abstd_r / np.maximum(abstd_s, 1e-3)) + ab_s + (ab_r - ab_s)
    ab = ab + (abf - ab) * (k_face * m)[..., None]
    out = np.dstack([np.clip(Lt, 0, 255), np.clip(ab, 0, 255)]).astype(np.uint8)
    rgb = cv2.cvtColor(out, cv2.COLOR_LAB2RGB).astype(np.float32)
    if clar:   # clarity: усиление крупного локального контраста на коже/лице
        blur = cv2.GaussianBlur(rgb, (0, 0), 18)
        rgb = rgb + (rgb - blur) * clar * m[..., None]
    return np.clip(rgb, 0, 255).astype(np.uint8)

pre = sys.argv[3]
for name, kf, kb, cl in (('soft', .5, .25, .25), ('ref', .85, .45, .4), ('strong', 1.0, .7, .6)):
    cv2.imwrite(f'{pre}_{name}.jpg', cv2.cvtColor(grade(kf, kb, cl), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
