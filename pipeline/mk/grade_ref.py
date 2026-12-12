"""Грейд «как у образца» (824xhTd3yaY): тон по перцентилям яркости + перенос цвета (a/b) в Lab → 3D LUT .cube + виньетка."""
import numpy as np, cv2, sys
ref = cv2.imread('ref.jpg'); h, w = 1080, 1920
tiles = [ref[(i // 2) * h:(i // 2 + 1) * h, (i % 2) * w:(i % 2 + 1) * w] for i in range(6) if i != 4]
lab = lambda x: cv2.cvtColor(x, cv2.COLOR_BGR2LAB).astype(np.float32)
R = np.concatenate([lab(t).reshape(-1, 3) for t in tiles])
S = np.concatenate([lab(cv2.imread(f'host_{t}.png')).reshape(-1, 3) for t in (30, 100, 200)])
q = np.linspace(0, 100, 101)
rq, sq = np.percentile(R[:, 0], q), np.percentile(S[:, 0], q)
sq = np.maximum.accumulate(sq + np.arange(101) * 1e-3)

def make_lut(strength, N=33):
    g = np.linspace(0, 1, N)
    b_, g_, r_ = np.meshgrid(g, g, g, indexing='ij')            # .cube: r меняется быстрее всех
    bgr = np.stack([b_, g_, r_], -1).reshape(-1, 1, 3)
    L = cv2.cvtColor((bgr * 255).astype(np.float32) / 255, cv2.COLOR_BGR2LAB).reshape(-1, 3)   # L 0..100, a,b ±
    L8 = L[:, 0] * 2.55
    Lm = np.interp(L8, sq, rq)
    # мягче, чем чистое совпадение: тени не «в ноль», светлое лицо не гасим сильнее −15 %
    Lm = np.maximum(Lm, L8 * 0.55)
    Lt = L8 + (Lm - L8) * strength
    a = L[:, 1]; b = L[:, 2]
    a2 = (a - (S[:, 1].mean() - 128)) * (R[:, 1].std() / S[:, 1].std()) + (R[:, 1].mean() - 128)
    b2 = (b - (S[:, 2].mean() - 128)) * (R[:, 2].std() / S[:, 2].std()) + (R[:, 2].mean() - 128)
    warm = np.clip(1 - L8 / 255, 0, 1) * 4.0 + 2.0              # тёплый янтарь, сильнее в тенях
    a2 = a + (a2 - a + 1.2) * strength; b2 = b + (b2 - b + warm) * strength
    out = cv2.cvtColor(np.stack([Lt / 2.55, a2, b2], -1).reshape(-1, 1, 3).astype(np.float32), cv2.COLOR_LAB2BGR).reshape(-1, 3)
    return np.clip(out, 0, 1), N

def write_cube(path, strength):
    out, N = make_lut(strength)
    with open(path, 'w') as f:
        f.write(f'LUT_3D_SIZE {N}\n')
        for b, g, r in out: f.write(f'{r:.5f} {g:.5f} {b:.5f}\n')

def apply(img, strength, vig=0.45):
    out, N = make_lut(strength, 33)
    lut = out.reshape(N, N, N, 3)
    x = img.astype(np.float32) / 255 * (N - 1)
    i = np.clip(np.round(x).astype(int), 0, N - 1)
    y = lut[i[..., 0], i[..., 1], i[..., 2]]
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    d = np.sqrt(((xx - img.shape[1] / 2) / (img.shape[1] / 2)) ** 2 + ((yy - img.shape[0] * 0.45) / (img.shape[0] / 2)) ** 2)
    v = 1 - vig * strength * np.clip((d - 0.45) / 0.9, 0, 1) ** 1.6
    return np.clip(y * v[..., None] * 255, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    for s in (0.6, 1.0): write_cube(f'obrazec_{int(s * 100)}.cube', s)
