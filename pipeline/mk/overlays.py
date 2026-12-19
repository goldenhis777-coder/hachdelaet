"""Наложения поверх ведущего и видео («Рынки», владелец 18.12): тезис, цифра «от руки», статус-плашка, готовая RGBA-анимация.

shots.json, у реплики: "over": [
  {"type": "tezis", "text": "УКАЗ *№ 801*", "at": "указ", "to": "подписал"},      # *…* — ключевое слово оранжевым
  {"type": "ruka", "num": "40 000 ₽", "cap": "на карте", "at": "сорок", "x": 220, "y": 170, "ax": 900, "ay": 620, "snd": "ding"},
  {"type": "plashka", "text": "ПРИМЕР", "at": "Бабушка"},
  {"type": "anim", "name": "n7_podpiska", "at": "Друзья"}                          # samples/anim/<ep>/<name>.mov (RGBA, png в mov)
]
at — слово, на котором наложение появляется (поиск с начала реплики; "at_n": 2 — второе такое слово), или "t": секунды от начала реплики;
to — слово, после которого уходит (по умолчанию — конец реплики), или "len": секунды. snd — звук появления: ding / boom / marker / pop / none.
Правила паспорта: тезис 2–4 слова, белый + ключевое оранжевым (#FF8A1F), без плашки; «от руки» — одна оранжевая цифра + подпись 1–3 слова
+ стрелка, тёмная обводка; появляется на своём слове, уходит в конце фразы."""
import functools
import os
import re
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
FONTS = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "fonts")
OR = (255, 138, 31)
WH = (255, 255, 255)


def _ease(u):
    u = min(max(u, 0.0), 1.0); return 1 - (1 - u) ** 3


@functools.lru_cache(16)
def _font(name, px, wght=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), px)
    if wght:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f


def _parts(text):
    """«УКАЗ *№ 801*» → [(«УКАЗ », белый), («№ 801», оранжевый)]."""
    out = []
    for k, s in enumerate(re.split(r"\*", text)):
        if s: out.append((s, OR if k % 2 else WH))
    return out


@functools.lru_cache(64)
def tezis_img(text, px=96):
    f = _font("Montserrat-VF.ttf", px, 900)
    parts = _parts(text)
    widths = [f.getlength(s) for s, _ in parts]; tw = int(sum(widths)) + 2
    pad = 60; im = Image.new("RGBA", (tw + 2 * pad, px + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", im.size, 0); d = ImageDraw.Draw(sh); x = pad
    for (s, _), w in zip(parts, widths): d.text((x, pad), s, font=f, fill=200); x += w
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    im.paste((0, 0, 0, 255), (0, 6), sh.point(lambda v: min(255, int(v * 1.25))))
    d = ImageDraw.Draw(im); x = pad
    for (s, c), w in zip(parts, widths):
        d.text((x, pad), s, font=f, fill=c + (255,), stroke_width=2, stroke_fill=(20, 16, 12, 255)); x += w
    return np.asarray(im)


@functools.lru_cache(64)
def tezis_words(text, px=96):
    """Тезис по словам (владелец 19.12: «выходило под текст плавно, а не разом весь текст»): [(rgba слова, x), ...], общая ширина, высота."""
    f = _font("Montserrat-VF.ttf", px, 900); toks = []
    for s_, c in _parts(text):
        for w in re.findall(r"\S+\s*", s_): toks.append((w, c))
    sp = f.getlength(" "); x = 0; out = []; pad = 60
    for w, c in toks:
        ww = w.rstrip(); wl = f.getlength(ww)
        im = Image.new("RGBA", (int(wl) + 2 * pad, px + 2 * pad), (0, 0, 0, 0))
        sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).text((pad, pad), ww, font=f, fill=200)
        sh = sh.filter(ImageFilter.GaussianBlur(18)); im.paste((0, 0, 0, 255), (0, 6), sh.point(lambda v: min(255, int(v * 1.25))))
        ImageDraw.Draw(im).text((pad, pad), ww, font=f, fill=c + (255,), stroke_width=2, stroke_fill=(20, 16, 12, 255))
        out.append((np.asarray(im), x)); x += wl + (sp if w != ww else 0)
    return out, x, px + 2 * pad


def tezis_plain_words(text):
    return [w.strip("*") for w in re.sub(r"\*", "", text).split()]


@functools.lru_cache(64)
def ruka_parts(num, cap):
    fn = _font("Caveat.ttf", 150, 700); fc = _font("Caveat.ttf", 74, 700)
    def txt(s, f, col):
        w = int(f.getlength(s)) + 40; h = int(f.size * 1.35) + 30
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((20, 6), s, font=f, fill=col + (255,), stroke_width=7, stroke_fill=(18, 14, 10, 255))
        sh = im.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.55))
        base = Image.new("RGBA", im.size, (0, 0, 0, 0)); base.paste((0, 0, 0, 255), (0, 5), sh); base.alpha_composite(im)
        return np.asarray(base)
    return txt(num, fn, OR), (txt(cap, fc, WH) if cap else None)


@functools.lru_cache(16)
def plashka_img(text):
    f = _font("Montserrat-VF.ttf", 42, 800)
    w = int(f.getlength(text)) + 64; h = 76
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=14, fill=(18, 18, 20, 225), outline=OR + (255,), width=3)
    d.text((32, 13), text, font=f, fill=WH + (255,))
    return np.asarray(im)


def _over(frame, rgba, x, y, alpha=1.0):
    h, w = rgba.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.003: return frame
    sub = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = sub[..., 3:4].astype(np.float32) * (alpha / 255.0)
    frame[y0:y1, x0:x1] = (frame[y0:y1, x0:x1] * (1 - a) + sub[..., :3] * a).astype(np.uint8)
    return frame


def _scaled(rgba, s):
    if abs(s - 1) < 1e-3: return rgba
    h, w = rgba.shape[:2]
    return cv2.resize(rgba, (max(2, int(w * s)), max(2, int(h * s))), interpolation=cv2.INTER_LINEAR)


class RGBAReader:
    def __init__(self, path):
        info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                              capture_output=True, text=True).stdout.strip().split(",")
        self.w, self.h = int(info[0]), int(info[1])
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE)
        self.i = -1; self.cur = None

    def get(self, j):
        while self.i < j:
            raw = self.p.stdout.read(self.w * self.h * 4)
            if len(raw) < self.w * self.h * 4: return None
            self.cur = np.frombuffer(raw, np.uint8).reshape(self.h, self.w, 4); self.i += 1
        return self.cur

    def close(self):
        try: self.p.kill()
        except Exception: pass


class Item:
    def __init__(self, spec, t0, t1, ep_name, wt=None):
        self.s, self.t0, self.t1 = spec, t0, t1; self.kind = spec.get("type", "tezis"); self.rd = None; self.wt = wt or []
        if self.kind == "anim":
            self.rd = RGBAReader(os.path.join("samples/anim", ep_name, spec["name"] + ".mov"))

    def draw(self, f, t):
        """t — секунды от начала реплики."""
        u = t - self.t0; d = self.t1 - self.t0
        if u < 0 or u > d: return f
        out = min(1.0, max(0.0, (d - u) / 0.25))
        s = self.s
        if self.kind == "tezis":                         # слова появляются по очереди, под речь (self.wt — время слова от начала тезиса)
            words, tw, th = tezis_words(s["text"], s.get("px", 96)); k = min(1.0, 1640 / max(tw, 1))
            x0 = (W - tw * k) / 2 + s.get("dx", 0) - 60 * k; yc = s.get("y", H - 140)
            for (im, x), wt in zip(words, self.wt):
                e = _ease((u - wt) / 0.25)
                if e <= 0: continue
                im2 = _scaled(im, k) if k < 0.999 else im
                f = _over(f, im2, x0 + x * k, yc - im2.shape[0] / 2 - (1 - e) * 14, e * out)
            return f
        if self.kind == "plashka":
            im = plashka_img(s["text"]); e = _ease(u / 0.25); h, w = im.shape[:2]
            return _over(f, im, s.get("x", W - w - 40), s.get("y", 40) - (1 - e) * 10, e * out)
        if self.kind == "ruka":
            num, cap = ruka_parts(s["num"], s.get("cap", "")); x, y = s.get("x", 200), s.get("y", 150)
            e = _ease(u / 0.3); im = _scaled(num, 0.86 + 0.14 * e)
            f = _over(f, im, x - (im.shape[1] - num.shape[1]) / 2, y - (im.shape[0] - num.shape[0]) / 2, e * out)
            cx, cy = x + 34, y + num.shape[0] - 26
            if cap is not None:
                e2 = _ease((u - 0.18) / 0.3); f = _over(f, cap, cx, cy, e2 * out)
            if "ax" in s:                                  # стрелка рисуется от подписи к цели
                sx = cx + (cap.shape[1] if cap is not None else num.shape[1]) * 0.5; sy = cy + (cap.shape[0] if cap is not None else 0) - 8
                ex, ey = s["ax"], s["ay"]; k = _ease((u - 0.35) / 0.45)
                if k > 0:
                    px_, py_ = sx + (ex - sx) * k, sy + (ey - sy) * k
                    lay = f.copy()
                    cv2.line(lay, (int(sx), int(sy)), (int(px_), int(py_)), (18, 14, 10), 13, cv2.LINE_AA)
                    cv2.line(lay, (int(sx), int(sy)), (int(px_), int(py_)), WH, 6, cv2.LINE_AA)
                    if k > 0.97:
                        ang = np.arctan2(ey - sy, ex - sx); L = 34
                        for da in (2.6, -2.6):
                            hx, hy = ex + L * np.cos(ang + da), ey + L * np.sin(ang + da)
                            cv2.line(lay, (int(ex), int(ey)), (int(hx), int(hy)), (18, 14, 10), 13, cv2.LINE_AA)
                            cv2.line(lay, (int(ex), int(ey)), (int(hx), int(hy)), WH, 6, cv2.LINE_AA)
                    f = cv2.addWeighted(lay, out, f, 1 - out, 0) if out < 1 else lay
            return f
        if self.kind == "anim":
            im = self.rd.get(int(round(u * FPS)))
            return f if im is None else _over(f, im, s.get("x", 0), s.get("y", 0), 1.0)
        return f

    def close(self):
        if self.rd: self.rd.close()


def _norm(w): return re.sub(r"[^\wё]", "", w.lower().replace("\u0301", ""))


def word_time(words, v0, key, nth=1, end=False):
    k = _norm(key); c = 0
    for w in words:
        if w["start"] >= v0 - 0.01 and _norm(w["word"]).startswith(k):
            c += 1
            if c == nth: return (w["end"] if end else w["start"]) - v0
    return None


def word_times(text, p, res, t0, t1):
    """Время появления каждого слова тезиса (от начала тезиса): по созвучному слову речи после t0, иначе — между соседними."""
    tw = tezis_plain_words(text); spoken = [(w["start"] - p["v0"], _norm(w["word"])) for w in res["words"] if t0 - 0.05 <= w["start"] - p["v0"] <= t1]
    out = [None] * len(tw); j = 0
    for i, w in enumerate(tw):
        k = _norm(w)
        if len(k) < 2: continue
        for jj in range(j, len(spoken)):
            if spoken[jj][1][:max(3, min(5, len(k)))] == k[:max(3, min(5, len(k)))]: out[i] = spoken[jj][0] - t0; j = jj + 1; break
    out[0] = 0.0 if out[0] is None else min(out[0], 0.0) if out[0] < 0 else 0.0
    last = 0.0
    for i in range(len(out)):                        # пропуски — равномерно, не чаще 0,2 с, только вперёд
        if out[i] is None:
            nxt = next((out[q] for q in range(i + 1, len(out)) if out[q] is not None), None)
            out[i] = last + 0.3 if nxt is None else last + max(0.2, (nxt - last) / 2)
        out[i] = max(out[i], last + (0.0 if i == 0 else 0.2)); last = out[i]
    return out


def items_for(p, res, ep_name):
    """Наложения реплики со временем (секунды от начала реплики)."""
    out = []
    for s in p["spec"].get("over", []):
        if "t" in s: t0 = s["t"]
        else:
            t0 = word_time(res["words"], p["v0"], s["at"], s.get("at_n", 1))
            if t0 is None: raise SystemExit(f"реплика {p['i']}: нет слова «{s['at']}» для наложения")
            t0 = max(0.0, t0 - 0.06)
        if "len" in s: t1 = t0 + s["len"]
        elif s.get("to"):
            t1 = word_time(res["words"], p["v0"], s["to"], s.get("to_n", 1), end=True)
            if t1 is None: raise SystemExit(f"реплика {p['i']}: нет слова «{s['to']}» для наложения")
            t1 += 0.3
        else: t1 = p["dur"] - 0.12
        out.append((s, t0, min(t1, p["dur"] - 0.05)))
    return out


def apply(gen, p, res, ep_name):
    its = [Item(s, a, b, ep_name, word_times(s["text"], p, res, a, b) if s.get("type", "tezis") == "tezis" else None)
           for s, a, b in items_for(p, res, ep_name)]
    if not its:
        yield from gen; return
    try:
        for j, f in enumerate(gen):
            t = j / FPS; f = np.ascontiguousarray(f[..., :3]).copy()
            for it in its: f = it.draw(f, t)
            yield f
    finally:
        for it in its: it.close()


SND = {"tezis": ("pop_click", 0.26), "plashka": ("pop_click", 0.20), "ruka": ("ding", 0.26), "anim": ("pop_soft", 0.0)}   # приёмка звука №7
SNDN = {"ding": ("ding", 0.26), "boom": ("boom", 0.30), "marker": ("draw_marker", 0.35), "pop": ("pop_click", 0.18), "none": (None, 0)}


def sounds(p, res, ep_name):
    """[(имя звука, время от начала реплики, громкость)] для наложений реплики."""
    out = []
    for s, a, b in items_for(p, res, ep_name):
        name, vol = SNDN.get(s["snd"]) if s.get("snd") else SND.get(s.get("type", "tezis"), (None, 0))
        if name and vol > 0: out.append((name, a + 0.02, vol))
    return out
