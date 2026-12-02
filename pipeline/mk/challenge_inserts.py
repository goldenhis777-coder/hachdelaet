"""Вставки на белом фоне для №4 (фирменный стиль: светлый фон с паттерном «РЫНКИ», белые карточки с тенью, жирный чёрный,
акцент жёлтый). Каждая вставка — короткий mp4 без звука (кроме главы — у неё «вжух»), анимация по времени внутри клипа.

    import challenge_inserts as I; I.render(I.curve(8, ...), dur, "out.mp4")

Типы: chapter (карточка части дня), clock («4 часа без сигнала»), be (схема безубытка в №3), curve (кривая депозита до сделки N),
cheat (шпаргалка «когда закрываю сам»), tiles (итог дня, 12 плиток), bars (правило «не пошла»), volume (объём ×30 и ×15),
lever (плечо). Все цифры — из episodes/markets_04/trades_live.json."""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw
sys.path[:0] = [os.path.dirname(__file__), os.path.dirname(os.path.dirname(__file__))]
from brand_mock import background, card, F, W, H, INK, YEL, RED, GRN, GREY, ease_out

FPS = 30; WHITE = (255, 255, 255)
_BG = None
def BG():
    global _BG
    if _BG is None: _BG = background("РЫНКИ")
    return _BG.copy()

TR = json.load(open(os.path.join(os.path.dirname(__file__), "../../episodes/markets_04/trades_live.json")))["trades"]
DEPS = [1000.0] + [t["dep_after"] for t in TR]
nm = lambda v, d=2: f"{v:,.{d}f}".replace(",", " ").replace(".", ",")
cl = lambda u: max(0.0, min(1.0, u))
eo = lambda u: ease_out(cl(u))


def render(fn, dur, out, audio=None):
    """fn(t) → PIL.Image (RGB/RGBA 1920×1080); пишет mp4 (yuv420p, 30 к/с); audio — события sfx [(t, kind)]."""
    n = int(round(dur * FPS)); tmpv = out + ".v.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmpv if audio else out], stdin=subprocess.PIPE)
    for j in range(n): enc.stdin.write(fn(j / FPS).convert("RGB").tobytes())
    enc.stdin.close(); enc.wait()
    if audio:
        import sfx as SX
        st = SX.render([{"t": t, "k": k} for t, k in audio], dur); SX.write_wav(out + ".a.wav", st[: int(dur * SX.SR)])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-i", out + ".a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-ac", "2", "-shortest", out], check=True)
        os.remove(tmpv); os.remove(out + ".a.wav")
    return out


def pop_text(d, xy, text, font, fill, t, t0, anchor="mm", dy=24):
    u = eo((t - t0) / 0.3)
    if u <= 0: return
    a = int(255 * u); x, y = xy; d.text((x, y + dy * (1 - u)), text, font=font, fill=tuple(fill[:3]) + (a,), anchor=anchor)


def plate(d, cx, cy, text, font, fill, fg, t, t0, pad=40, h=None):
    u = eo((t - t0) / 0.3)
    if u <= 0: return
    tw = d.textlength(text, font=font) + 2 * pad; hh = h or int(font.size * 1.7); a = int(255 * u); s = 0.9 + 0.1 * u
    d.rounded_rectangle((cx - tw * s / 2, cy - hh * s / 2, cx + tw * s / 2, cy + hh * s / 2), hh // 2, fill=tuple(fill[:3]) + (a,))
    d.text((cx, cy), text, font=font, fill=tuple(fg[:3]) + (a,), anchor="mm")


# ---------------- карточка части дня ----------------
def chapter(title, sub):
    base = BG(); card(base, (460, 300, 1460, 780))
    base = base.convert("RGB")
    def fn(t):
        im = base.copy(); d = ImageDraw.Draw(im, "RGBA")
        u = eo(t / 0.35); f = F(int(150 + 40 * u), 900)
        d.text((960, 470), title, font=f, fill=INK + (int(255 * u),), anchor="mm")
        plate(d, 960, 645, sub, F(50, 900), YEL, INK, t, 0.3)
        return im
    return fn


# ---------------- «4 часа без сигнала» ----------------
def clock(t_end):
    base = BG(); card(base, (300, 250, 1620, 830)); cx, cy, r = 620, 540, 175
    base = base.convert("RGB")
    def fn(t):
        im = base.copy(); d = ImageDraw.Draw(im, "RGBA"); u = cl(t / max(0.5, t_end - 0.4))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=14)
        for k in range(12):
            a = k * math.pi / 6; d.line((cx + (r - 30) * math.sin(a), cy - (r - 30) * math.cos(a), cx + (r - 14) * math.sin(a), cy - (r - 14) * math.cos(a)), fill=INK, width=6)
        mins = 17 * 60 + 5 + u * (21 * 60 - (17 * 60 + 5))          # 17:05 → 21:00
        am = (mins % 60) / 60 * 2 * math.pi; ah = ((mins / 60) % 12) / 12 * 2 * math.pi
        d.line((cx, cy, cx + 105 * math.sin(ah), cy - 105 * math.cos(ah)), fill=INK, width=16)
        d.line((cx, cy, cx + 150 * math.sin(am), cy - 150 * math.cos(am)), fill=RED, width=10)
        d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=INK)
        d.text((1200, 430), f"{int(mins // 60):02d}:{int(mins % 60):02d}", font=F(130, 900), fill=INK, anchor="mm")
        pop_text(d, (1200, 560), "4 часа без сигнала", F(60, 900), INK, t, 0.3)
        pop_text(d, (1200, 640), "ни одной формации по правилам", F(42, 700), GREY, t, 0.6)
        return im
    return fn


# ---------------- схема безубытка (№3: «не хватило цента») ----------------
def be(t_up, t_be, t_no):
    base = BG(); card(base, (200, 140, 1720, 940)); d0 = ImageDraw.Draw(base)
    d0.text((280, 220), "БЕЗУБЫТОК", font=F(70, 900), fill=INK, anchor="lm")
    ys = {"ТЕЙК": 330, "+1 стоп": 500, "ВХОД": 680, "СТОП": 850}
    for name, y in ys.items():
        c = GRN if name == "ТЕЙК" else RED if name == "СТОП" else INK if name == "ВХОД" else (150, 150, 158)
        if name == "+1 стоп":
            for xx in range(430, 1290, 34): d0.line((xx, y, xx + 18, y), fill=c, width=4)
        else: d0.line((430, y, 1290, y), fill=c, width=6)
        d0.text((405, y), name, font=F(40, 900), fill=c, anchor="rm")
    path = [(470, 680), (560, 640), (640, 655), (730, 590), (820, 560), (900, 575), (980, 520), (1040, 512)]   # чуть-чуть не до +1 стоп
    back = [(1040, 512), (1110, 560), (1180, 640), (1250, 720)]
    def lerp_path(p, u):
        if u <= 0: return p[:1]
        segs = len(p) - 1; k = min(segs - 1, int(u * segs)); f = u * segs - k
        return p[:k + 1] + [(p[k][0] + (p[k + 1][0] - p[k][0]) * f, p[k][1] + (p[k + 1][1] - p[k][1]) * f)]
    base = base.convert("RGB")
    def fn(t):
        im = base.copy(); d = ImageDraw.Draw(im, "RGBA")
        pts = lerp_path(path, cl(t / max(0.4, t_up)))
        if len(pts) > 1: d.line(pts, fill=INK, width=9, joint="curve")
        x, y = pts[-1]; d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=YEL, outline=INK, width=4)
        if t >= t_up: pop_text(d, (1040, 470), "не хватило цента", F(36, 900), RED, t, t_up, dy=10)
        if t >= t_be:                                                     # по правилам стоп переехал бы на вход
            u = eo((t - t_be) / 0.5); yy = 850 - (850 - 690) * u; a = int(255 * (0.45 if t >= t_no else 1.0))
            d.line((1180, 850, 1180, yy + 20), fill=RED + (a,), width=10); d.polygon([(1155, yy + 25), (1205, yy + 25), (1180, yy - 8)], fill=RED + (a,))
            plate(d, 1500, 690, "стоп → на вход", F(40, 900), YEL, INK, t, t_be)
        if t >= t_no:
            bpts = lerp_path(back, cl((t - t_no) / 0.6)); d.line(bpts, fill=RED, width=9)
            plate(d, 1500, 820, "НЕ ДАЛА", F(56, 900), RED, WHITE, t, t_no)
        return im
    return fn


# ---------------- кривая депозита до сделки N ----------------
def curve(n_upto, label, label_color=RED):
    base = BG(); card(base, (140, 120, 1780, 960)); d0 = ImageDraw.Draw(base)
    d0.text((220, 200), f"ДЕПОЗИТ ПОСЛЕ {n_upto} СДЕЛОК", font=F(64, 900), fill=INK, anchor="lm")
    x0, x1, y0, y1 = 270, 1660, 330, 860; lo, hi = 880, 1080
    X = lambda i: x0 + (x1 - x0) * i / 12; Y = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)
    for v in (900, 950, 1000, 1050):
        d0.line((x0, Y(v), x1, Y(v)), fill=(225, 225, 230), width=2); d0.text((x0 - 20, Y(v)), f"{v}", font=F(30, 700), fill=GREY, anchor="rm")
    for xx in range(x0, x1, 30): d0.line((xx, Y(1000), xx + 16, Y(1000)), fill=(150, 150, 158), width=3)
    d0.text((x1, Y(1000) - 26), "старт 1000 $", font=F(30, 800), fill=GREY, anchor="rm")
    pts = [(X(i), Y(v)) for i, v in enumerate(DEPS)]
    base = base.convert("RGB")
    def fn(t):
        im = base.copy(); d = ImageDraw.Draw(im, "RGBA"); u = cl(t / 1.2) * n_upto
        k = int(u); f = u - k; sh = pts[:k + 1]
        if k < n_upto: sh = sh + [(pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f)]
        if len(sh) > 1: d.line(sh, fill=INK, width=9, joint="curve")
        for i in range(min(k, n_upto) + 1):
            c = INK if i == 0 else GRN if DEPS[i] > DEPS[i - 1] else RED; x, y = pts[i]; d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=c)
        if t >= 1.25:
            x, y = pts[n_upto]; fnt = F(42, 900); tw = d.textlength(label, font=fnt) + 60
            xc, yc = 1720 - tw / 2, 285; u2 = eo((t - 1.25) / 0.3)                 # подпись — справа от заголовка, линия к точке
            ex, ey = x, y - 20 if y > 245 else y + 20
            for k_ in range(0, 40):
                a0_, a1_ = k_ / 40, (k_ + 0.5) / 40
                if a1_ <= u2: d.line((xc + (ex - xc) * a0_, yc + 45 + (ey - yc - 45) * a0_, xc + (ex - xc) * a1_, yc + 45 + (ey - yc - 45) * a1_), fill=label_color, width=4)
            d.rounded_rectangle((xc - tw / 2, yc - 45, xc + tw / 2, yc + 45), 26, fill=label_color + (int(255 * u2),))
            d.text((xc, yc), label, font=fnt, fill=(INK if label_color == YEL else WHITE) + (int(255 * u2),), anchor="mm")
            r = 13 + 8 * abs(math.sin((t - 1.25) * 4)); d.ellipse((x - r, y - r, x + r, y + r), outline=label_color, width=5)
        return im
    return fn


# ---------------- шпаргалка «когда закрываю сам» ----------------
def cheat(t1, t2, t3):
    base = BG(); card(base, (220, 170, 1700, 910)); d0 = ImageDraw.Draw(base)
    d0.text((300, 260), "КОГДА ЗАКРЫВАЮ САМ", font=F(66, 900), fill=INK, anchor="lm")
    rows = [("1", "Упёрлись в круглое или хай/лой суток — и не пробили", "фиксирую"),
            ("2", "Прошла на размер стопа → стоп в безубыток", "свеча против — выхожу"),
            ("3", "За 30 минут не пошла и я в минусе", "выхожу, стоп не жду")]
    base = base.convert("RGB")
    def fn(t):
        im = base.copy(); d = ImageDraw.Draw(im, "RGBA")
        for i, (nmb, a_, b_) in enumerate(rows):
            t0 = (t1, t2, t3)[i]; u = eo((t - t0) / 0.35)
            if u <= 0: continue
            y = 400 + i * 165; al = int(255 * u); x = 300 - 40 * (1 - u)
            d.ellipse((x, y - 40, x + 80, y + 40), fill=YEL + (al,)); d.text((x + 40, y), nmb, font=F(46, 900), fill=INK + (al,), anchor="mm")
            d.text((x + 115, y - 22), a_, font=F(40, 800), fill=INK + (al,), anchor="lm")
            d.text((x + 115, y + 30), "→ " + b_, font=F(40, 900), fill=(GRN if i == 0 else RED) + (al,), anchor="lm")
        return im
    return fn


# ---------------- итог дня: 12 плиток ----------------
def tiles():
    base = BG(); d0 = ImageDraw.Draw(base); d0.text((960, 130), "ИТОГ: 4 В ПЛЮС, 8 В МИНУС", font=F(70, 900), fill=INK, anchor="mm")
    cards_ = []
    for i, t_ in enumerate(TR):
        c, r_ = i % 6, i // 6; x, y = 150 + c * 275, 250 + r_ * 300
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); card(lay, (x, y, x + 245, y + 260), radius=26); d = ImageDraw.Draw(lay)
        pos = t_["pnl"] > 0; col = GRN if pos else RED
        d.rounded_rectangle((x, y, x + 245, y + 70), 26, fill=col); d.rectangle((x, y + 40, x + 245, y + 70), fill=col)
        d.text((x + 122, y + 36), f"№{t_['n']}", font=F(40, 900), fill=WHITE, anchor="mm")
        d.text((x + 122, y + 125), f"{t_['coin']} {'лонг' if t_['side'] == 'long' else 'шорт'}", font=F(36, 800), fill=INK, anchor="mm")
        d.text((x + 122, y + 195), ("+" if pos else "−") + nm(abs(t_["pnl"])) + " $", font=F(44, 900), fill=col, anchor="mm")
        cards_.append(lay)
    base = base.convert("RGB")
    def fn(t):
        im = base.copy()
        for i, lay in enumerate(cards_):
            u = eo((t - 0.15 * i) / 0.25)
            if u <= 0: continue
            if u < 1: lay = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), lay, u)
            im.paste(lay, (0, 0), lay)
        d = ImageDraw.Draw(im, "RGBA"); plate(d, 960, 935, "1 000 $ → 934,62 $", F(64, 900), YEL, INK, t, 0.15 * 12 + 0.2, h=110)
        return im
    return fn


# ---------------- правило «не пошла»: −135 против −399 ----------------
def bars(t_saved):
    base = BG(); card(base, (300, 120, 1620, 960)); d0 = ImageDraw.Draw(base)
    d0.text((960, 210), "5 СДЕЛОК «НЕ ПОШЛА — ВЫХОЖУ»", font=F(60, 900), fill=INK, anchor="mm")
    base = base.convert("RGB")
    def fn(t):
        im = base.copy(); d = ImageDraw.Draw(im, "RGBA"); by = 380
        for j, (lab, v, c) in enumerate([("по правилу", 134.62, INK), ("ждал бы стоп", 398.83, RED)]):
            x = 470 + j * 380; u = eo((t - 0.2 - 0.4 * j) / 0.8); h_ = v * 1.15 * u
            d.text((x + 130, by - 40), lab, font=F(36, 800), fill=GREY, anchor="mm")
            if h_ > 2: d.rounded_rectangle((x, by, x + 260, by + h_), 20, fill=c)
            if u > 0.05: d.text((x + 130, by + h_ + 50), f"−{nm(v * u)} $", font=F(52, 900), fill=c, anchor="mm")
        plate(d, 1360, 620, "+264 $ сберёг", F(50, 900), GRN, WHITE, t, t_saved, h=110)
        return im
    return fn


# ---------------- объём ×30 и ×15 — оба минус ----------------
def volume(t_both, t_note):
    base = BG(); d0 = ImageDraw.Draw(base); d0.text((960, 170), "САМЫЕ БОЛЬШИЕ ВСПЛЕСКИ ОБЪЁМА", font=F(66, 900), fill=INK, anchor="mm")
    items = [(12, "×30", "BTC лонг · сделка №12"), (5, "×15", "SOL шорт · сделка №5")]
    lays = []
    for i, (n, vx, sub) in enumerate(items):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); x = 260 + i * 720; card(lay, (x, 290, x + 680, 790)); d = ImageDraw.Draw(lay)
        d.text((x + 340, 430), vx, font=F(170, 900), fill=INK, anchor="mm"); d.text((x + 340, 560), sub, font=F(40, 800), fill=GREY, anchor="mm")
        lays.append((lay, x, TR[n - 1]["pnl"]))
    base = base.convert("RGB")
    def fn(t):
        im = base.copy()
        for i, (lay, x, pnl) in enumerate(lays):
            u = eo((t - 0.3 * i) / 0.35)
            if u > 0: L_ = lay if u >= 1 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), lay, u); im.paste(L_, (0, 0), L_)
        d = ImageDraw.Draw(im, "RGBA")
        for i, (lay, x, pnl) in enumerate(lays): plate(d, x + 340, 690, f"−{nm(abs(pnl))} $", F(60, 900), RED, WHITE, t, t_both + 0.2 * i, h=100)
        plate(d, 960, 900, "огромный объём на пробое — не гарантия", F(46, 900), YEL, INK, t, t_note, h=96)
        return im
    return fn


# ---------------- плечо: −6,5 $ против −65 $ ----------------
def lever(t_x10, t_note):
    tot = DEPS[-1] - 1000.0
    base = BG(); card(base, (300, 120, 1620, 960)); d0 = ImageDraw.Draw(base)
    d0.text((960, 210), "ТОТ ЖЕ ДЕНЬ", font=F(64, 900), fill=INK, anchor="mm")
    base = base.convert("RGB")
    def fn(t):
        im = base.copy(); d = ImageDraw.Draw(im, "RGBA"); by = 330
        for j, (lab, v, c, t0) in enumerate([("без плеча", tot / 10, INK, 0.2), ("плечо ×10", tot, RED, t_x10)]):
            x = 470 + j * 380; u = eo((t - t0) / 0.7); h_ = abs(v) * 5.4 * u
            d.text((x + 130, by - 40), lab, font=F(40, 900), fill=GREY if j == 0 else RED, anchor="mm")
            if h_ > 2: d.rounded_rectangle((x, by, x + 260, by + h_), 20, fill=c)
            if u > 0.05: d.text((x + 130, by + h_ + 50), f"≈ −{nm(abs(v) * u, 1)} $" if j == 0 else f"−{nm(abs(v) * u)} $", font=F(52, 900), fill=c, anchor="mm")
        plate(d, 960, 880, "плечо умножает всё: и плюс, и минус", F(46, 900), YEL, INK, t, t_note, h=96)
        return im
    return fn


def veo_framed(clip, start, dur, out):
    """Veo-сценка в фирменной жёлтой обводке (сразу готовая, без «въезда» — владелец 29.11), фон — размытый тёмный тот же кадр."""
    import brand_anim as A, scene_frames as SF
    frs = A.clip_frames(clip, start, dur + 0.1)
    return render(lambda t: SF.v_yellow(frs[min(len(frs) - 1, int(t * 24))]), dur, out)
