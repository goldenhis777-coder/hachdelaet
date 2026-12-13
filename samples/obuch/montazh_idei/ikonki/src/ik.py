"""Идея «иконки у плеча Макса»: 3 варианта материала на одних и тех же кусках выпуска 2."""
import sys, os, subprocess, math
sys.path.insert(0, "/tmp/mi")
from vid import *
import iv1

IK = f"{OUT}/ikonki"; os.makedirs(IK, exist_ok=True); os.makedirs(f"{IK}/kadry", exist_ok=True)
VN = {"A": "А", "B": "Б", "C": "В"}
VDESC = {"A": "глянец: золото и бирюза, студийный свет", "B": "матовый clay, мягкие пастельные цвета", "C": "стекло с цветным свечением"}
ICOL = {"coin": (245, 170, 40), "down": RED, "shield": TEAL, "calc": VIOLET, "lever": TEAL, "time": TEAL, "piggy": GREEN, "check": GREEN}

CHUNKS = [(27.0, 37.5), (104.0, 108.5), (288.5, 293.0), (417.5, 421.5), (587.5, 591.5), (717.5, 722.0), (728.8, 732.6)]
EVENTS = [  # (иконка, начало = слово, конец, слово под иконкой или None)
    ("coin", 27.06, 29.6, None), ("down", 34.85, 37.0, None), ("shield", 105.16, 107.5, None), ("lever", 290.09, 292.5, None),
    ("check", 418.64, 420.9, "ПРАВИЛО"), ("calc", 588.97, 591.2, "ФОРМУЛА"), ("piggy", 719.49, 721.7, "ПОПОЛНЕНИЯ"), ("time", 729.85, 732.2, "ГОД")]
SCALE = 0.95            # спрайт 360 → иконка ~200 px


_SPR = {}


def sprite(var, icon, k):
    if var == "C" and k % 2 == 1 and k != 11: k -= 1          # стекло отрендерено через кадр
    key = (var, icon, k)
    if key not in _SPR:
        _SPR[key] = Image.open(f"/tmp/mi/ik/spr{var}/{icon}_{k:02d}.png").convert("RGBA")
    return _SPR[key]


_POS = {}


def place(ev, fr, t_ev):
    """Центр иконки: у плеча на свободной стене (по маске человека), сторона — где нет графики слоя."""
    if ev in _POS: return _POS[ev]
    m = (1 - iv1.bg_conf(fr)) > 0.5
    rows = np.nonzero(m.any(1))[0]; top = rows.min()
    hx = [np.nonzero(m[y])[0] for y in range(top + 30, min(H, top + 260), 10) if m[y].any()]
    hl = int(np.median([r.min() for r in hx])); hr = int(np.median([r.max() for r in hx]))
    y_sh = top + 300
    cy = int(np.clip(top + 330, 380, 700))
    a = np.asarray(fr).astype(int)
    cand = {"L": (int(np.clip(hl - 250, 260, 760)), cy), "R": (int(np.clip(hr + 250, 1160, 1640)), cy)}
    # графика слоя (карточка-термин слева): светлая крупная плашка в зоне — тогда другая сторона
    def busy(c):
        x, y = c; box = a[max(0, y - 170):y + 170, max(0, x - 170):x + 170]
        return (box.mean(2) > 235).mean() > 0.08
    a2 = np.asarray(next(final_frames(t_ev + 1.3, 1))).astype(int)
    card = max((a[236:620, 64:584].mean(2) > 235).mean(), (a2[236:620, 64:584].mean(2) > 235).mean()) > 0.3   # карточка-термин слева
    side = "L" if not (busy(cand["L"]) or card) else "R"
    _POS[ev] = cand[side]
    print("  место", EVENTS[ev][0], side, cand[side], "плечо y", y_sh, flush=True)
    return _POS[ev]


def spring(t):
    return 1 - math.exp(-7 * t) * math.cos(11 * t)


_WORD = {}


def word_img(s):
    if s in _WORD: return _WORD[s]
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10))); f = mont(40, 800)
    w = tw(tmp, s, f) + 40; h = 70
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((20, 10), s, font=f, fill=(0, 0, 0, 170))
    sh = im.filter(ImageFilter.GaussianBlur(6))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); im.alpha_composite(sh); im.alpha_composite(sh)
    d = ImageDraw.Draw(im); d.text((20, 6), s, font=f, fill=(255, 255, 255, 255))
    _WORD[s] = im; return im


def draw_icon(fr, var, ev, t):
    icon, t0, t1, word = EVENTS[ev]
    if t < t0 or t > t1 + 0.35: return fr
    cx, cy = place(ev, fr, t0)
    u = t - t0
    k = min(11, int(u * FPS))
    s = spring(u) if u < 1.2 else 1.0
    al = 1.0
    if t > t1:
        e = ease_in((t - t1) / 0.35); s *= 1 - 0.45 * e; al = 1 - e
    bob = 4 * math.sin(2 * math.pi * max(0, u - 0.5) / 2.4)
    spr = sprite(var, icon, k)
    sz = max(2, int(spr.size[0] * SCALE * s))
    im = spr.resize((sz, sz), Image.LANCZOS)
    a = np.asarray(im).copy()
    if al < 1: a[..., 3] = (a[..., 3] * al).astype(np.uint8)
    x, y = cx - sz / 2, cy - sz / 2 + bob
    # мягкая тень на стене
    sh = np.zeros_like(a); sh[..., 3] = a[..., 3]
    shi = Image.fromarray(sh).filter(ImageFilter.GaussianBlur(10 + 4 * s))
    sha = np.asarray(shi).copy(); sha[..., :3] = (20, 12, 6); sha[..., 3] = (sha[..., 3] * 0.38).astype(np.uint8)
    out = over(fr, sha, (x + 16 * s, y + 24 * s))
    if var == "C":     # цветное свечение вокруг стекла
        g = np.zeros_like(a); g[..., :3] = ICOL[icon]; g[..., 3] = a[..., 3]
        gi = np.asarray(Image.fromarray(g).filter(ImageFilter.GaussianBlur(22))).astype(np.float32)
        x0, y0 = int(x), int(y); h_, w_ = gi.shape[:2]
        X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w_), min(H, y0 + h_)
        if X1 > X0 and Y1 > Y0:
            src = gi[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
            reg = out[Y0:Y1, X0:X1].astype(np.float32)
            out = out.copy(); out[Y0:Y1, X0:X1] = np.clip(reg + src[..., :3] * (src[..., 3:4] / 255) * 0.55, 0, 255).astype(np.uint8)
    out = over(out, a, (x, y))
    if word:
        wu = (u - 0.12) / 0.25
        if wu > 0:
            wi = np.asarray(word_img(word)).copy()
            wa = min(1, wu) * al; wi[..., 3] = (wi[..., 3] * wa).astype(np.uint8)
            out = over(out, wi, (cx - wi.shape[1] / 2, cy + 0.36 * spr.size[0] * SCALE + 8 * (1 - ease_out(min(1, wu)))))
    return out


_B = {}


def vbadge(var):
    if var in _B: return _B[var]
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    f1, f2 = inter(22, 700), mont(26, 800)
    s1 = f"ИДЕЯ · ВАРИАНТ {VN[var]}"; s2 = "Иконки у плеча Макса"
    Wd = int(max(spaced_w(tmp, s1, f1, 1.5) + 32, tw(tmp, s2, f2)) + 40); Hd = 104; M = 30
    im = Image.new("RGBA", (Wd + 2 * M, Hd + 2 * M), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (10, 20, 40, 0)); ImageDraw.Draw(sh).rounded_rectangle((M, M + 6, M + Wd, M + Hd + 6), 20, fill=(10, 20, 40, 80))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im); d.rounded_rectangle((M, M, M + Wd, M + Hd), 20, fill=(255, 255, 255, 245))
    pill(d, (M + 20, M + 14), s1, f1, TEAL, (255, 255, 255), padx=14, pady=6, sp=1.5)
    d.text((M + 20, M + 58), s2, font=f2, fill=INK)
    _B[var] = (np.asarray(im), M); return _B[var]


def put_vbadge(fr, var, bottom=960):
    arr, M = vbadge(var)
    return over(fr, arr, (36 - M, bottom - (arr.shape[0] - 2 * M) - M))


def pop_sound():
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", "/home/claude/hachdelaet/samples/music/sfx_obuch/txt_pop_soft.mp3", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2).copy()


def build_audio():
    parts = [fade(final_audio(a, b - a), 20) for a, b in CHUNKS]
    a = np.vstack(parts)
    vp = np.percentile(np.abs(a), 99.5)
    pop = pop_sound(); pop = pop / (np.abs(pop).max() + 1e-9) * vp * 0.35        # тихо, ниже голоса
    off = 0.0
    for (c0, c1) in CHUNKS:
        for icon, t0, t1, w in EVENTS:
            if c0 <= t0 < c1:
                i = int((off + t0 - c0) * SR); n = min(len(pop), len(a) - i); a[i:i + n] += pop[:n]
        off += c1 - c0
    return a


def variant(var):
    def gen():
        for (c0, c1) in CHUNKS:
            n = int(round((c1 - c0) * FPS))
            for k, fr in enumerate(final_frames(c0, n)):
                t = c0 + k / FPS
                for ev in range(len(EVENTS)):
                    fr = draw_icon(fr, var, ev, t)
                yield put_vbadge(fr, var)
    n = sum(int(round((b - a) * FPS)) for a, b in CHUNKS)
    return encode(f"ik_{var}", gen(), build_audio(), n, outdir="/tmp/mi/vtmp")


def stills(var):
    """3 кадра в момент появления (пик пружины)."""
    for j, ev in enumerate((0, 3, 6)):
        icon, t0, t1, w = EVENTS[ev]
        t = t0 + 0.45
        fr = next(final_frames(t, 1))
        for e in range(len(EVENTS)): fr = draw_icon(fr, var, e, t)
        Image.fromarray(put_vbadge(fr, var)).save(f"{IK}/kadry/variant_{VN[var]}_{j + 1}_{icon}.jpg", quality=92)


def title(var):
    c = new_canvas(1080).crop((0, 0, 1920, 1080)); d = ImageDraw.Draw(c)
    pill(d, (960, 400), f"ВАРИАНТ {VN[var]}", inter(34, 700), TEAL, (255, 255, 255), padx=26, pady=12, sp=4, anchor="c")
    s = "Иконки у плеча Макса"; f = mont(84, 900); d.text((960 - tw(d, s, f) / 2, 490), s, font=f, fill=INK)
    s2 = VDESC[var]; d.text((960 - tw(d, s2, inter(36, 500)) / 2, 610), s2, font=inter(36, 500), fill=INK2)
    img = np.asarray(c.convert("RGB")); n = int(1.5 * FPS)

    def gen():
        for k in range(n):
            a = min(1, k / 8); yield (img.astype(np.float32) * a + 244 * (1 - a)).astype(np.uint8)
    return encode(f"ik_title_{var}", gen(), silence(1.5), n, loud=False, outdir="/tmp/mi/vtmp")


def combine():
    lst = "/tmp/mi/vtmp/ik_concat.txt"
    with open(lst, "w") as f:
        for v in "ABC": f.write(f"file '/tmp/mi/vtmp/ik_title_{v}.mp4'\nfile '/tmp/mi/vtmp/ik_{v}.mp4'\n")
    out = f"{IK}/ikonki_variants.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
                    "-movflags", "+faststart", out], check=True)
    return out


def sheet():
    names = ["coin", "down", "shield", "calc", "lever", "time", "piggy", "check"]
    labels = ["деньги", "минус", "стоп", "считаем", "плечо", "время", "пополнения", "правило"]
    cell = 220; x0 = 250; Wt = x0 + 8 * cell + 50; Ht = 230 + 3 * (cell + 60) + 60
    bg = next(read_video(HEYGEN, 103.5, 1, vf=f"lut3d=file={LUT}:interp=tetrahedral"))
    bgi = Image.fromarray(bg).resize((Wt, int(Wt * 9 / 16))).crop((0, 0, Wt, Ht)) if Wt * 9 / 16 >= Ht else Image.fromarray(bg).resize((int(Ht * 16 / 9), Ht)).crop((0, 0, Wt, Ht))
    bgi = bgi.filter(ImageFilter.GaussianBlur(18)).convert("RGBA")
    dark = Image.new("RGBA", bgi.size, (10, 8, 6, 110)); bgi.alpha_composite(dark)
    d = ImageDraw.Draw(bgi)
    d.text((60, 50), "Иконки у плеча Макса — 8 иконок в трёх материалах", font=mont(56, 900), fill=(255, 255, 255))
    d.text((60, 125), "Blender / Cycles, настоящее 3D; фон — размытая стена студии из кадра HeyGen", font=inter(30, 500), fill=(225, 225, 230))
    for i, n in enumerate(labels):
        d.text((x0 + i * cell + cell / 2 - tw(d, n, inter(26, 600)) / 2, 190), n, font=inter(26, 600), fill=(235, 235, 240))
    for r, v in enumerate("ABC"):
        y = 230 + r * (cell + 60)
        pill(d, (60, y + cell / 2 - 40), f"ВАРИАНТ {VN[v]}", inter(24, 700), TEAL, (255, 255, 255), sp=2)
        dd = {"A": "глянец", "B": "матовый clay", "C": "стекло"}[v]
        d.text((60, y + cell / 2 + 12), dd, font=inter(24, 600), fill=(230, 230, 235))
        for i, n in enumerate(names):
            sp = sprite(v, n, 11).resize((cell, cell), Image.LANCZOS)
            a = np.asarray(sp)
            shd = np.zeros_like(a); shd[..., 3] = (a[..., 3] * 0.45).astype(np.uint8)
            bgi.alpha_composite(Image.fromarray(shd).filter(ImageFilter.GaussianBlur(9)), (x0 + i * cell + 10, y + 16))
            if v == "C":
                g = np.zeros_like(a); g[..., :3] = ICOL[n]; g[..., 3] = (a[..., 3] * 0.6).astype(np.uint8)
                bgi.alpha_composite(Image.fromarray(g).filter(ImageFilter.GaussianBlur(18)), (x0 + i * cell, y))
            bgi.alpha_composite(sp, (x0 + i * cell, y))
            d = ImageDraw.Draw(bgi)
    bgi.convert("RGB").save(f"{IK}/ikonki_list.jpg", quality=92, subsampling=0)
    return f"{IK}/ikonki_list.jpg"


if __name__ == "__main__":
    for x in sys.argv[1:]:
        if x in ("sheet", "combine"): print(globals()[x]())
        elif x.startswith("still"): stills(x[-1])
        elif x.startswith("title"): print(title(x[-1]))
        else: print(variant(x))
