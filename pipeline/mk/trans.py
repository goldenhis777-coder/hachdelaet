"""Переходы между кусками «Рынков» (правки владельца после №1 v3: «переходы одни и те же, дефолтные, шаблонные, дешёвые»).
Каждый переход — первые N кадров нового куска поверх последнего кадра предыдущего. Звук перехода — в SFX (lazy_ep.final).

    pick(out) → список стилей по кускам (детерминированно, без повторов подряд, засветка — на смене главы)
    apply(prev, gen, style) — генератор кадров с переходом
"""
import numpy as np, cv2

W, H = 1920, 1080
NFR = {"push_left": 9, "push_up": 9, "zoom_punch": 8, "whip": 8, "flash": 6, "slide_blur": 10, "cut": 0, "leak": 0}
# звук перехода: файл в samples/music/sfx_markets (ElevenLabs) и громкость относительно голоса
SFX = {"push_left": ("whoosh_fast", 0.30), "push_up": ("swipe", 0.30), "zoom_punch": ("pop_soft", 0.35), "whip": ("whoosh_fast", 0.32),
       "flash": ("pop_click", 0.30), "slide_blur": ("whoosh_deep", 0.28), "leak": ("whoosh_deep", 0.22), "cut": (None, 0)}
ROT = ["push_left", "zoom_punch", "whip", "push_up", "slide_blur", "zoom_punch", "flash", "push_left", "whip", "slide_blur"]


def ease(u):
    u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 3


def _hblur(f, k):
    k = int(k)
    if k < 3: return f
    s = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    s = cv2.blur(s, (max(3, k // 2), 1))
    return cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR)


def _vblur(f, k):
    k = int(k)
    if k < 3: return f
    s = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    s = cv2.blur(s, (1, max(3, k // 2)))
    return cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR)


def _zoom(f, z):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
    return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def frame(prev, cur, style, j):
    n = NFR.get(style, 0)
    if n == 0 or j >= n or prev is None: return cur
    u = (j + 1) / n; e = ease(u)
    if style == "push_left":                     # старый кадр уезжает влево, новый въезжает справа, размытие движения
        dx = int(W * e); sp = (1 - u) * 90
        out = np.empty_like(cur)
        a = _hblur(prev, sp); b = _hblur(cur, sp)
        out[:, :W - dx] = a[:, dx:]; out[:, W - dx:] = b[:, :dx]
        return out
    if style == "push_up":
        dy = int(H * e); sp = (1 - u) * 70
        out = np.empty_like(cur); a = _vblur(prev, sp); b = _vblur(cur, sp)
        out[:H - dy] = a[dy:]; out[H - dy:] = b[:dy]
        return out
    if style == "zoom_punch":                    # новый кадр «впрыгивает» из 1.18 → 1.0, первые кадры смешаны со старым
        z = 1.18 - 0.18 * e
        c = _zoom(cur, z)
        if u < 0.35: c = cv2.addWeighted(c, u / 0.35, _zoom(prev, 1 + 0.25 * u), 1 - u / 0.35, 0)
        return c
    if style == "whip":                          # резкий смаз: оба кадра сильно размыты, смена на середине
        k = 160 * (1 - abs(2 * u - 1))
        return _hblur(prev if u < 0.5 else cur, k)
    if style == "flash":                         # мягкая белая вспышка
        a = 1 - abs(2 * u - 1)
        base = prev if u < 0.5 else cur
        return cv2.addWeighted(base, 1 - 0.85 * a, np.full_like(base, 255), 0.85 * a, 0)
    if style == "slide_blur":                    # новый кадр наезжает поверх с размытием и затемнением старого
        dx = int(W * (1 - e)); a = cv2.addWeighted(prev, 1 - 0.5 * u, np.zeros_like(prev), 0.5 * u, 0)
        b = _hblur(cur, (1 - u) * 60); out = a.copy(); out[:, dx:] = b[:, :W - dx]
        return out
    return cur


def apply(prev, gen, style):
    for j, f in enumerate(gen):
        yield frame(prev, f, style, j) if prev is not None else f


def pick(out):
    """Стиль входа для каждого куска таймлайна lazy_ep: заставки и куски после заставок — засветка/без перехода,
    склейки ведущий↔ведущий не бывает (одна реплика), остальное — по кругу без повторов."""
    st = []; r = 0; prev_kind = None
    for k, p in enumerate(out):
        kind = p["kind"] if p["v0"] is not None else p["spec"]["kind"]
        hostish = ("host", "tg_c")
        if k == 0 or kind in ("chapter", "sting", "clip", "end") or prev_kind in ("chapter", "sting") or (kind in hostish and prev_kind in hostish):
            s = "leak" if prev_kind in ("chapter", "sting") and kind != "chapter" else "cut"   # глава сразу после заставки канала — без засветки и второго вжуха (приёмка 13.12)
        else:
            s = ROT[r % len(ROT)]; r += 1
            if st and s == st[-1]: s = ROT[r % len(ROT)]; r += 1
        st.append(s); prev_kind = kind
    return st
