import sys
sys.path.insert(0, "/tmp/mi")
from vid import *
import ideas as SH

_seg = None


def bg_conf(fr):
    """Уверенность «фон» 0..1 (selfie_multiclass), размер кадра."""
    global _seg
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    if _seg is None:
        _seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=mpt.BaseOptions(model_asset_path=f"{ROOT}/models/selfie_multiclass_256x256.tflite"), output_confidence_masks=True))
    r = _seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(fr)))
    return cv2.resize(np.squeeze(np.array(r.confidence_masks[0].numpy_view())), (W, H), interpolation=cv2.INTER_LINEAR)


def plaque_np():
    return np.asarray(plaque())


# ---------- 1. текст за головой ----------
def idea1():
    P = "020_m1b"; T0, D = 78.0, 6.0; n = int(D * FPS)
    o = HOSTMAP[P]; hs0 = o["hs"] + (T0 - o["t0"])
    txt = np.asarray(SH.big_text_layer((W, H), [("РИСК ", (255, 255, 255)), ("1 %", YELLOW)], 960, 300, 230))
    pl = plaque_np()
    k_in = int((79.2 - T0) * FPS)
    base = [crop_zoom(fr, o["crop"]) for fr in hg_full(hs0, n)]

    def text_at(k):
        t = (k - k_in) / 22
        if t < 0: return None, 0
        dx = 620 * (1 - ease_out(t)); a = min(1, (k - k_in) / 8)
        return dx, a

    def comp(fr, k, behind, m=None):
        dx, a = text_at(k)
        out = fr
        if dx is not None:
            t = txt.copy(); t[..., 3] = (t[..., 3] * a).astype(np.uint8)
            out = over(fr, t, (dx, 0))
            if behind:
                out = (out.astype(np.float32) * (1 - m[..., None]) + fr.astype(np.float32) * m[..., None]).astype(np.uint8)
        return over(out, pl)

    def gen():
        for k in range(n): yield put_badge(comp(base[k], k, False), 1, "БЫЛО")
        mprev = None
        for k in range(n):
            c = 1 - bg_conf(base[k])                                      # человек
            mprev = c if mprev is None else 0.55 * mprev + 0.45 * c        # сглаживание во времени
            m = np.clip((mprev - 0.25) / 0.5, 0, 1).astype(np.float32)
            m = cv2.GaussianBlur(m, (0, 0), 2.2)
            yield put_badge(comp(base[k], k, True, m), 1, "СТАЛО")
    a = fade(final_audio(T0, D)); aud = np.vstack([a, a.copy()])
    return encode("idea_01", gen(), aud, 2 * n)


# ---------- 2. наезд на слове ----------
def idea2():
    P = "049_m3a"; T0, D = 285.6, 7.0; n = int(D * FPS)
    o = HOSTMAP[P]; hs0 = o["hs"] + (T0 - o["t0"])
    t_word = 284.2 + 6.9                  # «РАЗГОН» появляется в слое надписи
    z_start, z_end = t_word - 1.4, t_word

    def gen():
        for k, fr in enumerate(final_frames(T0, n)): yield put_badge(fr, 2, "БЫЛО")
        ovs = ov_frames(P, T0 - o["t0"], n)
        for k, (fr, ov) in enumerate(zip(hg_full(hs0, n), ovs)):
            t = T0 + k / FPS
            z = 1 + 0.32 * ease((t - z_start) / (z_end - z_start))
            yield put_badge(over(crop_zoom(fr, o["crop"], z), ov), 2, "СТАЛО")
    a = fade(final_audio(T0, D)); aud = np.vstack([a, a.copy()])
    return encode("idea_02", gen(), aud, 2 * n)


# ---------- 3. карточка из жеста ----------
def term_card(title, body, head="ТЕРМИН"):
    Wc = 520; pad = 36
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    fb = mont(31, 600); lines = wrap(tmp, body, fb, Wc - 2 * pad)
    Hc = 64 + 24 + 60 + len(lines) * 40 + 30
    M = 40
    im = Image.new("RGBA", (Wc + 2 * M, Hc + 2 * M), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (10, 20, 40, 0)); ImageDraw.Draw(sh).rounded_rectangle((M, M + 10, M + Wc, M + Hc + 10), 30, fill=(10, 20, 40, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    card = Image.new("RGBA", (Wc, Hc), (255, 255, 255, 255)); d = ImageDraw.Draw(card)
    d.rectangle((0, 0, Wc, 64), fill=YELLOW)
    text_spaced(d, (pad, 20), head, inter(24, 800 if 800 in INTER else 900), INK, 3)
    d.text((pad, 88), title, font=mont(46, 900), fill=INK)
    for i, ln in enumerate(lines): d.text((pad, 150 + i * 40), ln, font=fb, fill=INK2)
    im.alpha_composite(rounded(card, 30), (M, M))
    return im, M


def idea3():
    P = "062_m3j"; T0, D = 369.6, 5.5; n = int(D * FPS)
    o = HOSTMAP[P]; hs0 = o["hs"] + (T0 - o["t0"])
    card, M = term_card("СУММА СДЕЛКИ", "сколько денег в сделке целиком; вместе со стопом решает, сколько потеряешь")
    cw, ch = card.size[0] - 2 * M, card.size[1] - 2 * M
    t_go, t_land = 373.45, 374.35
    palm = np.array([470, 770]); dest = np.array([64 + cw / 2, 236 + ch / 2]); ctrl = np.array([560, 330])

    def card_frame(fr, t):
        if t < t_go: return fr
        u = (t - t_go) / (t_land - t_go)
        if u < 1:
            e = ease(u)
            p = (1 - e) ** 2 * palm + 2 * (1 - e) * e * ctrl + e * e * dest
            s = 0.14 + 0.86 * e; rot = -12 * (1 - e); al = min(1, u * 4)
        else:
            v = (t - t_land) / 0.22
            p = dest; s = 1 + 0.035 * math.sin(min(1, v) * math.pi) ; rot = 0; al = 1
        im = card.resize((max(2, int(card.size[0] * s)), max(2, int(card.size[1] * s))), Image.BICUBIC)
        if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
        a = np.asarray(im).copy(); a[..., 3] = (a[..., 3] * al).astype(np.uint8)
        # лёгкий след в полёте
        if u < 1 and u > 0.1:
            e2 = ease(u - 0.12)
            p2 = (1 - e2) ** 2 * palm + 2 * (1 - e2) * e2 * ctrl + e2 * e2 * dest
            g = a.copy(); g[..., 3] = (g[..., 3] * 0.3).astype(np.uint8)
            fr = over(fr, g, (p2[0] - a.shape[1] / 2, p2[1] - a.shape[0] / 2))
        return over(fr, a, (p[0] - a.shape[1] / 2, p[1] - a.shape[0] / 2))

    def gen():
        for k, fr in enumerate(final_frames(T0, n)): yield put_badge(fr, 3, "БЫЛО")
        for k, (fr, ov) in enumerate(zip(hg_full(hs0, n), ov_frames(P, T0 - o["t0"], n))):
            f = over(crop_zoom(fr, o["crop"]), ov)
            yield put_badge(card_frame(f, T0 + k / FPS), 3, "СТАЛО")
    import sfx
    a = fade(final_audio(T0, D))
    b = a.copy(); fx = sfx.render([{"t": t_land - T0, "k": "click", "db": 2}], D)
    b[:len(fx)] += fx[:len(b)]
    aud = np.vstack([a, fade(b)])
    return encode("idea_03", gen(), aud, 2 * n)


if __name__ == "__main__":
    import time
    for x in sys.argv[1:]:
        t = time.time(); print(globals()[f"idea{x}"](), f"{time.time() - t:.0f} c", flush=True)
