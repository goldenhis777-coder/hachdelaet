#!/usr/bin/env python3
"""Рилс 9:16 канала «Дядя Ваня»: сверху окно ведущего 16:9, под ним субтитры по словам, снизу — сцены (графики, счётчики, карточки).

    python3 pipeline/vanya_reel.py episodes/<ep> <out.mp4> [--host heygen.mp4] [--stills 1.5,6,12] [--jobs 2]

episodes/<ep>/plan.json:
  host     — фото ведущего (пока нет HeyGen); heygen — видео HeyGen в папке выпуска (если есть — берётся оно), --host перекрывает
  sfx_db / mix_gain_db — громкость звуков относительно голоса (sfx.py рассчитан на голос −14 LUFS) и общий подъём до −14 LUFS (с лимитером)
  host_offset — на сколько секунд звук HeyGen отстаёт от нашей озвучки (обычно 0.80): столько видео пропускаем в начале
  audio    — озвучка; words — result.json озвучки (тайминги слов)
  subs     — [["сто двадцать одну тысячу", "121 000"], …] — как писать числа в субтитрах
  scenes   — список сцен; "start": номер реплики или [номер, "слово"]; "at": слово внутри сцены (появление элемента)
             type: price | counter | define | bars | rows | cta (поля — см. функции scene_*)
Цены — data/markets/kraken_{1440,10080}.json (Kraken). Ничего не выдумываем: на графиках только настоящие ряды.
"""
import argparse, json, math, os, re, subprocess, sys, datetime as dt
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG = (10, 10, 10)
WHITE, GRAY, DIM, GRID = (245, 245, 245), (140, 140, 140), (95, 95, 95), (36, 36, 36)
COL = {"red": (232, 58, 44), "green": (46, 204, 113), "yel": (255, 210, 31), "beige": (240, 224, 196),
       "white": WHITE, "gray": GRAY, "black": (0, 0, 0), "purple": (124, 108, 230)}
HOST = (36, 56, 1044, 623)          # окно ведущего 1008×567 (16:9)
CAP_Y = 700                         # центр строки субтитров
PANEL = (40, 790, 1040, 1880)       # нижняя часть
PLOT = (70, 960, 880, 1660)         # область графика
FONT_B = "assets/fonts/Montserrat-Black.ttf"
FONT_V = "assets/fonts/Montserrat-VF.ttf"
MON = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]
_fc = {}


def font(size, w="Black"):
    k = (size, w)
    if k not in _fc:
        if w == "Black":
            _fc[k] = ImageFont.truetype(FONT_B, size)
        else:
            f = ImageFont.truetype(FONT_V, size); f.set_variation_by_name(w); _fc[k] = f
    return _fc[k]


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.70158; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def prog(t, t0, d=0.35): return ease((t - t0) / d) if t >= t0 else 0.0
def ts(s): return dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp()
def money(v): return "$" + f"{v:,.0f}".replace(",", " ")
def num(v): return f"{v:,.0f}".replace(",", " ")


def text(d, xy, s, size, col=WHITE, w="Black", anchor="la", alpha=1.0, stroke=0):
    if alpha <= 0: return
    c = tuple(int(BG[i] + (col[i] - BG[i]) * alpha) for i in range(3))
    kw = {"stroke_width": stroke, "stroke_fill": BG} if stroke else {}
    d.text(xy, s, font=font(size, w), fill=c, anchor=anchor, **kw)


def pill(d, cx, cy, s, size, bg, fg=WHITE, pad=(34, 18), alpha=1.0, scale=1.0):
    if alpha <= 0 or scale <= 0.01: return
    f = font(max(8, int(size * scale)))
    x0, y0, x1, y1 = d.textbbox((0, 0), s, font=f, anchor="lt")
    tw, th = x1 - x0, y1 - y0
    px, py = pad[0] * scale, pad[1] * scale
    b = tuple(int(BG[i] + (bg[i] - BG[i]) * alpha) for i in range(3))
    d.rounded_rectangle((cx - tw / 2 - px, cy - th / 2 - py, cx + tw / 2 + px, cy + th / 2 + py), radius=int(14 * scale), fill=b)
    c = tuple(int(b[i] + (fg[i] - b[i]) * alpha) for i in range(3))
    d.text((cx - tw / 2 - x0, cy - th / 2 - y0), s, font=f, fill=c)


# ---------- озвучка, слова, субтитры ----------
def norm(w): return re.sub(r"[^\wё]", "", w.lower())


def load_words(ep, plan):
    r = json.load(open(os.path.join(ep, plan["words"])))
    words = [{"w": x["word"], "s": x["start"], "e": x["end"]} for x in r["words"]]
    lines = [l[2:].strip() for l in open(os.path.join(ep, "dialogue.txt"), encoding="utf-8") if l.startswith("A:")]
    out, i = [], 0
    for li, l in enumerate(lines):
        n = len(l.split())
        for x in words[i:i + n]: x["line"] = li
        out.append(words[i:i + n]); i += n
    if i != len(words): sys.exit(f"слова озвучки ({len(words)}) не сходятся с dialogue.txt ({i})")
    return out


def cue(lines, li, word=None, nth=1):
    ws = lines[li]
    if not word: return ws[0]["s"]
    k = 0
    for x in ws:
        if norm(x["w"]).startswith(norm(word)):
            k += 1
            if k == nth: return x["s"]
    sys.exit(f"нет слова «{word}» в реплике {li}")


def captions(lines, subs):
    flat = [dict(x) for l in lines for x in l]
    for src, dst in subs:                                  # числа словами → цифры
        pat = [norm(p) for p in src.split()]
        i = 0
        while i <= len(flat) - len(pat):
            if [norm(x["w"]) for x in flat[i:i + len(pat)]] == pat:
                tail = re.match(r".*?([.,!?:…—]*)$", flat[i + len(pat) - 1]["w"]).group(1)
                flat[i:i + len(pat)] = [{"w": dst + tail, "s": flat[i]["s"], "e": flat[i + len(pat) - 1]["e"], "line": flat[i]["line"]}]
            i += 1
    chunks, cur = [], []
    for x in flat:
        if x["w"] in ("—", "-"): continue
        cur.append(x)
        txt = " ".join(c["w"] for c in cur)
        if len(cur) >= 3 or len(txt) >= 15 or re.search(r"[.!?:]$", x["w"]):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    for i, c in enumerate(chunks):
        nxt = chunks[i + 1][0]["s"] if i + 1 < len(chunks) else c[-1]["e"] + 0.6
        c[0]["cs"], c[0]["ce"] = c[0]["s"], min(nxt, c[-1]["e"] + 0.6)
    return chunks


def draw_caption(d, chunks, t):
    for c in chunks:
        if c[0]["cs"] <= t < c[0]["ce"]:
            words = [re.sub(r"[.,:;]+$", "", x["w"]) for x in c]
            f = font(62)
            sp = d.textlength(" ", font=f)
            ws = [d.textlength(w, font=f) for w in words]
            total = sum(ws) + sp * (len(ws) - 1)
            size = 62 if total <= 980 else int(62 * 980 / total)
            f = font(size); sp = d.textlength(" ", font=f); ws = [d.textlength(w, font=f) for w in words]
            total = sum(ws) + sp * (len(ws) - 1)
            x = W / 2 - total / 2
            k = prog(t, c[0]["cs"], 0.12)
            y = CAP_Y + (1 - k) * 12
            for w, x_w, it in zip(words, ws, c):
                col = COL["yel"] if it["s"] <= t < (it["e"] + 0.05) or (it is c[-1] and t >= it["s"]) else WHITE
                d.text((x, y), w, font=f, fill=col, anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0))
                x += x_w + sp
            return


# ---------- данные ----------
def series(spec):
    rows = json.load(open(spec["file"]))["rows"]
    a, b = ts(spec["from"]), ts(spec["to"]) + 86399
    pts = [(float(r[0]), float(r[4])) for r in rows if a <= float(r[0]) <= b]
    if spec.get("pins"):                               # точные экстремумы (high/low дня), чтобы метка лежала на линии
        for p in spec["pins"]:
            pts.append((ts(p["date"]) + 43200, float(p["price"])))
        pts.sort()
    return pts


def whale_img():
    im = cv2.imread("samples/royal/fx_objects/whale.jpg")[:, :, ::-1].astype(np.float32)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    a = 1 - np.clip((g - np.maximum(r, b) - 25) / 60, 0, 1)
    g2 = np.minimum(g, np.maximum(r, b) + 10); im[..., 1] = np.where(a < 1, g2, g)
    ys, xs = np.where(a > 0.5)
    y0, y1, x0, x1 = ys.min() - 8, ys.max() + 8, xs.min() - 8, xs.max() + 8
    rgba = np.dstack([im, a * 255]).clip(0, 255).astype(np.uint8)[y0:y1, x0:x1]
    return Image.fromarray(rgba, "RGBA")


# ---------- сцены ----------
def title(d, s, col, t, t0):
    k = prog(t, t0, 0.3)
    text(d, (PANEL[0] + 24 - (1 - k) * 30, PANEL[1] + 40), s, 50, COL.get(col, WHITE), alpha=k)


def source(d, s, t, t0):
    text(d, (PANEL[0] + 24, PANEL[3] - 70), s, 26, DIM, "SemiBold", alpha=prog(t, t0, 0.4))


def scene_price(fr, d, sc, t, cx):
    pts = sc["_pts"]; t0 = sc["_t0"]
    x0, y0, x1, y1 = PLOT
    ta, tb = pts[0][0], pts[-1][0]
    vals = [p[1] for p in pts] + [m.get("price", 0) for m in sc.get("marks", []) if m.get("price")]
    lo, hi = min(vals), max(vals); pad = (hi - lo) * 0.12; lo -= pad; hi += pad * 1.3
    X = lambda tt: x0 + (tt - ta) / (tb - ta) * (x1 - x0)
    Y = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0)
    title(d, sc["title"], sc.get("tc", "white"), t, t0)
    # сетка и шкала
    step = next(s for s in (250, 500, 1000, 2000, 2500, 5000, 10000, 20000, 25000, 50000) if (hi - lo) / s <= 5)
    v = math.ceil(lo / step) * step
    gl = prog(t, t0, 0.3)
    while v < hi:
        yy = int(Y(v)); cv2.line(fr, (x0, yy), (x1, yy), tuple(int(BG[i] + (GRID[i] - BG[i]) * gl) for i in range(3)), 2, cv2.LINE_AA)
        text(d, (x1 + 18, yy), num(v), 28, GRAY, "SemiBold", "lm", alpha=gl)
        v += step
    # подписи месяцев
    d0 = dt.datetime.fromtimestamp(ta, dt.timezone.utc); months = []
    m = dt.datetime(d0.year, d0.month, 1, tzinfo=dt.timezone.utc)
    while m.timestamp() <= tb:
        if m.timestamp() >= ta: months.append(m)
        m = dt.datetime(m.year + (m.month == 12), m.month % 12 + 1, 1, tzinfo=dt.timezone.utc)
    stepm = max(1, math.ceil(len(months) / 5))
    multi = d0.year != dt.datetime.fromtimestamp(tb, dt.timezone.utc).year
    for i, mm in enumerate(months[::stepm]):
        lab = MON[mm.month - 1] + (f" {mm.year}" if multi and (i == 0 or mm.month <= stepm) else "")
        lx = max(X(mm.timestamp()), PANEL[0] + 30 + d.textlength(lab, font=font(28, "SemiBold")) / 2)
        text(d, (lx, y1 + 40), lab, 28, GRAY, "SemiBold", "mm", alpha=gl)
    # полосы
    for bd in sc.get("bands", []):
        k = prog(t, bd["_t"], 0.4)
        if k <= 0: continue
        bx0, bx1 = int(X(max(ta, ts(bd["from"])))), int(X(min(tb, ts(bd["to"]) + 86399)))
        c = np.array(COL[bd.get("color", "purple")], np.float32)
        reg = fr[y0:y1, bx0:bx1].astype(np.float32); fr[y0:y1, bx0:bx1] = (reg * (1 - 0.24 * k) + c * 0.24 * k).astype(np.uint8)
        if bd.get("label"):
            ly = y1 - 30 if bd.get("pos") == "bottom" else y0 + 30
            text(d, ((bx0 + bx1) / 2, ly), bd["label"], 34, COL[bd.get("color", "purple")], "ExtraBold", "mm", alpha=k)
    # линия цены: раскрытие по ключевым точкам [(время, дата)]
    keys = sc["_reveal"]
    if t <= keys[0][0]: rt = keys[0][1]
    elif t >= keys[-1][0]: rt = keys[-1][1]
    else:
        for (ka, va), (kb, vb) in zip(keys, keys[1:]):
            if ka <= t <= kb: rt = va + (vb - va) * ease((t - ka) / max(1e-3, kb - ka)) if kb > ka else vb; break
    vis = [p for p in pts if p[0] <= rt]
    if vis and rt < tb and len(vis) < len(pts):
        a, b = pts[len(vis) - 1], pts[len(vis)]
        f = (rt - a[0]) / (b[0] - a[0]); vis = vis + [(rt, a[1] + (b[1] - a[1]) * f)]
    if len(vis) >= 2:
        poly = np.array([[X(p[0]), Y(p[1])] for p in vis], np.float32)
        lc = COL.get(sc.get("line", "white"), WHITE)
        cv2.polylines(fr, [(poly * 4).astype(np.int32)], False, lc, 5, cv2.LINE_AA, shift=2)
        hx, hy = poly[-1]
        if rt < tb - 1:
            cv2.circle(fr, (int(hx * 4), int(hy * 4)), 13 * 4, tuple(int(c * 0.35) for c in lc), -1, cv2.LINE_AA, shift=2)
            cv2.circle(fr, (int(hx * 4), int(hy * 4)), 8 * 4, lc, -1, cv2.LINE_AA, shift=2)
    # метки
    for mk in sc.get("marks", []):
        k = prog(t, mk["_t"], 0.35)
        if k <= 0: continue
        mx, my = X(ts(mk["date"]) + 43200), Y(mk["price"])
        c = COL[mk.get("color", "white")]
        r = 11 * back(k)
        cv2.circle(fr, (int(mx * 4), int(my * 4)), int((r + 7) * 4), tuple(int(v * 0.3) for v in c), -1, cv2.LINE_AA, shift=2)
        cv2.circle(fr, (int(mx * 4), int(my * 4)), int(r * 4), c, -1, cv2.LINE_AA, shift=2)
        pos = mk.get("pos", "above")
        lw = d.textlength(mk["label"], font=font(34)) + 40
        if pos in ("left", "right"):
            lx, ly = (mx - lw / 2 - 30, my) if pos == "left" else (mx + lw / 2 + 30, my)
        else:
            lx, ly = clamp(mx, x0 + lw / 2, x1 - lw / 2 + 60), my + (-62 if pos == "above" else 62)
        pill(d, lx, ly, mk["label"], 34, c, (0, 0, 0) if mk.get("color") in ("yel", "green", "beige", "white") else WHITE,
             pad=(18, 12), alpha=k, scale=0.6 + 0.4 * back(k))
    if sc.get("stamp"):
        stamp(fr, d, sc["stamp"], t)
    source(d, sc.get("source", ""), t, t0)


def stamp(fr, d, st, t):
    k = prog(t, st["_t"], 0.25)
    if k <= 0: return
    s = 1.6 - 0.6 * ease((t - st["_t"]) / 0.25)
    f = font(int(64 * s)); s_txt = st["text"]
    bb = d.textbbox((0, 0), s_txt, font=f, anchor="lt")
    w_, h_ = bb[2] - bb[0] + 60 * s, bb[3] - bb[1] + 44 * s
    im = Image.new("RGBA", (int(w_) + 20, int(h_) + 20), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    c = COL[st.get("color", "red")]
    dd.rounded_rectangle((10, 10, 10 + w_, 10 + h_), radius=int(12 * s), outline=c + (int(255 * k),), width=max(3, int(8 * s)))
    dd.text((10 + w_ / 2, 10 + h_ / 2), s_txt, font=f, fill=c + (int(255 * k),), anchor="mm")
    im = im.rotate(st.get("angle", 8), expand=True, resample=Image.BICUBIC)
    cx, cy = st.get("xy", (560, 1250))
    d._image.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


def scene_counter(fr, d, sc, t, cx):
    t0 = sc["_t0"]; title(d, sc["title"], sc.get("tc", "green"), t, t0)
    if sc.get("icon") == "whale":
        k = prog(t, t0, 0.4); im = cx["whale"]
        w_ = int(360 * (0.7 + 0.3 * back(k))); h_ = int(im.height * w_ / im.width)
        bob = math.sin(t * 2.2) * 8
        if k > 0:
            ii = im.resize((w_, h_), Image.LANCZOS)
            if k < 1: ii.putalpha(ii.getchannel("A").point(lambda v: int(v * k)))
            d._image.paste(ii, (int(W / 2 - w_ / 2), int(1000 - h_ / 2 + bob)), ii)
    ta = sc["_tv"]; k = ease((t - ta) / sc.get("dur", 1.3)) if t >= ta else 0
    if t >= ta:
        v = sc["value"] * k
        text(d, (W / 2, 1230), sc.get("prefix", "") + num(v), 150, COL[sc.get("vc", "green")], anchor="mm")
        text(d, (W / 2, 1345), sc.get("unit", ""), 56, WHITE, "ExtraBold", "mm", alpha=prog(t, ta, 0.4))
    y = 1480
    for ln in sc.get("lines", []):
        kk = prog(t, ln["_t"], 0.3)
        if kk > 0: pill(d, W / 2, y + (1 - kk) * 20, ln["text"], 56, COL[ln.get("bg", "beige")] if ln.get("bg") else (34, 34, 34),
                        COL.get(ln.get("color", "white")), alpha=kk)
        y += 120
    source(d, sc.get("source", ""), t, t0)


def scene_define(fr, d, sc, t, cx):
    t0 = sc["_t0"]
    k = prog(t, t0, 0.45); im = cx["whale"]
    w_ = int(520 * (0.6 + 0.4 * back(k))); h_ = int(im.height * w_ / im.width); bob = math.sin(t * 2.2) * 10
    if k > 0:
        ii = im.resize((w_, h_), Image.LANCZOS)
        d._image.paste(ii, (int(W / 2 - w_ / 2), int(1060 - h_ / 2 + bob)), ii)
    kb = prog(t, t0 + 0.25, 0.35)
    text(d, (W / 2, 1370 + (1 - kb) * 20), sc["big"], 140, WHITE, anchor="mm", alpha=kb)
    y = 1500
    for ln in sc.get("lines", []):
        kk = prog(t, ln["_t"], 0.3)
        text(d, (W / 2, y + (1 - kk) * 16), ln["text"], ln.get("size", 54), COL.get(ln.get("color", "white")),
             ln.get("w", "ExtraBold"), "mm", alpha=kk)
        y += ln.get("size", 54) + 34
    source(d, sc.get("source", ""), t, t0)


def scene_bars(fr, d, sc, t, cx):
    t0 = sc["_t0"]; title(d, sc["title"], sc.get("tc", "white"), t, t0)
    bars = sc["bars"]; n = len(bars)
    mx = max(abs(b["value"]) for b in bars) / 0.85
    zy = sc.get("zero_y", 1300); hmax = 300
    bw, gap = 250, 140
    x = W / 2 - (n * bw + (n - 1) * gap) / 2
    gl = prog(t, t0, 0.3)
    cv2.line(fr, (PLOT[0], zy), (PLOT[2] + 120, zy), tuple(int(BG[i] + (90 - BG[i]) * gl) for i in range(3)), 3, cv2.LINE_AA)
    for b in bars:
        k = ease((t - b["_t"]) / 0.6) if t >= b["_t"] else 0
        c = COL[b.get("color", "white")]
        hh = abs(b["value"]) / mx * hmax * k
        if k > 0:
            if b["value"] >= 0: cv2.rectangle(fr, (int(x), int(zy - hh)), (int(x + bw), zy), c, -1)
            else: cv2.rectangle(fr, (int(x), zy), (int(x + bw), int(zy + hh)), c, -1)
            ty = zy - hh - 50 if b["value"] >= 0 else zy + hh + 50
            text(d, (x + bw / 2, ty), b["text"], 48, c, anchor="mm", alpha=prog(t, b["_t"] + 0.35, 0.3))
            if b.get("note"):
                ny = ty - 52 if b["value"] >= 0 else ty + 48
                text(d, (x + bw / 2, ny), b["note"], 34, c, "Bold", "mm", alpha=prog(t, b["_t"] + 0.5, 0.3))
        ly = zy + 50 if b["value"] >= 0 else zy - 46
        text(d, (x + bw / 2, ly), b["label"], 36, WHITE, "ExtraBold", "mm", alpha=prog(t, b["_t"] - 0.15, 0.3) if b.get("_t") else gl)
        x += bw + gap
    if sc.get("foot"): text(d, (W / 2, PANEL[3] - 130), sc["foot"], 28, GRAY, "SemiBold", "mm", alpha=gl)
    source(d, sc.get("source", ""), t, t0)


def scene_rows(fr, d, sc, t, cx):
    t0 = sc["_t0"]
    if sc.get("title"): title(d, sc["title"], sc.get("tc", "white"), t, t0)
    y = sc.get("y", 1080)
    for r in sc["rows"]:
        k = prog(t, r["_t"], 0.3)
        if r.get("arrow"):
            text(d, (W / 2, y), r["arrow"], 90, WHITE, anchor="mm", alpha=k); y += r.get("h", 110); continue
        if r.get("bg"):
            pill(d, W / 2, y, r["text"], r.get("size", 66), COL[r["bg"]], COL.get(r.get("color", "white")), alpha=k, scale=0.7 + 0.3 * back(k))
        else:
            for i, part in enumerate(r["text"].split("\n")):
                text(d, (W / 2, y + i * (r.get("size", 58) + 14) + (1 - k) * 16), part, r.get("size", 58), COL.get(r.get("color", "white")),
                     r.get("w", "Black"), "mm", alpha=k)
            y += (r.get("size", 58) + 14) * (r["text"].count("\n"))
        y += r.get("h", 150)
    source(d, sc.get("source", ""), t, t0)


def scene_cta(fr, d, sc, t, cx):
    t0 = sc["_t0"]; im = cx["whale"]
    k = prog(t, t0, 0.45); w_ = int(460 * (0.6 + 0.4 * back(k))); h_ = int(im.height * w_ / im.width); bob = math.sin(t * 2.4) * 12
    if k > 0:
        ii = im.resize((w_, h_), Image.LANCZOS); d._image.paste(ii, (int(W / 2 - w_ / 2), int(1060 - h_ / 2 + bob)), ii)
    kb = prog(t, sc["_tb"], 0.3)
    pulse = 1 + 0.04 * math.sin(max(0, t - sc["_tb"]) * 6) if kb >= 1 else 0.7 + 0.3 * back(kb)
    pill(d, W / 2, 1390, sc["button"], 72, COL["red"], WHITE, pad=(54, 26), alpha=kb, scale=pulse)
    kk = prog(t, sc["_ts"], 0.3)
    for i, part in enumerate(sc["sub"].split("\n")):
        text(d, (W / 2, 1540 + i * 66), part, 50, COL["beige"], "ExtraBold", "mm", alpha=kk)


SCENES = {"price": scene_price, "counter": scene_counter, "define": scene_define, "bars": scene_bars, "rows": scene_rows, "cta": scene_cta}


def at_fn(lines):
    """"at": [реплика] | [реплика, "слово"] | [реплика, "слово", N] | [реплика, +сек] → секунды."""
    def at(spec):
        li = spec[0]
        if len(spec) == 1: return 0.0 if li == 0 else cue(lines, li) - 0.08
        if isinstance(spec[1], (int, float)): return cue(lines, li) + spec[1]
        return cue(lines, li, spec[1], spec[2] if len(spec) > 2 else 1) - 0.03
    return at


def mix_audio(ep, plan, sfx_events, dur, out_wav):
    """Озвучка + звуки монтажа (pipeline/mk/sfx.py: семплы CC0, громкость относительно голоса)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "mk"))
    import sfx
    v = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ep, plan["audio"]), "-ac", "1", "-ar", str(sfx.SR), "-f", "f32le", "-"],
                       capture_output=True, check=True).stdout
    v = np.frombuffer(v, np.float32)
    n = int(dur * sfx.SR); voice = np.zeros(n, np.float32); voice[:min(n, len(v))] = v[:n]
    st = np.stack([voice, voice], 1) + sfx.render(sfx_events, dur, plan.get("sfx_db", 0.0))[:n]
    sfx.write_wav(out_wav, st)
    return out_wav


def resolve(ep, plan, lines):
    end = lines[-1][-1]["e"] + 0.5
    sc_list = plan["scenes"]
    for sc in sc_list:
        st = sc["start"]; li, w = (st, None) if isinstance(st, int) else (st[0], st[1])
        sc["_line"] = li; sc["_t0"] = cue(lines, li, w) - (0.12 if w is None else 0.05)
    sc_list[0]["_t0"] = 0.0
    for a, b in zip(sc_list, sc_list[1:]): a["_t1"] = b["_t0"]
    sc_list[-1]["_t1"] = end

    def at(sc, spec, default):
        if spec is None: return default
        if isinstance(spec, (int, float)): return sc["_t0"] + spec
        if isinstance(spec, list): return cue(lines, spec[0], spec[1])
        return cue(lines, sc["_line"], spec)
    for sc in sc_list:
        for key in ("bands", "marks", "lines", "rows", "bars"):
            for it in sc.get(key, []): it["_t"] = at(sc, it.get("at"), sc["_t0"] + 0.3)
        if sc["type"] == "price":
            sc["_pts"] = series(sc["series"])
            rv = sc.get("reveal")
            if rv: sc["_reveal"] = [(at(sc, a, sc["_t0"]), ts(d_) + 43200) for a, d_ in rv]
            else: sc["_reveal"] = [(sc["_t0"] + 0.15, sc["_pts"][0][0]), (sc["_t0"] + sc.get("draw", 1.6), sc["_pts"][-1][0])]
            if sc.get("stamp"): sc["stamp"]["_t"] = at(sc, sc["stamp"].get("at"), sc["_t0"])
        if sc["type"] == "counter": sc["_tv"] = at(sc, sc.get("at"), sc["_t0"] + 0.4)
        if sc["type"] == "cta": sc["_tb"] = at(sc, sc.get("at_button"), sc["_t0"] + 0.3); sc["_ts"] = at(sc, sc.get("at_sub"), sc["_t0"] + 0.9)
    return end


def host_frames(src, n, offset=0.0):
    """Генератор кадров окна ведущего: видео (ffmpeg) или фото с медленным наездом."""
    w_, h_ = HOST[2] - HOST[0], HOST[3] - HOST[1]
    if src.lower().endswith((".jpg", ".jpeg", ".png")):
        im = cv2.imread(src)[:, :, ::-1]; ih, iw = im.shape[:2]
        for i in range(n):
            z = 1.0 + 0.05 * i / max(1, n - 1)
            cw, ch = iw / z, ih / z; x0, y0 = (iw - cw) / 2, (ih - ch) / 2
            M = np.array([[w_ / cw, 0, -x0 * w_ / cw], [0, h_ / ch, -y0 * h_ / ch]], np.float32)
            yield cv2.warpAffine(im, M, (w_, h_), flags=cv2.INTER_AREA)
    else:
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{offset:.3f}", "-i", src, "-vf", f"fps={FPS},scale={w_}:{h_}:force_original_aspect_ratio=increase,crop={w_}:{h_}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        last = np.zeros((h_, w_, 3), np.uint8)
        for _ in range(n):
            b = p.stdout.read(w_ * h_ * 3)
            if len(b) == w_ * h_ * 3: last = np.frombuffer(b, np.uint8).reshape(h_, w_, 3)
            yield last
        p.kill()


def host_mask():
    w_, h_ = HOST[2] - HOST[0], HOST[3] - HOST[1]
    m = Image.new("L", (w_ * 4, h_ * 4), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w_ * 4 - 1, h_ * 4 - 1), radius=36 * 4, fill=255)
    return (np.asarray(m.resize((w_, h_), Image.LANCZOS)).astype(np.float32) / 255)[..., None]


def render(ep, out, host=None, stills=None, frames=None):
    plan = json.load(open(os.path.join(ep, "plan.json")))
    lines = load_words(ep, plan)
    story = None
    if plan.get("chart"):                                   # режим образца: снизу весь ролик один график
        from vanya_chart import ChartStory
        story = ChartStory(plan["chart"], at_fn(lines)); end = lines[-1][-1]["e"] + 0.5
    else:
        end = resolve(ep, plan, lines)
    chunks = captions(lines, plan.get("subs", []))
    cx = {"whale": whale_img()}
    n = int(end * FPS) + 1
    base = np.zeros((H, W, 3), np.uint8); base[:] = BG
    mask = host_mask(); hx0, hy0, hx1, hy1 = HOST
    sel = set(int(s * FPS) for s in stills) if stills else None
    hsrc = host or plan.get("heygen") if (host or os.path.exists(os.path.join(ep, plan.get("heygen", "-")))) else plan["host"]
    if hsrc and not os.path.isabs(hsrc) and os.path.exists(os.path.join(ep, hsrc)): hsrc = os.path.join(ep, hsrc)
    print("ведущий:", hsrc, "сдвиг", plan.get("host_offset", 0), flush=True)
    hosts = host_frames(hsrc, n, plan.get("host_offset", 0.0))
    enc = None
    audio = os.path.join(ep, plan["audio"])
    if not stills and story and story.sfx and not plan.get("no_sfx"):
        audio = mix_audio(ep, plan, story.sfx, n / FPS, out + ".mix.wav")
        print("звуки:", {k: sum(1 for e in story.sfx if e["k"] == k) for k in {e["k"] for e in story.sfx}}, flush=True)
    if not stills:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
                                "-crf", "18", "-pix_fmt", "yuv420p", "-af", f"apad,volume={plan.get('mix_gain_db', 0)}dB,alimiter=limit=0.891:level=disabled", "-c:a", "aac", "-b:a", "192k", "-t", f"{n / FPS:.3f}",
                                "-movflags", "+faststart", out],
                               stdin=subprocess.PIPE)
    for i in range(n):
        hf = next(hosts)
        if sel is not None and i not in sel: continue
        t = i / FPS
        fr = base.copy()
        reg = fr[hy0:hy1, hx0:hx1].astype(np.float32)
        fr[hy0:hy1, hx0:hx1] = (reg * (1 - mask) + hf.astype(np.float32) * mask).astype(np.uint8)
        if story:
            story.draw(fr, _Deferred(MEASURE), t, text, font)
        else:
            sc = next(s for s in plan["scenes"] if s["_t0"] <= t < s["_t1"] or s is plan["scenes"][-1])
            # фигуры рисует cv2 прямо по массиву, текст и картинки PIL ставятся в очередь и кладутся поверх
            SCENES[sc["type"]](fr, _Deferred(MEASURE), sc, t, cx)
        img = Image.fromarray(fr); d2 = ImageDraw.Draw(img)
        _DEFERRED.flush(d2, img)
        draw_caption(d2, chunks, t)
        k = 1.0 if story else (prog(t, sc["_t0"], 0.18) if sc is not plan["scenes"][0] else 1.0)     # мягкий вход сцены
        res = np.asarray(img).copy()
        if k < 1:
            py0 = PANEL[1]; res[py0:] = (res[py0:].astype(np.float32) * k + np.array(BG, np.float32) * (1 - k)).astype(np.uint8)
        if enc: enc.stdin.write(res.tobytes())
        else: Image.fromarray(res).save(f"{out}_{t:05.2f}.jpg", quality=90)
    if enc:
        enc.stdin.close(); enc.wait()
        if audio.endswith(".mix.wav"): os.remove(audio)


class _Q:
    """Очередь PIL-вызовов: cv2 рисует фигуры по массиву, текст и картинки кладутся поверх после фигур."""
    def __init__(self): self.ops = []
    def flush(self, d, img):
        for kind, a, kw in self.ops:
            if kind == "paste": img.paste(*a, **kw)
            else: getattr(d, kind)(*a, **kw)
        self.ops = []


_DEFERRED = _Q()
MEASURE = ImageDraw.Draw(Image.new("RGB", (8, 8)))


class _Deferred:
    def __init__(self, d): self._d = d; self._image = _ImgProxy()
    def text(self, *a, **kw): _DEFERRED.ops.append(("text", a, kw))
    def rounded_rectangle(self, *a, **kw): _DEFERRED.ops.append(("rounded_rectangle", a, kw))
    def textbbox(self, *a, **kw): return self._d.textbbox(*a, **kw)
    def textlength(self, *a, **kw): return self._d.textlength(*a, **kw)


class _ImgProxy:
    def paste(self, *a, **kw): _DEFERRED.ops.append(("paste", a, kw))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ep"); ap.add_argument("out")
    ap.add_argument("--host"); ap.add_argument("--stills")
    a = ap.parse_args()
    render(a.ep, a.out, a.host, [float(x) for x in a.stills.split(",")] if a.stills else None)
