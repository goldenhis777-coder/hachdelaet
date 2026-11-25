"""Вырезание объекта с однотонного фона (хромакей): зелёный, пурпурный — любой; цвет фона берётся с краёв кадра.
    python3 pipeline/fx/chroma.py <in.png|jpg> <out.png>            # картинка → PNG с прозрачностью, обрезанный по объекту
    python3 pipeline/fx/chroma.py <in.mp4> <out_dir>                # ролик → кадры PNG с прозрачностью
"""
import os, sys, subprocess
import numpy as np, cv2


def border_key(rgb, w=12):
    b = np.concatenate([rgb[:w].reshape(-1, 3), rgb[-w:].reshape(-1, 3), rgb[:, :w].reshape(-1, 3), rgb[:, -w:].reshape(-1, 3)])
    return np.median(b, 0)


def key_out(rgb, key=None, t0=22, t1=48, keep_min=0.01):
    """rgb uint8 HxWx3 → RGBA uint8. Мягкий край по расстоянию в цветности (Cr, Cb) + подавление «пролива» цвета фона."""
    key = border_key(rgb) if key is None else np.asarray(key, np.float32)
    ycc = cv2.cvtColor(rgb, cv2.COLOR_RGB2YCrCb).astype(np.float32)
    kc = cv2.cvtColor(np.uint8([[key]]), cv2.COLOR_RGB2YCrCb)[0, 0].astype(np.float32)
    d = np.hypot(ycc[..., 1] - kc[1], ycc[..., 2] - kc[2])
    a = np.clip((d - t0) / (t1 - t0), 0, 1)
    # оставить сам объект: крупные связные куски (мелкий мусор фона — прочь)
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 0.5).astype(np.uint8), 8)
    if n > 1:
        big = st[1:, cv2.CC_STAT_AREA].max(); ok = np.zeros(n, bool); ok[1:] = st[1:, cv2.CC_STAT_AREA] >= big * keep_min
        m = ok[lab].astype(np.uint8); m = cv2.dilate(m, np.ones((5, 5), np.uint8)); a = a * m
    a = cv2.GaussianBlur(cv2.erode(a, np.ones((2, 2), np.uint8)), (0, 0), 0.8)
    out = rgb.astype(np.float32)
    k = key / 255.0; dom = int(np.argmax(k))                     # доминирующий канал фона
    if k[dom] - np.median(k) > 0.3 and np.sort(k)[1] < 0.5:      # фон «одного цвета» (зелёный/синий)
        o = [c for c in range(3) if c != dom]; lim = np.maximum(out[..., o[0]], out[..., o[1]])
        out[..., dom] = np.minimum(out[..., dom], lim)
    elif np.sort(k)[0] < 0.4 and np.sort(k)[1] > 0.6:            # фон «двух цветов» (пурпурный = R+B)
        lo = int(np.argmin(k)); hi = [c for c in range(3) if c != lo]
        ex = np.clip(np.minimum(out[..., hi[0]], out[..., hi[1]]) - out[..., lo], 0, None)
        for c in hi: out[..., c] -= ex
    return np.dstack([out.clip(0, 255), a * 255]).astype(np.uint8)


def key_white(rgb, thr=236, soft=40):
    """Белый фон (3dicons и т.п.): убираем только белое, связанное с краем кадра, — блики внутри объекта остаются."""
    mn = rgb.min(2); near = (mn > thr).astype(np.uint8)
    n, lab = cv2.connectedComponents(near, connectivity=4)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])); edge = edge[edge > 0]
    bg = np.isin(lab, edge)
    band = cv2.dilate(bg.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~bg
    a = np.ones(mn.shape, np.float32); a[bg] = 0
    a[band] = np.clip((255 - mn[band].astype(np.float32)) / soft, 0, 1)
    out = rgb.astype(np.float32); m = band & (a > 0.02)
    out[m] = (out[m] - 255 * (1 - a[m, None])) / a[m, None]            # убрать белую кайму
    return np.dstack([out.clip(0, 255), cv2.GaussianBlur(a, (0, 0), 0.6) * 255]).astype(np.uint8)


def auto_key(rgb):
    k = border_key(rgb)
    return key_white(rgb) if k.min() > 225 else key_out(rgb, k)


def trim(rgba, pad=16):
    ys, xs = np.where(rgba[..., 3] > 8)
    if not len(ys): return rgba
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(rgba.shape[0], ys.max() + pad), max(0, xs.min() - pad), min(rgba.shape[1], xs.max() + pad)
    return rgba[y0:y1, x0:x1]


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    if src.lower().endswith((".mp4", ".mov", ".webm")):
        from PIL import Image
        os.makedirs(dst, exist_ok=True)
        info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", src],
                              capture_output=True, text=True).stdout.strip().split(",")
        w, h = int(info[0]), int(info[1])
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3); key = border_key(fr[0])
        for i, f in enumerate(fr): Image.fromarray(key_out(f, key)).save(os.path.join(dst, f"f_{i + 1:04d}.png"))
        print(dst, len(fr), "кадров")
    else:
        from PIL import Image
        rgb = np.asarray(Image.open(src).convert("RGB")); Image.fromarray(trim(auto_key(rgb))).save(dst); print(dst)
