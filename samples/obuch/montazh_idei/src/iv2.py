import sys
sys.path.insert(0, "/tmp/mi")
from vid import *
import ideas3 as S3
import sfx


def box_zoom(fr, box, out=(W, H)):
    x0, y0, x1, y1 = box
    M = np.float32([[W / (x1 - x0), 0, -x0 * W / (x1 - x0)], [0, H / (y1 - y0), -y0 * H / (y1 - y0)]])
    return cv2.warpAffine(fr, M, out, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


_NOTE = {}


def note(s, kind="teal"):
    if (s, kind) in _NOTE: return _NOTE[(s, kind)]
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    f = inter(30, 700); w = tw(tmp, s, f) + 56; h = 60; M = 24
    im = Image.new("RGBA", (w + 2 * M, h + 2 * M), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (10, 20, 40, 0)); ImageDraw.Draw(sh).rounded_rectangle((M, M + 5, M + w, M + h + 5), 30, fill=(10, 20, 40, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    d = ImageDraw.Draw(im)
    bg, fg = {"teal": (TEAL, (255, 255, 255)), "warn": ((255, 244, 214), (120, 80, 0)), "white": ((255, 255, 255), INK)}[kind]
    d.rounded_rectangle((M, M, M + w, M + h), 30, fill=bg)
    d.text((M + 28, M + 13), s, font=f, fill=fg)
    _NOTE[(s, kind)] = (np.asarray(im), M)
    return _NOTE[(s, kind)]


def put_note(fr, s, kind="teal", cy=1000, alpha=1.0, cx=960):
    a, M = note(s, kind)
    if alpha < 1: a = a.copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
    return over(fr, a, (cx - a.shape[1] / 2, cy - a.shape[0] / 2))


# ---------- 4. J-cut ----------
def idea4():
    T0, D = 106.0, 8.0; n = int(D * FPS)
    cut0 = 111.8667; vB = 112.35; cut1 = vB + 0.45
    o = HOSTMAP["023_m1e"]
    hs_cut = o["hs"] + (cut0 - o["t0"])
    # выравнивание кадров HeyGen после конца куска под кадр ведущего до склейки (HeyGen меняет план между кусками)
    ref = crop_zoom(next(hg_full(hs_cut - 0.1, 1)), o["crop"])
    n_ext = int(round((cut1 - cut0) * FPS)) + 2
    ext = [crop_zoom(f, o["crop"]) for f in hg_full(hs_cut, n_ext)]
    orb = cv2.ORB_create(3000)
    g1 = cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY); k1, d1 = orb.detectAndCompute(g1, None)
    g2 = cv2.cvtColor(ext[min(8, n_ext - 1)], cv2.COLOR_RGB2GRAY); k2, d2 = orb.detectAndCompute(g2, None)
    mt = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d2, d1), key=lambda m: m.distance)[:400]
    A, _ = cv2.estimateAffinePartial2D(np.float32([k2[m.queryIdx].pt for m in mt]), np.float32([k1[m.trainIdx].pt for m in mt]), method=cv2.RANSAC)
    print("  выравнивание HeyGen:", np.round(A, 3).tolist())
    ext = [cv2.warpAffine(f, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for f in ext]
    ov_last = next(ov_frames("023_m1e", (cut0 - o["t0"]) - 0.05, 1))

    def gen():
        for fr in final_frames(T0, n): yield put_badge(fr, 4, "БЫЛО")
        fin = list(final_frames(T0, n))
        for k in range(n):
            t = T0 + k / FPS
            if cut0 <= t < cut1:
                fr = over(ext[min(len(ext) - 1, int((t - cut0) * FPS))], ov_last)
                if t >= vB: fr = put_note(fr, "голос следующей сцены уже звучит", cy=860)
            else:
                fr = fin[k]
            yield put_badge(fr, 4, "СТАЛО")
    a = fade(final_audio(T0, D)); aud = np.vstack([a, a.copy()])
    return encode("idea_04", gen(), aud, 2 * n)


# ---------- 5. ритм ----------
def idea5():
    T0, D = 404.0, 8.0; n = int(D * FPS)
    L2 = (330, 230, 1590, 939); L3 = (290, 215, 1630, 969); CHIP = (850, 339, 1750, 845)
    fin = list(final_frames(T0, n))
    tv = list(final_frames(334.2, 40))
    idle = [crop_zoom(f, "close") for f in hg_full(103.38, 15)]
    idle = idle + idle[::-1]
    shots = [(404.0, 405.3, "num", L2), (405.3, 406.5, "tv", None), (406.5, 407.8, "num", L3),
             (407.8, 408.8, "face", None), (408.8, 410.3, "num", CHIP), (410.3, 412.0, "wide", None)]

    def gen():
        for fr in fin: yield put_badge(fr, 5, "БЫЛО")
        for k in range(n):
            t = T0 + k / FPS
            s = next(x for x in shots if x[0] <= t < x[1] + 1e-6) if t < 412 else shots[-1]
            j = int((t - s[0]) * FPS)
            if s[2] == "num": fr = box_zoom(fin[k], s[3])
            elif s[2] == "tv": fr = tv[min(j, len(tv) - 1)]
            elif s[2] == "face":
                f = idle[min(j, len(idle) - 1)]; z = 1 + 0.04 * j / 30
                fr = cv2.warpAffine(f, np.float32([[z, 0, -(z - 1) * 969], [0, z, -(z - 1) * 330]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
            else: fr = fin[k]
            yield put_badge(fr, 5, "СТАЛО")
    a = fade(final_audio(T0, D)); aud = np.vstack([a, a.copy()])
    return encode("idea_05", gen(), aud, 2 * n)


# ---------- 7. match cut ----------
def idea7():
    D_tv = 2.0; T1, D1 = 120.0, 4.5; n_tv = int(D_tv * FPS); n1 = int(D1 * FPS); n = n_tv + n1
    tvimg = np.asarray(Image.open("/tmp/mi/f/tv1h.jpg").convert("RGB"))
    still = cv2.resize(tvimg, (W, H), interpolation=cv2.INTER_AREA)
    cards = list(final_frames(T1, n1))
    c0, c1 = np.array([900., 930.]), np.array([880., 1430.])
    w0, w1 = 1500., 1100.

    def tv_frame(u):
        e = ease_in(u)
        c = c0 + (c1 - c0) * e; w = w0 + (w1 - w0) * e; h = w * 9 / 16
        box = (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2)
        fr = box_zoom(tvimg, box)
        blur = int(2 + 40 * e)                                     # смаз по вертикали растёт со скоростью
        if blur > 3: fr = cv2.filter2D(fr, -1, np.ones((blur, 1), np.float32) / blur)
        return fr

    def gen():
        for k in range(n_tv): yield put_badge(still, 7, "БЫЛО")
        for fr in cards: yield put_badge(fr, 7, "БЫЛО")
        for k in range(n_tv): yield put_badge(tv_frame(k / (n_tv - 1)), 7, "СТАЛО")
        for k, fr in enumerate(cards):
            u = k / 14
            if u < 1:
                e = ease_out(u); dy = -170 * (1 - e)
                f = cv2.warpAffine(fr, np.float32([[1, 0, 0], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
                bl = int(2 + 40 * (1 - e))
                if bl > 3: f = cv2.filter2D(f, -1, np.ones((bl, 1), np.float32) / bl)
                fr = f
            yield put_badge(fr, 7, "СТАЛО")
    a = fade(final_audio(T1 - D_tv, D_tv + D1)); aud = np.vstack([a, a.copy()])
    return encode("idea_07", gen(), aud, 2 * n)


# ---------- 8. тишина ----------
def idea8():
    T0, D = 120.0, 6.0; n = int(D * FPS)
    t_ins = 122.97; gap = 0.5
    fin = list(final_frames(T0, n))
    k_ins = int(round((t_ins - T0) * FPS)); n_gap = int(gap * FPS)

    def gen():
        for fr in fin: yield put_badge(fr, 8, "БЫЛО")
        for k in range(int(round((122.90 - T0) * FPS))): yield put_badge(fin[k], 8, "СТАЛО")
        k_hold = int(round((122.90 - T0) * FPS))          # в паузе держим «1 $» — ноль приходит вместе со словом
        for j in range(n_gap): yield put_badge(put_note(fin[k_hold], "0,5 с тишины", cy=960 - 40, alpha=min(1, j / 4)), 8, "СТАЛО")
        for k in range(k_ins, n - n_gap): yield put_badge(fin[k], 8, "СТАЛО")
    a = final_audio(T0, D)
    i = int((t_ins - T0) * SR)
    b1 = a[:i].copy(); b2 = a[i:len(a) - int(gap * SR)].copy()
    k = int(0.012 * SR); b1[-k:] *= np.linspace(1, 0, k, dtype=np.float32)[:, None]; b2[:k] *= np.linspace(0, 1, k, dtype=np.float32)[:, None]
    st = np.vstack([b1, silence(gap), b2])
    aud = np.vstack([fade(a), fade(st)])
    return encode("idea_08", gen(), aud, 2 * n)


# ---------- 9. мягкий подъём ----------
def riser(dur=1.6, sr=SR, seed=7):
    """Мягкий подъём: розоватый шум через плавно открывающийся фильтр + тихий тон, без атаки и без «вжуха»."""
    rng = np.random.default_rng(seed); n = int(dur * sr)
    x = rng.standard_normal(n).astype(np.float32)
    b = np.cumsum(x); b -= np.convolve(b, np.ones(400) / 400, mode="same")          # «розовее»: без верхушки
    t = np.linspace(0, 1, n, dtype=np.float32)
    fc = 250 * (3500 / 250) ** (t ** 1.5)                                            # срез 250 → 3500 Гц
    y = np.zeros(n, np.float32); a = 0.0
    al = 1 - np.exp(-2 * np.pi * fc / sr)
    for i in range(n): a += al[i] * (b[i] - a); y[i] = a
    for i in range(n - 1, 0, -1): pass
    y /= np.abs(y).max() + 1e-9
    f0 = 196 * 2 ** (t * 1.0)                                                         # тон G3 → G4, очень тихо
    tone = 0.25 * np.sin(2 * np.pi * np.cumsum(f0) / sr)
    env = t ** 2.2
    out = (0.8 * y + tone) * env
    k = int(0.06 * sr); out[-k:] *= np.linspace(1, 0, k)
    return out.astype(np.float32)


def soft_thump(sr=SR):
    n = int(0.45 * sr); t = np.arange(n) / sr
    f = 70 * np.exp(-t * 3) + 48
    y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 9)
    k = int(0.008 * sr); y[:k] *= np.linspace(0, 1, k)
    return y.astype(np.float32)


def idea9():
    T0, D = 230.5, 6.5; n = int(D * FPS); t_rev = 235.17
    fin = list(final_frames(T0, n))

    def gen():
        for fr in fin: yield put_badge(fr, 9, "БЫЛО", bottom=1062)
        for k, fr in enumerate(fin):
            t = T0 + k / FPS
            if t_rev - 1.6 <= t < t_rev + 0.3:
                fr = put_note(fr, "мягкий подъём", cy=760, cx=1560, alpha=min(1, (t - t_rev + 1.6) / 0.2))
            yield put_badge(fr, 9, "СТАЛО", bottom=1062)
    a = final_audio(T0, D); b = a.copy()
    r = riser(); th = soft_thump()
    i0 = int((t_rev - 1.6 - T0) * SR)
    vpk = np.percentile(np.abs(a), 99.5)
    b[i0:i0 + len(r)] += (r * vpk * 0.22)[:, None]
    i1 = int((t_rev - T0) * SR)
    b[i1:i1 + len(th)] += (th * vpk * 0.35)[:, None]
    aud = np.vstack([fade(a), fade(b)])
    return encode("idea_09", gen(), aud, 2 * n)


# ---------- 10. живой счётчик ----------
_PL = {}


def plaque_np(val, col, delta):
    k = (val, col, delta)
    if k not in _PL:
        im, M = S3.counter_plaque(val, col, delta); _PL[k] = (np.asarray(im), M)
    return _PL[k]


def idea10():
    chunks = [(36.0, 3.0), (330.0, 3.2), (372.0, 3.0)]
    fr_ch = [list(final_frames(t, int(d * FPS))) for t, d in chunks]
    n = sum(len(c) for c in fr_ch)
    ticks = []

    def state(ci, j):
        t = j / FPS
        if ci == 0: return 100, INK, None, ease_out(t / 0.4)
        if ci == 1:
            u = (t - 0.8) / 0.4
            if u <= 0: return 100, INK, None, 1
            v = 100 - round(2 * min(1, u)); return v, RED, "−2 $", 1
        u = (t - 0.7) / 1.1
        if u <= 0: return 98, RED, "−2 $", 1
        v = round(98 * (1 - ease(u))); return v, RED, "−98 $" if v == 0 else None, 1

    def gen(with_counter):
        lab = "СТАЛО" if with_counter else "БЫЛО"
        prev = None
        for ci, ch in enumerate(fr_ch):
            for j, fr in enumerate(ch):
                if with_counter:
                    v, col, dl, a = state(ci, j)
                    arr, M = plaque_np(f"{v} $", col, dl)
                    x = 40 - M - (1 - a) * 380
                    bump = 0
                    if prev is not None and v != prev: bump = -6
                    prev = v
                    fr = over(fr, arr, (x, 1080 - 40 - 92 - M + bump))
                yield put_badge(fr, 10, lab, bottom=920)
    # звук: куски подряд + тихие тики на смене числа
    parts = [fade(final_audio(t, len(c) / FPS), 25) for (t, d), c in zip(chunks, fr_ch)]
    a = np.vstack(parts)
    ev = []; off = len(fr_ch[0]) / FPS
    ev += [{"t": off + 0.8 + i * 0.2, "k": "tick"} for i in range(2)]
    off2 = off + len(fr_ch[1]) / FPS
    ev += [{"t": off2 + 0.7 + i * 0.1, "k": "tick", "db": -3} for i in range(11)]
    ev += [{"t": 0.3, "k": "click", "db": 2}]
    b = a.copy(); fx = sfx.render(ev, len(a) / SR); b[:len(fx)] += fx[:len(b)]

    def both():
        yield from gen(False); yield from gen(True)
    return encode("idea_10", both(), np.vstack([a, b]), 2 * n)


# ---------- 11. холодное открытие ----------
def idea11():
    D0 = 6.0; n0 = int(D0 * FPS)
    card = np.asarray(S3.end_card())
    n_c = int(3.0 * FPS); D_h = 4.4; n_h = int(D_h * FPS)
    hfr = list(final_frames(0.0, n_h))

    def gen():
        for fr in final_frames(0.0, n0): yield put_badge(fr, 11, "БЫЛО")
        for k in range(n_c):
            e = ease_out(k / 14); z = 0.94 + 0.06 * e + 0.015 * k / n_c
            f = cv2.warpAffine(card, np.float32([[z, 0, (1 - z) * 960], [0, z, (1 - z) * 540]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
            f = put_note(f, "Спорит с правилом паспорта: хук начинается с ведущего в кадре", "warn", cy=1010)
            yield put_badge(f, 11, "СТАЛО")
        for k, fr in enumerate(hfr):
            fr = put_note(fr, "Здесь нужна новая фраза Макса: «Давай разберём, как так вышло»", "warn", cy=1010)
            yield put_badge(fr, 11, "СТАЛО")
    a0 = fade(final_audio(0.0, D0))
    snip = fade(final_audio(122.25, 1.75), 20)
    c = silence(3.0); c[int(0.5 * SR):int(0.5 * SR) + len(snip)] += snip
    b = np.vstack([c, fade(final_audio(0.0, D_h))])
    return encode("idea_11", gen(), np.vstack([a0, b]), n0 + n_c + n_h)


if __name__ == "__main__":
    import time
    for x in sys.argv[1:]:
        t = time.time(); print(globals()[f"idea{x}"](), f"{time.time() - t:.0f} c", flush=True)
