"""«Живое фото»: говорящий ведущий из нескольких кадров Nano Banana (одно фото, разные рты/глаза).
    python3 pipeline/talking_photo.py --dir samples/images/fin_host01 --audio voice.mp3 --out out.mp4 [--titles titles.json]
Кадры: base.png (рот закрыт), mouth_slight.png, mouth_a.png, mouth_o.png, eyes_closed.png.
Варианты выравниваются по base (ECC), области рта и глаз находятся по разнице с base,
и только они подмешиваются к base по громкости/тембру голоса. Сверху — медленный наезд камеры,
лёгкое «дыхание» кадра, моргание, кивки на ударных местах, тезисы слева и субтитры."""
import argparse, json, os, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
FONT = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts", "Montserrat-VF.ttf")


def load(p):
    im = cv2.imread(p, cv2.IMREAD_COLOR)
    h, w = im.shape[:2]; s = max(W / w, H / h)
    im = cv2.resize(im, (round(w * s), round(h * s)), interpolation=cv2.INTER_LANCZOS4)
    y, x = (im.shape[0] - H) // 2, (im.shape[1] - W) // 2
    return im[y:y + H, x:x + W].astype(np.float32)


def align(base, im):
    g0 = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY) / 255; g1 = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) / 255
    sm = .25; a = cv2.resize(g0, None, fx=sm, fy=sm); b = cv2.resize(g1, None, fx=sm, fy=sm)
    M = np.eye(2, 3, dtype=np.float32)
    try:
        _, M = cv2.findTransformECC(a.astype(np.float32), b.astype(np.float32), M, cv2.MOTION_AFFINE,
                                    (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
    except cv2.error as e:
        print("ECC:", e)
    M[:, 2] /= sm
    out = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    # цветокоррекция под base (правка могла чуть сдвинуть тон)
    for c in range(3):
        m0, s0 = base[..., c].mean(), base[..., c].std(); m1, s1 = out[..., c].mean(), out[..., c].std()
        out[..., c] = (out[..., c] - m1) * (s0 / max(s1, 1e-3)) + m0
    return np.clip(out, 0, 255)


def region_mask(base, ims, grow=25, blur=31, win=None):
    """Маска самой крупной области отличий (рот или глаза)."""
    d = sum(np.abs(cv2.GaussianBlur(im, (7, 7), 0) - cv2.GaussianBlur(base, (7, 7), 0)).mean(2) for im in ims) / len(ims)
    if win:                                  # искать только в окне (x0, y0, x1, y1)
        x0, y0, x1, y1 = [int(max(0, v)) for v in win]; z = np.zeros_like(d); z[y0:y1, x0:x1] = d[y0:y1, x0:x1]; d = z
    thr = max(12.0, np.percentile(d, 99.3) * .5)
    m = (d > thr).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n <= 1: raise SystemExit("не нашёл область отличий")
    big = st[1:, cv2.CC_STAT_AREA].max()
    ks = [1 + i for i in range(n - 1) if st[1 + i, cv2.CC_STAT_AREA] > .3 * big]
    x0 = min(st[k, 0] for k in ks); y0 = min(st[k, 1] for k in ks)
    x1 = max(st[k, 0] + st[k, 2] for k in ks); y1 = max(st[k, 1] + st[k, 3] for k in ks)
    x, y, w, h = int(x0), int(y0), int(x1 - x0), int(y1 - y0)
    print(f"область: x={x} y={y} w={w} h={h}")
    box = np.zeros((H, W), np.float32)
    box[max(0, y - grow):y + h + grow, max(0, x - grow):x + w + grow] = 1
    box = cv2.GaussianBlur(box, (0, 0), blur / 2)
    return box[..., None], (x, y, w, h)


def audio_feats(audio):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    hop = 16000 // FPS; n = len(x) // hop
    rms, cen = np.zeros(n), np.zeros(n)
    fr = np.fft.rfftfreq(1024, 1 / 16000)
    for i in range(n):
        seg = x[max(0, i * hop - 256): i * hop + hop + 256]
        rms[i] = np.sqrt((seg ** 2).mean() + 1e-12)
        sp = np.abs(np.fft.rfft(seg[:1024] * np.hanning(len(seg[:1024])), 1024))
        band = (fr > 150) & (fr < 3000)
        cen[i] = (sp[band] * fr[band]).sum() / (sp[band].sum() + 1e-9)
    db = 20 * np.log10(rms + 1e-6)
    lo, hi = np.percentile(db, 20), np.percentile(db, 97)
    o = np.clip((db - lo) / (hi - lo + 1e-6), 0, 1)
    o = np.convolve(o, [.25, .5, .25], "same")
    voiced = o > .25
    c0 = np.median(cen[voiced]) if voiced.any() else 1000
    rnd = np.clip((c0 - cen) / (c0 * .35), 0, 1) * voiced      # низкий центроид — «о/у»
    rnd = np.convolve(rnd, np.ones(3) / 3, "same")
    return o, rnd, len(x) / 16000


def text_layer(lines, size=96):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_axes([900])
    except Exception: pass
    y = 330
    for txt, col in lines:
        d.text((110 + 5, y + 6), txt, font=f, fill=(0, 0, 0, 150))
        d.text((110, y), txt, font=f, fill=col); y += int(size * 1.08)
    return np.array(img).astype(np.float32)


def sub_layer(txt):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 44)
    try: f.set_variation_by_axes([600])
    except Exception: pass
    words, rows, cur = txt.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) > 1500 and cur: rows.append(cur); cur = w_
        else: cur = t
    rows.append(cur)
    y = H - 70 - 62 * len(rows)
    for r in rows:
        tw = d.textlength(r, font=f); x = (W - tw) / 2
        d.rectangle([x - 14, y - 4, x + tw + 14, y + 56], fill=(0, 0, 0, 215))
        d.text((x, y), r, font=f, fill=(255, 255, 255, 255)); y += 62
    return np.array(img).astype(np.float32)


def over(frame, layer, a=1.0):
    al = layer[..., 3:4] / 255 * a
    return frame * (1 - al) + layer[..., [2, 1, 0]] * al


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir"); ap.add_argument("--audio"); ap.add_argument("--out")
    ap.add_argument("--titles", help='json: [{"t0":0,"t1":4,"lines":[["БИТКОИН","#FFFFFF"],["В НОЛЬ?","#FFD21F"]]}]')
    ap.add_argument("--subs", help='json: [{"t0":0,"t1":3.2,"text":"..."}]')
    ap.add_argument("--lead", type=float, default=.04, help="рот опережает звук, сек")
    ap.add_argument("--align", help="result.json озвучки: форма рта по буквам (о/у — круглый, м/б/п — закрыт)")
    ap.add_argument("--tag", help="бирка в правом верхнем углу, например @канал · Telegram")
    a = ap.parse_args()
    P = lambda n: os.path.join(a.dir, n + ".png")
    base = load(P("base"))
    V = {k: align(base, load(P(k))) for k in ("mouth_slight", "mouth_a", "mouth_o", "eyes_closed") if os.path.exists(P(k))}
    mm, mbox = region_mask(base, [V[k] for k in V if k.startswith("mouth")])
    mx, my, mw, mh = mbox
    ewin = (mx - .6 * mw, my - 1.6 * mh, mx + 1.6 * mw, my - .1 * mh)     # глаза — над ртом
    em, ebox = region_mask(base, [V["eyes_closed"]], grow=14, blur=17, win=ewin) if "eyes_closed" in V else (None, None)
    o, rnd, dur = audio_feats(a.audio)
    if a.align:
        al = json.load(open(a.align, encoding="utf-8"))["alignment"]
        rnd = np.zeros_like(rnd); shut = np.zeros_like(rnd)
        for ch, t0, t1 in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
            f0, f1 = int(t0 * FPS), max(int(t0 * FPS) + 1, int(t1 * FPS))
            c = ch.lower()
            if c in "оуюё": rnd[f0:f1] = 1
            if c in "мбп": shut[f0:f1] = 1
        rnd = np.convolve(rnd, np.ones(3) / 3, "same")
        o = np.where(shut > 0, np.minimum(o, .12), o)
    n = int(dur * FPS)
    lead = int(round(a.lead * FPS))
    rng = np.random.default_rng(3)
    blinks = set(); t = rng.uniform(1.0, 2.5)
    while t * FPS < n:
        f0 = int(t * FPS); blinks |= {f0, f0 + 1, f0 + 2, f0 + 3}; t += rng.uniform(2.8, 5.5)
    titles = json.load(open(a.titles, encoding="utf-8")) if a.titles else []
    for tt in titles: tt["L"] = text_layer([(s, c) for s, c in tt["lines"]])
    tagL = None
    if a.tag:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        f = ImageFont.truetype(FONT, 30)
        try: f.set_variation_by_axes([800])
        except Exception: pass
        tw = d.textlength(a.tag, font=f)
        d.rounded_rectangle([W - 48 - tw - 32, 36, W - 48, 36 + 52], 6, fill=(225, 29, 46, 255))
        d.text((W - 48 - tw - 16, 44), a.tag, font=f, fill=(255, 255, 255, 255))
        tagL = np.array(img).astype(np.float32)
    subs = json.load(open(a.subs, encoding="utf-8")) if a.subs else []
    for s in subs: s["L"] = sub_layer(s["text"])
    # ударные места — для кивков
    peaks = [i for i in range(2, len(o) - 2) if o[i] > .85 and o[i] == o[i - 2:i + 3].max()]
    cx, cy = float(mbox[0] + mbox[2] / 2), float(mbox[1] - mbox[3] * 2)      # центр лица примерно над ртом

    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-i", a.audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
                            "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", a.out], stdin=subprocess.PIPE)
    # --- морфинг рта: одно лицо base плавно деформируется оптическим потоком к вариантам ---
    x, y, w_, h_ = mbox; pad = 70
    rx0, ry0, rx1, ry1 = max(0, x - pad), max(0, y - pad), min(W, x + w_ + pad), min(H, y + h_ + pad)
    cr = lambda im: im[ry0:ry1, rx0:rx1]
    B = cr(base).copy(); mR = cr(mm)
    g8 = lambda im: cv2.cvtColor(np.clip(im, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    gy_, gx_ = np.mgrid[0:ry1 - ry0, 0:rx1 - rx0].astype(np.float32)
    def remap(img, fl, k): return cv2.remap(img, gx_ + k * fl[..., 0], gy_ + k * fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    MK = [k for k in ("mouth_slight", "mouth_a", "mouth_o") if k in V]
    Vc, Fb, Fv = {}, {}, {}
    ring = (mR[..., 0] < .2)
    for k in MK:
        v = cr(V[k]).copy()
        for c in range(3):                      # тон кожи — как у base (по области вокруг рта)
            m0, s0 = B[..., c][ring].mean(), B[..., c][ring].std(); m1, s1 = v[..., c][ring].mean(), v[..., c][ring].std()
            v[..., c] = (v[..., c] - m1) * (s0 / max(s1, 1e-3)) + m0
        Vc[k] = np.clip(v, 0, 255)
        Fb[k] = dis.calc(g8(Vc[k]), g8(B), None)     # V(p) ≈ B(p + Fb)
        Fv[k] = dis.calc(g8(B), g8(Vc[k]), None)     # B(p) ≈ V(p + Fv)
    # сглаживание: рот не дёргается каждый кадр
    def smooth(sig, att, rel):
        out = np.zeros_like(sig); v = 0.0
        for q, t in enumerate(sig): v += (att if t > v else rel) * (t - v); out[q] = v
        return out
    o = smooth(np.convolve(o, np.exp(-np.linspace(-2, 2, 5) ** 2) / np.exp(-np.linspace(-2, 2, 5) ** 2).sum(), "same"), .55, .3)
    rnd = smooth(rnd, .35, .25)
    for i in range(n):
        j = min(len(o) - 1, i + lead)
        op = float(o[j]); r = float(rnd[j])
        wk = {k: 0.0 for k in MK}
        if op < .45: wk["mouth_slight"] = op / .45
        else:
            q = (op - .45) / .55; wk["mouth_slight"] = 1 - q
            wk["mouth_a"] = q * (1 - r); wk["mouth_o"] = q * r
        D = sum(wk[k] * Fb[k] for k in MK)
        I = remap(B, D, 1.0) * (1 - sum(wk.values()))
        for k in MK:
            if wk[k] > .01: I = I + wk[k] * remap(Vc[k], Fv[k], 1 - wk[k])
        fr = base.copy()
        fr[ry0:ry1, rx0:rx1] = B * (1 - mR) + I * mR
        if em is not None and i in blinks:
            ph = i - min(b for b in range(i - 3, i + 1) if b in blinks)
            w = [.55, 1, 1, .45][min(ph, 3)]
            fr = fr * (1 - em * w) + V["eyes_closed"] * em * w
        # камера: только медленный плавный наезд (без качки)
        tt_ = i / FPS
        zoom = 1.0 + .03 * (tt_ / max(dur, 1))
        M = cv2.getRotationMatrix2D((cx, cy), 0, zoom)
        fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        for tt in titles:
            if tt["t0"] <= tt_ < tt["t1"]:
                aa = min(1, (tt_ - tt["t0"]) / .25, (tt["t1"] - tt_) / .25); fr = over(fr, tt["L"], aa)
        for s in subs:
            if s["t0"] <= tt_ < s["t1"]: fr = over(fr, s["L"])
        if tagL is not None: fr = over(fr, tagL)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait()
    print("готово:", a.out, f"{n / FPS:.1f} c")


if __name__ == "__main__":
    main()
