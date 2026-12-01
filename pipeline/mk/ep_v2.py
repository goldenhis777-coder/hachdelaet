"""Сборка выпуска «Рынки» (стиль КриптоБоша) по карте монтажа и озвучке.

    python3 pipeline/mk/ep_v2.py episodes/<ep> <out_dir> [--only 0,1,5] [--jobs 2]   # сегменты → out_dir/seg_NNN.mp4
    python3 pipeline/mk/ep_v2.py episodes/<ep> <out_dir> --final                     # склейка + звук → out_dir/final.mp4

Входы: audio/result_final.json (реплики и слова со временем), audio/voice_chain.wav (озвучка после цепочки №2),
montage.json (что в кадре у каждой реплики), plan.json (параметры кадра у реплики), heygen_cuts.json (+ heygen.mp4, когда
владелец пришлёт ролик HeyGen; до этого ведущий — фото по центру с медленным наездом, без губ).
Сегмент = реплика: от её начала до начала следующей. Склейки — жёсткие, анимации внутри сегмента."""
import json, re, math, os, subprocess, sys
from multiprocessing import Pool
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import brand_mock as B
from brand_mock import W, H, F, INK, YEL, RED, GRN, GREY, ease_back, ease_out

FPS = 30; WHITE = (255, 255, 255); NAME = os.environ.get("CHANNEL_NAME", "РЫНКИ")
TVDIR = "samples/tv_scene/markets_01v2"; NEWSDIR = "samples/news/markets_01v2"


def ease_in(u): u = min(max(u, 0), 1); return u ** 3
def smooth(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)


def over(base, lay, x, y):
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(base.width, x + lay.width), min(base.height, y + lay.height)
    if x1 <= x0 or y1 <= y0: return
    base.alpha_composite(lay.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


_tl = {}
def tl(text, size, color):
    k = (text, size, color)
    if k not in _tl: _tl[k] = B.text_layer(text, size, color)
    return _tl[k]


def fit_size(text, max_w, size=250):
    f = F(size, 900); w = ImageDraw.Draw(Image.new("RGBA", (4, 4))).textlength(text, font=f)
    return int(size * min(1.0, max_w / max(w, 1)))


def video_frames(path, start, dur, w=W, h=H):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, start):.3f}", "-t", f"{dur:.3f}", "-i", path, "-an",
                          "-vf", f"scale={w}:{h}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


class Reader:
    """Кадры видео по одному из ffmpeg (индексы только по возрастанию) — без загрузки всего ролика в память."""
    def __init__(self, path, start=0.0, dur=None, w=W, h=H):
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, start):.3f}"] + (["-t", f"{dur:.3f}"] if dur else []) + \
              ["-i", path, "-an", "-vf", f"scale={w}:{h}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE); self.w, self.h = w, h; self.i = -1; self.cur = None

    def get(self, idx):
        while self.i < idx:
            raw = self.p.stdout.read(self.w * self.h * 3)
            if len(raw) < self.w * self.h * 3: break
            self.cur = np.frombuffer(raw, np.uint8).reshape(self.h, self.w, 3); self.i += 1
        return self.cur

    def close(self):
        try: self.p.stdout.close(); self.p.kill(); self.p.wait()
        except Exception: pass


def vfps(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,duration", "-of", "json", path],
                       capture_output=True, text=True).stdout
    s = json.loads(r)["streams"][0]; a, b = s["r_frame_rate"].split("/"); return float(a) / float(b), float(s.get("duration", 0) or 0)


# ---------------- ведущий ----------------
class Seg:
    """Маска человека (MediaPipe selfie multiclass), сглаживание между кадрами."""
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks import python as mpt
        from mediapipe.tasks.python import vision
        self.mp = mp
        opts = vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path="models/selfie_multiclass_256x256.tflite"),
                                            output_confidence_masks=True)
        self.seg = vision.ImageSegmenter.create_from_options(opts); self.prev = None

    def __call__(self, rgb):
        r = self.seg.segment(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
        m = 1 - np.squeeze(np.array(r.confidence_masks[0].numpy_view()))
        if m.shape != (H, W): m = cv2.resize(m, (W, H))
        m = np.clip((m - 0.35) / 0.3, 0, 1).astype(np.float32)
        if self.prev is not None: m = 0.6 * m + 0.4 * self.prev
        self.prev = m
        return cv2.GaussianBlur(m, (0, 0), 2)


_grad = (np.clip((np.arange(H) - H * 0.74) / (H * 0.26), 0, 1) * 120 / 255).astype(np.float32)[:, None, None]


class Host:
    """Кадры ведущего: из ролика HeyGen (heygen.mp4 + heygen_cuts.json) или, пока его нет, из фото по центру."""
    def __init__(self, ep):
        self.mp4 = os.path.join(ep, "heygen.mp4"); self.cuts = json.load(open(os.path.join(ep, "heygen_cuts.json")))
        self.photo = None
        if not os.path.exists(self.mp4):
            hp = os.path.join(ep, "host_photo.txt")          # фото ведущего канала (Мэд — samples/images/mad_host/center.jpg)
            src = open(hp).read().strip() if os.path.exists(hp) else "samples/images/fin_host01/center.png"
            im = Image.open(src).convert("RGB")
            self.photo = np.asarray(im.resize((W, H), Image.LANCZOS))

    def frames(self, line, t0, n, zoom=1.0, zfun=None):
        """n кадров ведущего для времени ролика t0.. (сек), зум по центру лица (лицо — середина кадра по x).
        zfun(k) → зум кадра k (планы «общий/средний/крупный», host_shots); без него — старый медленный наезд."""
        zf = zfun or (lambda k: zoom * (1 + 0.02 * k / max(1, n)))
        if self.photo is not None:
            return (zoom_center(self.photo, zf(k)) for k in range(n))
        # кусок HeyGen по ВРЕМЕНИ (в HeyGen генерируется только то, что в кадре — куски могут быть внутри реплики)
        c = next((c for c in self.cuts if c["ep_t0"] - 0.08 <= t0 and t0 + n / FPS <= c["ep_t1"] + 0.08), None)
        if c is None:
            raise SystemExit(f"реплика {line}, {t0:.2f} с: в HeyGen нет кадров ведущего — план менялся после heygen_audio? "
                             f"Пересобрать heygen_audio и HeyGen, либо вернуть тут карточку")
        off = json.load(open(self.mp4.replace("heygen.mp4", "heygen_meta.json"))).get("offset", 0.0) if os.path.exists(self.mp4.replace("heygen.mp4", "heygen_meta.json")) else 0.0
        ft = c["file_t0"] + (t0 - c["ep_t0"]) + off
        rd = Reader(self.mp4, ft, n / FPS + 0.2)
        def gen():
            for k in range(n): yield zoom_center(rd.get(k), zf(k))
            rd.close()
        return gen()


FACE = (0.5, 0.37)          # центр лица Седого в кадре HeyGen (MediaPipe, №3: x 0,49–0,51, y 0,35–0,38; макушка 0,08)


def zoom_center(a, z, cy=None, cx=None):
    """Зум с неподвижной точкой в центре лица: лицо растёт на месте, не уезжает."""
    cx = FACE[0] if cx is None else cx; cy = FACE[1] if cy is None else cy
    if z <= 1.0005: out = a
    else:
        h, w = a.shape[:2]; cw, ch = w / z, h / z
        x0 = min(w - cw, max(0.0, w * cx * (1 - 1 / z))); y0 = min(h - ch, max(0.0, h * cy * (1 - 1 / z)))
        M = np.float32([[z * W / w, 0, -x0 * z * W / w], [0, z * H / h, -y0 * z * H / h]])   # субпиксельно: плавный наезд без дрожи
        out = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_CUBIC if z > 1.08 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return (out.astype(np.float32) * (1 - _grad)).clip(0, 255).astype(np.uint8)


def with_fg(im, host, m):
    fg = Image.fromarray(host).convert("RGBA"); fg.putalpha(Image.fromarray((m * 255).astype(np.uint8))); im.alpha_composite(fg)


def host_mask(ep):
    """episodes/<ep>/host_mask.png — статичный силуэт ведущего (Мэд нарисован, MediaPipe его не находит: слова «за головой»
    вылезали поверх лица и прыгали в размере — владелец 29.11.2026). Белое = ведущий. Нет файла — маска MediaPipe по кадрам."""
    p = os.path.join(ep, "host_mask.png")
    if not os.path.exists(p): return None
    m = np.asarray(Image.open(p).convert("L").resize((W, H)), np.float32) / 255
    return cv2.GaussianBlur(m, (0, 0), 2)


def behind_words(im, m, t, words, T, y=None):
    """Слова за головой: левое выезжает справа налево из-за головы, правое — наоборот. Видно только снаружи силуэта."""
    left, right = (words + ["", ""])[:2]
    on_rows = m[200:700] > 0.5
    xs = np.arange(W)
    le_col = np.where(on_rows.any(1), np.where(on_rows, xs, W).min(1), 880); re_col = np.where(on_rows.any(1), np.where(on_rows, xs, 0).max(1), 1040)
    head_l, head_r = int(np.percentile(le_col, 20)), int(np.percentile(re_col, 80))
    y = y or 330
    for word, col, side, t0 in ((left, WHITE, -1, 0.25), (right, YEL, +1, 0.45)):
        if not word: continue
        room = (head_l - 70) if side < 0 else (W - head_r - 70)
        size = fit_size(word, max(260, room), 230); lay = tl(word, size, col)
        u_in = (t - t0) / 0.5; u_out = (t - (T - 0.45)) / 0.35
        if u_in <= 0: continue
        x_fin = (head_l + 40 - lay.width) if side < 0 else (head_r - 40)
        off = 420 * (1 - ease_back(u_in)) + 420 * ease_in(u_out)
        x = x_fin - side * off
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); over(L, lay, x, y - lay.height / 2)
        im.alpha_composite(L)


def tg_card():
    c = Image.new("RGBA", (620, 250), (0, 0, 0, 0)); sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((20, 34, 600, 236), 34, fill=(0, 0, 0, 90)); c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(c); d.rounded_rectangle((20, 20, 600, 222), 34, fill=(255, 255, 255, 255))
    d.ellipse((50, 61, 170, 181), fill=(42, 171, 238, 255))
    d.polygon([(82, 120), (146, 92), (134, 152), (116, 136), (104, 146), (104, 130), (130, 106), (96, 126)], fill=WHITE)
    d.text((196, 92), "Телеграм-канал", font=F(42, 900), fill=INK, anchor="lm")
    d.text((196, 148), "ссылка в описании", font=F(34, 700), fill=GREY, anchor="lm")
    return c


ZOOMS = (1.0, 1.15, 1.3)                  # планы ведущего: общий / средний / крупный (крупный — макушка у верхнего края)
SHOT_ORDER = (0, 1, 0, 2, 1, 2)           # соседние планы всегда разные; поровну общих, средних и крупных


def _ss(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


def host_shots(words, t0, T, app, small=False, j0=0, last=None):
    """Планы ведущего внутри куска (владелец 30.11.2026: «у Боша персонаж отдаляется/приближается на монтаже, чтоб поинтереснее»).
    Режем по паузам и концам фраз каждые 2–5 с; смена плана через раз — резкая (punch-in на склейке) и плавная (наезд/отъезд 0,5 с,
    начинается в паузе). Внутри плана — лёгкий наезд +1,5 %. small — только общий/средний (карточка Telegram, слова за головой).
    j0 — сколько планов уже было в этом выходе ведущего, last — план, которым закончился прошлый кусок (новый начинается с другого).
    → (zfun(k) зум кадра k, кадры резких смен, [(t, план, плавно?)] для проверки)."""
    ws = [w for w in words if t0 + 0.05 < w["start"] < t0 + T - 0.3]; cands = []
    for a, b in zip(ws, ws[1:]):
        gap = b["start"] - a["end"]; p = a["word"].rstrip()[-1:]
        if gap >= 0.12 or p in ".!?…:;,—":
            cands.append((b["start"] - t0 - 0.05, gap + (0.45 if p in ".!?…" else 0.15 if p else 0)))
    cuts = []; cur = 0.0
    while T - cur > 4.0:
        win = [(c, sc) for c, sc in cands if cur + 2.0 <= c <= min(cur + 5.0, T - 1.6)]
        if not win: break
        cur = max(win, key=lambda x: x[1] - 0.08 * abs(x[0] - (cur + 3.3)))[0]; cuts.append(cur)
    lv = []
    for j in range(len(cuts) + 1):
        c = SHOT_ORDER[(app * 3 + j0 + j) % len(SHOT_ORDER)]
        if small and c == 2: c = 1
        if c == last: c = (1 - c) if small else (c + 1) % 3
        lv.append(c); last = c
    bd = [0.0] + cuts + [T]; sm = [j % 2 == 1 for j in range(len(lv))]
    def base(j, t): return ZOOMS[lv[j]] * (1 + 0.015 * _ss((t - bd[j]) / max(0.5, bd[j + 1] - bd[j])))
    def z(t):
        j = max([i for i in range(len(lv)) if bd[i] <= t] or [0])
        if j + 1 < len(lv) and sm[j + 1] and t >= bd[j + 1] - 0.15:
            u = _ss((t - bd[j + 1] + 0.15) / 0.5); return base(j, t) + (base(j + 1, bd[j + 1]) - base(j, t)) * u
        if j >= 1 and sm[j] and t < bd[j] + 0.35:
            a = base(j - 1, bd[j]); u = _ss((t - bd[j] + 0.15) / 0.5); return a + (base(j, t) - a) * u
        return base(j, t)
    hard = {int(round(c * FPS)) for j, c in enumerate(cuts, 1) if not sm[j]}
    return (lambda k: z(k / FPS)), hard, [(round(b, 2), lv[j], sm[j]) for j, b in enumerate(bd[:-1])]


def r_host(seg, ctx, line, t0, T, spec, appearance):
    n = int(round(T * FPS)); app = spec.get("app", appearance)          # app — как у исходного выхода (respeak)
    need_mask = _need_mask(spec)
    zfun, hard = None, set()
    if ctx.get("hmask") is None and ctx.get("words") is not None and spec.get("shots", True):
        j0, last = spec.get("_prev", (0, None)); zfun, hard, _ = host_shots(ctx["words"], t0, T, app, need_mask, j0, last)
    frs = ctx["host"].frames(line, t0, n, (1.0, 1.1)[app % 2], zfun); sg = ctx["seg"]
    if sg is not None: sg.prev = None
    tgc = tg_card() if spec.get("tg") else None
    for k, fr in enumerate(frs):
        t = k / FPS; im = Image.fromarray(fr).convert("RGBA")
        if sg is not None and k in hard: sg.prev = None            # резкая смена плана — маску не тянуть с прошлого кадра
        if need_mask:
            m = ctx["hmask"] if ctx.get("hmask") is not None else sg(fr)   # Мэд (мульт): MediaPipe его не видит → статичная маска
            if spec.get("behind"): behind_words(im, m, t, spec["behind"], T)
            if tgc is not None:
                u = (t - spec.get("tg_at", 0.4)) / 0.5
                if u > 0:
                    s = 0.3 + 0.7 * ease_back(u); c = tgc.resize((int(tgc.width * s), int(tgc.height * s)), Image.LANCZOS)
                    over(im, c, 430 - c.width / 2, 560 - c.height / 2 + 6 * math.sin(2 * math.pi * 0.35 * t))
            with_fg(im, fr, m)
        if spec.get("front"):
            parts = [(txt, YEL if c == "y" else WHITE, 0.25 + 0.3 * j) for j, (txt, c) in enumerate(spec["front"])]
            B.kinetic_line(t, parts, size=spec.get("size", 92), y=985, base=im, tag=False)
        B.tg(im); yield im


# ---------------- TradingView ----------------
def tv_fmap(meta, n):
    """Кадр записи для каждого кадра куска: длиннее — ускоряем (до 1.8×); короче — паузы между шагами."""
    nrec = meta["frames"]; last = nrec - 1
    sp = min(1.8, max(1.0, (nrec - 1) / max(1, n - 8)))
    fmap = [min(last, int(j * sp)) for j in range(n)]
    if nrec < n:
        cuts = [st["f1"] for st in meta["log"] if "f1" in st and st.get("do") not in ("hold",)][:-1]   # после каждого шага
        extra = n - nrec; per = extra // max(1, len(cuts) + 1); fmap = []
        for f in range(nrec):
            fmap.append(f)
            if f in cuts: fmap += [f] * per
        fmap += [nrec - 1] * (n - len(fmap)); fmap = [min(last, f) for f in fmap[:n]]
    return fmap


def r_tv(seg, ctx, line, t0, T, spec):
    rec = os.path.join(TVDIR, spec["rec"] + ".mp4"); meta = json.load(open(os.path.join(TVDIR, spec["rec"] + ".json"), encoding="utf-8"))
    cur = meta["cursor"]; clip = meta["clip_css"]; nrec = meta["frames"]; n = int(round(T * FPS))
    # подгонка под реплику: длиннее — ускоряем (до 1.8×); короче — паузы между шагами (экран в этот момент неподвижен)
    rd = Reader(rec); last = nrec - 1; fmap = tv_fmap(meta, n)
    cs = cursor_sprite(46); k = W / clip["width"]; ripple = []
    for j in range(n):
        t = j / FPS; fi = fmap[j]; view = Image.fromarray(rd.get(fi)).convert("RGBA")
        if fi < len(cur):
            cx, cy, dn = cur[fi]; px, py = cx * k, cy * k
            if dn and (fi == 0 or not cur[max(0, fi - 1)][2]) and not any(r[2] == fi for r in ripple): ripple.append([px, py, fi, j])
            dv = ImageDraw.Draw(view)
            for rx, ry, _, j0 in ripple:
                u = (j - j0) / 12
                if 0 <= u <= 1: r = 12 + 30 * u; dv.ellipse((rx - r, ry - r, rx + r, ry + r), outline=YEL + (int(230 * (1 - u)),), width=5)
            view.alpha_composite(cs if not dn else cs.resize((int(cs.width * 0.88), int(cs.height * 0.88)), Image.LANCZOS), (int(px), int(py)))
        z = 1.04 - 0.04 * ease_out(t / 0.5)
        if z > 1.0005:
            zw, zh = int(W * z), int(H * z); view = view.resize((zw, zh), Image.LANCZOS).crop(((zw - W) // 2, (zh - H) // 2, (zw - W) // 2 + W, (zh - H) // 2 + H))
        if spec.get("pill"): pill(view, spec["pill"], t)
        yield view


def cursor_sprite(h=34):
    s = 4; pts = [(0, 0), (0, 25), (6, 19), (10, 29), (14, 27), (10, 18), (18, 18)]
    im = Image.new("RGBA", (24 * s, 34 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = [(x * s + 2 * s, y * s + 2 * s) for x, y in pts]; d.polygon(P, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=int(1.6 * s))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).polygon([(x + 3 * s, y + 4 * s) for x, y in P], fill=(0, 0, 0, 110))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2 * s))); out.alpha_composite(im)
    return out.resize((int(out.width * h / out.height), h), Image.LANCZOS)


def pill(im, text, t):
    u = (t - 0.3) / 0.4
    if u <= 0: return
    f = F(44, 900); d = ImageDraw.Draw(im); w = d.textlength(text, font=f) + 56
    x0 = W / 2 - w / 2; y0 = 108 - 40 * (1 - ease_out(u))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.rounded_rectangle((x0, y0, x0 + w, y0 + 76), 38, fill=YEL + (int(255 * min(1, u * 2)),))
    dl.text((W / 2, y0 + 38), text, font=f, fill=INK, anchor="mm"); im.alpha_composite(lay)


# ---------------- новости ----------------
# Владелец (25.11 и повторно 29.11.2026): новость ВСЕГДА листается вниз — заголовок с маркером → сразу плавная прокрутка
# по тексту статьи до конца куска (и в стопке тоже). Статичная новость — брак.
def news_full(nw, width): return nw.crop.shape[0] * width / nw.crop.shape[1]


def scroll_prof(t, t0, t1):
    """Плавная прокрутка от t0 до t1: мягкий старт, ровный ход, мягкая остановка."""
    return smooth((t - t0) / max(0.4, t1 - t0))


def r_news(seg, ctx, line, t0, T, spec):
    import news_card as N
    bg = ctx["bg"]
    if spec.get("stack"):
        items = [N.News(NEWSDIR, i, logo=spec.get("logo", True), top=spec.get("top", 50)) for i in spec["stack"]]; dirs = [(-1400, 200), (1400, -100), (0, 900)]
        step = min(1.3, (T - 1.2) / max(1, len(items)))
        tgt = []
        for i, nw in enumerate(items):                        # сколько листать каждую: ≥ 450 px, но не быстрее ~260 px/с
            mx = max(1.0, news_full(nw, 1180) - 640); ts = 0.1 + i * step
            px = min(mx, max(450, 260 * (T - ts - 0.9))) if spec.get("scroll") is None else spec["scroll"] * mx
            tgt.append(min(1.0, px / mx))
            if mx < 150: print(f"!! новость {spec['stack'][i]}: листать почти нечего ({mx:.0f} px) — переснять с 6–8 абзацами", flush=True)
        for k in range(int(round(T * FPS))):
            t = k / FPS; im = bg.copy()
            for i, nw in enumerate(items):
                ts = 0.1 + i * step; u = (t - ts) / 0.5
                if u <= 0: continue
                scr = tgt[i] * scroll_prof(t, ts + 0.9, T - 0.1)                       # страница листается вниз
                win, _, _, _ = N.window(nw, [ease_out((t - ts - 0.55) / 0.7), ease_out((t - ts - 0.55 - T * 0.4) / 0.7)], 1180, 640, scr)
                fx, fy = dirs[i]; e = ease_back(u)
                cx = W / 2 + [-260, 230, 0][i] + fx * (1 - e); cy = H / 2 + [-150, -20, 140][i] + fy * (1 - e)
                rot = [-5, 4, -1.5][i] + 10 * (1 - ease_out(u)) * (1 if i % 2 else -1)
                N.put_win(im, win, cx, cy, rot=rot, scale=0.74)
            yield im
        return
    nw = N.News(NEWSDIR, spec["id"], logo=spec.get("logo", True), top=spec.get("top", 50), side=spec.get("side", 50)); width, view_h = spec.get("width", 1400), spec.get("view_h", 800)
    full = news_full(nw, width)
    if full - view_h < 450: view_h = int(max(420, min(view_h, full - 450)))   # короткая статья — окно ниже, чтобы прокрутка была
    mx = max(1.0, full - view_h)
    if mx < 150: print(f"!! новость {spec['id']}: листать почти нечего ({mx:.0f} px) — переснять с 6–8 абзацами", flush=True)
    two = nw.groups > 1; s1 = N.scroll_to(nw, 1, width, view_h) if two else 0.0
    ts, te = 1.0, T - 0.1                                     # маркер по заголовку 0,55–1,25 с, прокрутка сразу за ним до конца куска
    px = min(mx, max(500, 300 * (te - ts))) if spec.get("scroll") is None else spec["scroll"] * mx
    goal = max(px / mx, min(1.0, s1 + 260 / mx) if two else 0.0); goal = min(1.0, goal)
    tm = next((k / FPS for k in range(int(T * FPS)) if goal * scroll_prof(k / FPS, ts, te) >= s1 - 0.02), ts) if two else T
    for k in range(int(round(T * FPS))):
        t = k / FPS; im = bg.copy()
        p = [ease_out((t - 0.55) / 0.7), ease_out((t - tm - 0.1) / 0.8)]
        win, _, _, _ = N.window(nw, p, width, view_h, goal * scroll_prof(t, ts, te))
        u = t / 0.5; dy = 700 * (1 - ease_back(u)); rot = -4 * (1 - ease_out(u)) + 0.6
        N.put_win(im, win, W / 2, H / 2 + 10 + dy, rot=rot, scale=1 + 0.035 * ease_out(max(0, t - 0.5) / max(0.5, T - 0.5)))
        yield im


# ---------------- Veo-сценка (жёлтая обводка) ----------------
def r_veo(seg, ctx, line, t0, T, spec):
    import scene_frames as SF
    fps, dur = vfps(spec["clip"]); a = spec.get("start", 0.0); b = spec.get("end", dur)
    if b - a > T * 1.25: b = a + T * 1.1                      # короткий кусок: не ускоряем сценку, берём её начало
    frs = video_frames(spec["clip"], a, b - a); n = int(round(T * FPS)); rate = len(frs) / n   # растянуть/сжать под реплику
    # Владелец 29.11.2026: сценка сразу в готовой жёлтой рамке — рамка не рисуется и кадр не «въезжает»: внимание на само видео.
    for k in range(n):
        t = k / FPS; fr = frs[min(len(frs) - 1, int(k * rate))]
        yield SF.v_yellow(fr, t)


# ---------------- карточки ----------------
def card_box(im, box, r=34, fill=(255, 255, 255)): B.card(im, box, radius=r, fill=fill)


def counter_text(v, fmt): return fmt.format(v).replace(",", " ")


def r_card(seg, ctx, line, t0, T, spec):
    bg = ctx["bg"]; typ = spec["type"]; n = int(round(T * FPS))
    for k in range(n):
        t = k / FPS; im = bg.copy(); d = ImageDraw.Draw(im)
        if typ == "big":                                      # одна большая цифра + подпись (+ вторая строка)
            u = (t - 0.15) / 0.9; v = spec["from"] + (spec["to"] - spec["from"]) * ease_out(u)
            card_box(im, (360, 250, 1560, 830)); d = ImageDraw.Draw(im)
            d.text((W / 2, 340), spec["title"], font=F(54, 800), fill=GREY, anchor="mm")
            txt = spec.get("prefix", "") + counter_text(v, spec.get("fmt", "{:,.0f}")) + spec.get("suffix", "")
            B.put(im, tl(txt, fit_size(txt, 1080, 190), (14, 14, 16)), W / 2, 480 if spec.get("bar") else 540, scale=0.7 + 0.3 * ease_back(min(1, t / 0.35)))
            us = (t - 1.0) / 0.4
            if us > 0 and spec.get("sub"):
                B.put(im, tl(spec["sub"], 58, (225, 29, 46) if spec.get("sub_red", True) else (14, 14, 16)), W / 2, 760 if spec.get("bar") else 730, alpha=min(1, us * 2.5), dy=40 * (1 - ease_out(us)))
            if spec.get("bar"):                               # шкала (индекс страха 0..100)
                x0, x1, y0 = 520, 1400, 660; d = ImageDraw.Draw(im)
                for i in range(100):
                    c = tuple(int(a + (b - a) * i / 99) for a, b in zip((225, 29, 46), (22, 163, 74)))
                    d.rectangle((x0 + (x1 - x0) * i / 100, y0, x0 + (x1 - x0) * (i + 1) / 100 + 1, y0 + 26), fill=c)
                px = x0 + (x1 - x0) * v / 100; d.polygon([(px, y0 - 6), (px - 18, y0 - 34), (px + 18, y0 - 34)], fill=INK)
        elif typ == "scheme":                                 # схема «как у Боша» (pipeline/mk/scheme.py, стиль №1 «Доска»)
            import scheme as SC
            im = SC.frame(bg, spec, t, T, icon_img)
        elif typ == "quiz":                                   # «угадай цифру»: вопрос и «?» → ответ ровно на слове озвучки
            rev = spec.get("_rev", T * 0.5)
            card_box(im, (360, 250, 1560, 830)); d = ImageDraw.Draw(im)
            q = spec["q"]; d.text((W / 2, 340), q, font=F(fit_size(q, 1080, 54), 800), fill=GREY, anchor="mm")
            if t < rev:
                u = min(1, t / 0.35); pulse = 1 + 0.07 * math.sin(2 * math.pi * 1.6 * t)
                B.put(im, tl("?", 300, YEL), W / 2, 560, scale=(0.6 + 0.4 * ease_back(u)) * pulse)
            else:
                u = (t - rev) / 0.3
                B.put(im, tl(spec["a"], fit_size(spec["a"], 1080, 190), (14, 14, 16)), W / 2, 540, scale=0.55 + 0.45 * ease_back(min(1, u)))
                us = (t - rev - 0.35) / 0.4
                if us > 0 and spec.get("sub"):
                    B.put(im, tl(spec["sub"], 58, (225, 29, 46)), W / 2, 730, alpha=min(1, us * 2.5), dy=40 * (1 - ease_out(us)))
        elif typ == "list":                                   # нумерованные пункты появляются по очереди (машинка)
            items = spec["items"]; gap = min(1.1, (T - 1.0) / max(1, len(items) - spec.get("done", 0)))
            x0, y_top = 330, H / 2 - len(items) * 80 + 40
            card_box(im, (250, y_top - 60, 1670, y_top + len(items) * 160 + 20)); d = ImageDraw.Draw(im)
            if spec.get("title"): d.text((W / 2, y_top - 130), spec["title"], font=F(70, 900), fill=INK, anchor="mm")
            texts = [it["text"] if isinstance(it, dict) else it for it in items]   # один кегль на все пункты, длинные не вылезают за карточку
            ics = [icon_img(it["icon"], 130) for it in items if isinstance(it, dict) and it.get("icon")]
            tx = x0 + max([140] + [int(50 + ic.width * 0.5 * 1.0 + 24) for ic in ics])   # текст правее самой широкой иконки
            avail = 1670 - 40 - tx
            fs = 72; longest = max(d.textlength(x, font=F(72, 900)) for x in texts)
            if longest > avail: fs = max(44, int(72 * avail / longest))
            for i, it in enumerate(items):
                done = spec.get("done", 0)                       # пункты из прошлых реплик — сразу, печатается только новый
                ts = -10 if i < done else 0.2 + (i - done) * gap; y = y_top + 30 + i * 160
                if t < ts: continue
                icon = it.get("icon") if isinstance(it, dict) else None; txt = it["text"] if isinstance(it, dict) else it
                nch = int(len(txt) * min(1, (t - ts) / max(0.3, len(txt) * 0.035)))
                if icon:
                    ic = icon_img(icon, 130); B.put(im, ic, x0 + 50, y + 40, scale=0.5 + 0.5 * ease_back((t - ts) / 0.4))
                else: B.num(d, x0 + 40, y + 40, i + 1, r=38)
                d.text((tx, y + 40), txt[:nch], font=F(fs, 900), fill=INK, anchor="lm")
                if spec.get("strike") and t > ts + len(txt) * 0.035 + 0.25:
                    us = min(1, (t - ts - len(txt) * 0.035 - 0.25) / 0.3); tw = d.textlength(txt, font=F(fs, 900))
                    d.line((tx - 10, y + 44, tx - 10 + (tw + 20) * us, y + 44), fill=RED, width=12)
        elif typ == "grid":                                   # 2–4 карточки-причины с 3D-объектами
            items = spec["items"]; nn = len(items); cw = 400; gx = (W - nn * cw - (nn - 1) * 40) / 2
            for i, it in enumerate(items):
                ts = 0.15 + i * min(0.55, (T - 1.2) / nn); u = (t - ts) / 0.45
                if u <= 0: continue
                x = gx + i * (cw + 40); yo = 260 * (1 - ease_back(u))
                card_box(im, (x, 290 + yo, x + cw, 790 + yo)); d = ImageDraw.Draw(im)
                ic = icon_img(it["icon"], 230); B.put(im, ic, x + cw / 2, 470 + yo, scale=0.6 + 0.4 * ease_back(u))
                d.text((x + cw / 2, 680 + yo), it["text"], font=F(fit_size(it["text"], cw - 50, 56), 900), fill=INK, anchor="mm")
                if it.get("sub"): d.text((x + cw / 2, 740 + yo), it["sub"], font=F(34, 700), fill=GREY, anchor="mm")
        elif typ == "say":                                    # фраза крупно: 1–3 строки; плашки как на обложке (red/yel)
            card_box(im, (280, 200, 1640, 880)); d = ImageDraw.Draw(im)
            rows = spec["lines"]; top = 200
            if spec.get("title"): d.text((W / 2, 300), spec["title"], font=F(54, 800), fill=GREY, anchor="mm"); top = 340
            lays = [say_layer(r) for r in rows]; gap = 46
            y = (top + 880) / 2 - (sum(l.height for l in lays) + gap * (len(lays) - 1)) / 2
            for j, (r, l) in enumerate(zip(rows, lays)):
                ts = 0.15 + 0.35 * j; u = (t - ts) / 0.35; cy = y + l.height / 2; y += l.height + gap
                if u <= 0: continue
                B.put(im, l, W / 2, cy, scale=0.75 + 0.25 * ease_back(min(1, u)))
                if spec.get("strike") == j and t > ts + 0.8:
                    us = min(1, (t - ts - 0.8) / 0.3); hw = l.width / 2 + 14; d = ImageDraw.Draw(im)
                    d.line((W / 2 - hw, cy + 4, W / 2 - hw + 2 * hw * ease_out(us), cy + 4), fill=RED, width=14)
        elif typ == "leverage":                               # плечо: ×5 / ×50 / ×100 → падение до ликвидации
            rows = spec["rows"]; card_box(im, (300, 170, 1620, 910)); d = ImageDraw.Draw(im)
            d.text((W / 2, 250), spec.get("title", "100 000 ₽ НА ДЕПОЗИТЕ"), font=F(56, 900), fill=INK, anchor="mm")
            for i, (lev, pct) in enumerate(rows):
                ts = 0.4 + i * min(1.4, (T - 1.5) / len(rows)); u = (t - ts) / 0.5; y = 380 + i * 170
                if u <= 0: continue
                d.text((420, y + 45), f"×{lev}", font=F(96, 900), fill=INK, anchor="lm")
                x0, x1 = 680, 1500; d.rounded_rectangle((x0, y + 20, x1, y + 70), 25, fill=(232, 232, 236))
                fill = x0 + (x1 - x0) * min(1, pct / 20) * ease_out(u)
                d.rounded_rectangle((x0, y + 20, max(x0 + 50, fill), y + 70), 25, fill=RED)
                d.text((x1, y + 110), f"депозит сгорает при −{pct:g}%", font=F(40, 800), fill=RED, anchor="rm")
        elif typ == "strategy":
            card_box(im, (300, 200, 1620, 880)); d = ImageDraw.Draw(im)
            coin = icon_img("coin_btc", 260); B.put(im, coin, 500, 470, scale=0.6 + 0.4 * ease_back(min(1, t / 0.4)))
            d.text((720, 330), "STRATEGY", font=F(60, 900), fill=GREY, anchor="lm")
            u = ease_out((t - 0.2) / 1.0); v = 851305 * u
            d.text((720, 450), f"{v:,.0f} BTC".replace(",", " "), font=F(110, 900), fill=INK, anchor="lm")
            if t > 1.2:
                us = ease_out((t - 1.2) / 0.4); d.text((720, 570), "средняя цена покупки", font=F(44, 700), fill=GREY, anchor="lm")
                B.put(im, tl("$75 446", 100, (14, 14, 16)), 720 + 220, 670, alpha=us)
            if spec.get("below") and t > 2.4:
                us = ease_out((t - 2.4) / 0.4); B.put(im, tl("цена ниже с 8 ноября", 56, (225, 29, 46)), W / 2, 800, alpha=us, dy=30 * (1 - us))
        yield im


_say = {}
def say_layer(r):
    """Строка карточки say: {"t": текст, "c": ink|redt|red|yel, "s": кегль}; red/yel — плашка, как на обложке."""
    k = json.dumps(r, sort_keys=True, ensure_ascii=False)
    if k in _say: return _say[k]
    c = r.get("c", "ink"); text = r["t"]; plate = c in ("red", "yel")
    size = fit_size(text, 1000 if plate else 1160, r.get("s", 150))          # кегль не больше заданного и влезает в карточку
    f = F(size, 900); bb = ImageDraw.Draw(Image.new("RGBA", (4, 4))).textbbox((0, 0), text, font=f)
    px, py = (int(size * 0.3), int(size * 0.2)) if plate else (0, 0)
    lay = Image.new("RGBA", (bb[2] - bb[0] + 2 * px, bb[3] - bb[1] + 2 * py), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if plate: d.rounded_rectangle((0, 0, lay.width - 1, lay.height - 1), max(6, int(size * 0.08)), fill=(RED if c == "red" else YEL) + (255,))
    d.text((px - bb[0], py - bb[1]), text, font=f, fill=(WHITE if c == "red" else RED if c == "redt" else INK) + (255,))
    _say[k] = lay; return lay


_icons = {}
def icon_img(name, h):
    k = (name, h)
    if k in _icons: return _icons[k]
    p = f"assets/fx/3dicons/{name}_color.webp"
    if os.path.exists(p):
        from fx.chroma import key_white, trim
        a = np.asarray(Image.open(p).convert("RGB")); rgba = trim(key_white(a))
        im = Image.fromarray(rgba) if isinstance(rgba, np.ndarray) else rgba
    else:
        from fx.chroma import auto_key, trim
        src = {"coin_btc": "samples/royal/fx_objects/coin_btc.jpg", "moneybag": "samples/royal/fx_objects/moneybag.jpg",
               "bear": "samples/royal/fx_objects/bear2.jpg", "bull": "samples/royal/fx_objects/bull.jpg",
               "whale": "samples/royal/fx_objects/whale.jpg", "piggy": "samples/royal/fx_objects/piggy.jpg"}[name]
        rgba = trim(auto_key(np.asarray(Image.open(src).convert("RGB")))); im = Image.fromarray(rgba) if isinstance(rgba, np.ndarray) else rgba
    im = im.convert("RGBA"); im = im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS); _icons[k] = im; return im


# ---------------- звуки монтажа (pipeline/mk/sfx.py) ----------------
# Как у КриптоБоша (разбор 30.11.2026, docs/channels/markets.md — правило 8): звук только на то, что ПОЯВЛЯЕТСЯ поверх картинки.
#   предмет схемы/карточки (точка, плашка, клетка, иконка, пункт, цифра) — один и тот же высокий «пик», очередью — тот же пик;
#   чек-лист (галочки) — без звука, как у Боша; отдельных «дзынь»/«ошибки» нет;
#   крупная плашка (строка say, карточка grid, ответ quiz, красный круг/крестик схемы) — низкий «блуп»;
#   цифра набегает — тики; клик курсора — тихий щелчок; штамп — удар;
#   TradingView: щелчки курсора только пока рисуем (линейка, уровень, трендовая, сетап), законченная разметка — «блуп»,
#   смена одного графика на другой подряд — свуш; текст поверх графика (плашка сверху, штамп) — БЕЗ звука (владелец 01.12.2026).
# БЕЗ звука: склейки (вход карточки/схемы/новости/графика), переезды камеры, протаскивание/зум графика, новости, Veo, ведущий.
TV_DRAW = {"measure", "hline", "vline", "trend", "long", "short", "path", "zone", "fib", "ray", "level"}


def piece_sfx(kind, tp, Tp, ps):
    ev = []
    def add(t, k, db=0.0, p=1.0, pan=0.0):
        if -0.3 <= t <= Tp - 0.05: ev.append({"t": tp + t, "k": k, "db": db, "p": p, "pan": pan})
    def piks(ts, db=0.0, gap=0.1):                            # очередь предметов: тот же пик, не чаще раза в 0,1 с
        last = -9
        for t in sorted(ts):
            if t - last >= gap: add(t, "pik", db); last = t
    def ticks(t0, dur, n=12, db=0.0):                         # счётчик (ease_out): тики чаще в начале, ≥55 мс друг от друга
        last = -9
        for i in range(1, n + 1):
            t = t0 + dur * (1 - (1 - i / n) ** (1 / 3))
            if t - last >= 0.055: add(t, "tick", db); last = t
    if kind == "card":
        typ = ps.get("type")
        if typ == "scheme":
            import scheme as SC
            SC.TRACE = []
            try: SC.frame(Image.new("RGBA", (W, H)), ps, max(0.0, Tp - 1 / FPS), Tp, icon_img)
            finally: tr, SC.TRACE = SC.TRACE, None
            if ps.get("kind") in ("checklist", "checkrows"):      # у Боша чек-лист с галочками идёт БЕЗ звука (остаётся только клик курсора)
                tr = [x for x in tr if x[0] == "click"]
            special = {}
            for k, t, kw in tr:
                if k in ("click", "check", "cross", "ring"): special[round(t, 2)] = k
            for t, k in sorted(special.items()):
                if k == "click": add(t, "click")
                elif k == "check": add(t, "pik")
                else: add(t + (0.05 if k == "ring" else 0.0), "bloop")
            sp = list(special)
            piks([t for k, t, kw in tr if k == "el" and t > 0.25 and all(abs(t - x) > 0.12 for x in sp)])
        elif typ == "big":
            add(0.1, "pik", -2)
            if spec_num(ps.get("from")) != spec_num(ps.get("to")): ticks(0.15, 0.9)
            if ps.get("sub"): add(1.0, "pik", -2)
        elif typ == "quiz":
            add(ps.get("_rev", 99), "bloop")
            if ps.get("sub"): add(ps.get("_rev", 99) + 0.35, "pik", -2)
        elif typ == "list":
            items = ps["items"]; done = ps.get("done", 0); gap = min(1.1, (Tp - 1.0) / max(1, len(items) - done))
            piks([0.2 + (i - done) * gap for i in range(done, len(items))])
        elif typ == "grid":
            nn = len(ps["items"])
            for i in range(nn): add(0.15 + i * min(0.55, (Tp - 1.2) / nn) + 0.2, "bloop")
        elif typ == "say":
            for j in range(len(ps["lines"])): add(0.15 + 0.35 * j + 0.04, "bloop")
            if ps.get("strike") is not None: add(0.15 + 0.35 * ps["strike"] + 0.8, "pik")
        elif typ == "leverage":
            rows = ps["rows"]; piks([0.4 + i * min(1.4, (Tp - 1.5) / len(rows)) for i in range(len(rows))])
        elif typ == "strategy":
            add(0.1, "pik"); ticks(0.2, 1.0); add(1.2, "pik", -2)
            if ps.get("below"): add(2.4, "pik", -2)
    elif kind == "tv":
        meta = json.load(open(os.path.join(TVDIR, ps["rec"] + ".json"), encoding="utf-8")); cur = meta["cursor"]
        fmap = tv_fmap(meta, int(round(Tp * FPS)))
        steps = [st for st in meta.get("log", []) if "f0" in st and "f1" in st]
        def step_of(fi): return next((st.get("do") for st in steps if st["f0"] <= fi < st["f1"]), None)
        seen = set()
        for j, fi in enumerate(fmap):                         # щелчок — только когда курсор рисует, не когда тащит/зумит график
            if fi < len(cur) and cur[fi][2] and (fi == 0 or not cur[fi - 1][2]) and fi not in seen:
                seen.add(fi)
                if step_of(fi) in TV_DRAW: add(j / FPS, "click")
        for st in steps:                                      # разметка дорисована — «блуп», как пометка на графике у Боша
            if st.get("do") in TV_DRAW:
                j = next((j for j, fi in enumerate(fmap) if fi >= st["f1"] - 1), None)
                if j is not None: add(j / FPS + 0.08, "bloop")
        # текст поверх графика (плашка сверху «ДО 53 000 — ЕЩЁ ≈ 7 000 $», штамп) — БЕЗ звука (владелец 01.12.2026)
    # на ведущем звуков НЕТ — ни на словах снизу, ни на словах за головой (владелец 30.11.2026: «где просто текст идёт, где ещё чел — не нужно»)
    if ps.get("stamp") and kind != "tv": add(ps["stamp"]["_at"] + 0.16, "thud")
    return ev


def spec_num(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def sfx_events(ep):
    """Все звуки ролика. Склейки тихие (у Боша звук на склейке ≈1 раз из 7–20); свуш — только когда один график TradingView
    сразу сменяется другим (смена шага/вида графика)."""
    L, mont, plan, fb, app = load(ep); ev = []; prev = None
    for i, m in enumerate(mont):
        for pk, tp, np_, ps in pieces_of(ep, i, fb[i] / FPS, fb[i + 1] - fb[i], plan.get(i, {}), m["kind"]):
            if pk == "tv" and prev and prev[0] == "tv" and prev[1] != ps.get("rec") and tp > 0.5:
                ev.append({"t": tp - 0.15, "k": "whoosh", "db": 0.0, "pan": 0.0})
            ev += piece_sfx(pk, tp, np_ / FPS, ps); prev = (pk, ps.get("rec"))
    return sorted(ev, key=lambda e: e["t"])


# ---------------- сборка ----------------
def load(ep):
    res = json.load(open(os.path.join(ep, "audio", "result_final.json"))); mont = json.load(open(os.path.join(ep, "montage.json")))
    plan = {int(k): v for k, v in json.load(open(os.path.join(ep, "plan.json"), encoding="utf-8")).items()}
    L = res["lines"]; total = res["duration_seconds"]
    # Правило владельца (27.11.2026): ролик ВСЕГДА начинается с нашего ведущего в кадре — никаких Veo/графиков первым кадром.
    if mont and mont[0]["kind"] != "host":
        print(f"!! реплика 0 была «{mont[0]['kind']}» — ставлю ведущего (ролик начинается с персонажа)", flush=True)
        mont[0] = dict(mont[0], kind="host"); plan.setdefault(0, {}).pop("as", None); plan[0].pop("clip", None)
    bounds = [0.0] + [round(L[i]["start"] - 0.06, 3) for i in range(1, len(L))] + [round(total + 0.4, 3)]
    # кадры считаем от общей сетки, чтобы склейка не «плыла»
    fb = [int(round(b * FPS)) for b in bounds]
    app = {}; c = 0
    for i, m in enumerate(mont):
        if m["kind"] == "host" and (i == 0 or mont[i - 1]["kind"] != "host"): c += 1
        app[i] = c
    return L, mont, plan, fb, app


def set_dirs(ep):
    """Записи TradingView и новости — по имени выпуска (samples/tv_scene/<ep>, samples/news/<ep>)."""
    global TVDIR, NEWSDIR
    name = os.path.basename(ep.rstrip("/"))
    TVDIR, NEWSDIR = f"samples/tv_scene/{name}", f"samples/news/{name}"


def brand(ep):
    """Надпись-паттерн на белом фоне карточек: episodes/<ep>/brand.txt (канал «Мэд Инвестор» — «МЭД»), иначе CHANNEL_NAME / «РЫНКИ»."""
    f = os.path.join(ep, "brand.txt")
    return open(f, encoding="utf-8").read().strip() if os.path.exists(f) else NAME


_stamps = {}
def stamp_layer(text, col, size=104):
    """Штамп-печать: рамка + текст, цвет — red/green/ink."""
    k = (text, col, size)
    if k in _stamps: return _stamps[k]
    c = {"red": (225, 29, 46), "green": (22, 150, 70), "ink": (14, 14, 16)}.get(col, (225, 29, 46))
    f = F(fit_size(text, 900, size), 900); tw = ImageDraw.Draw(Image.new("RGB", (4, 4))).textbbox((0, 0), text, font=f)
    w, h = tw[2] - tw[0] + 90, tw[3] - tw[1] + 70
    L = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((7, 7, w - 7, h - 7), 18, outline=c + (255,), width=11)
    d.text((w / 2, h / 2), text, font=f, fill=c + (255,), anchor="mm")
    _stamps[k] = L; return L


def apply_stamp(im, t, st):
    """Штамп падает сверху на карточку (2,2× → 1×) и кадр слегка трясёт. st: {t, _at, x, y, rot, c}."""
    u = (t - st["_at"]) / 0.18
    if u < 0: return im
    L = stamp_layer(st["t"], st.get("c", "red"), st.get("s", 104)); sc = 2.2 - 1.2 * ease_out(u)
    Lr = L.resize((max(1, int(L.width * sc)), max(1, int(L.height * sc))), Image.LANCZOS).rotate(st.get("rot", -10), expand=True, resample=Image.BICUBIC)
    if u < 1: a = np.asarray(Lr).copy(); a[..., 3] = (a[..., 3] * min(1, u * 1.6)).astype(np.uint8); Lr = Image.fromarray(a)
    im = im.convert("RGBA"); im.alpha_composite(Lr, (int(st.get("x", 1330) - Lr.width / 2), int(st.get("y", 800) - Lr.height / 2)))
    v = t - st["_at"] - 0.18
    if 0 <= v < 0.35:                                       # тряска после удара
        dx, dy = 12 * math.sin(v * 70) * (1 - v / 0.35), 8 * math.cos(v * 55) * (1 - v / 0.35)
        a = cv2.warpAffine(np.asarray(im.convert("RGB")), np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
        im = Image.fromarray(a).convert("RGBA")
    return im


_KIND_KEYS = (("front", "host"), ("behind", "host"), ("tg", "host"), ("host", "host"), ("type", "card"), ("id", "news"),
              ("stack", "news"), ("clip", "veo"), ("rec", "tv"))
def piece_kind(p, default):
    if p.get("as"): return p["as"]
    for k, v in _KIND_KEYS:
        if k in p: return v
    return default


def _nw(x): return re.sub(r"[^0-9a-zа-я]", "", x.lower().replace("ё", "е"))


def word_time(ep, line, q):
    """Время (сек, от начала ролика) слова q в реплике line; "слово#2" — второе вхождение; число — сек от начала реплики."""
    res = json.load(open(os.path.join(ep, "audio", "result_final.json")))
    L = res["lines"][line]
    if isinstance(q, (int, float)): return None
    q, nth = (q.split("#") + ["1"])[:2]; nth = int(nth); qn = _nw(q); c = 0
    for w in res["words"]:
        if w["start"] < L["start"] - 0.05 or w["start"] > L["end"]: continue
        if qn and _nw(w["word"]).startswith(qn):
            c += 1
            if c == nth: return w["start"]
    raise SystemExit(f"реплика {line}: слово «{q}» не найдено")


def pieces_of(ep, i, t0, n, spec, kind):
    """seq: длинная реплика → несколько картинок. [{"at": "слово" | сек от начала реплики, ...спецификация}, ...].
    Возвращает [(kind, t0, кадры, spec)] — кадры в сумме = n."""
    seq = spec.get("seq") or [spec]
    starts = []
    for j, p in enumerate(seq):
        at = p.get("at", 0) if j else 0
        ta = word_time(ep, i, at) if isinstance(at, str) else None
        rel = (ta - 0.12 - t0) if ta is not None else float(at)
        starts.append(max(0, min(n, int(round(rel * FPS))) if j else 0))
    out = []
    for j, p in enumerate(seq):
        a, b = starts[j], (starts[j + 1] if j + 1 < len(seq) else n)
        if b - a < 1: continue
        q = dict(p); tp = t0 + a / FPS
        for key in ("stamp",):                                # время штампа — от начала куска
            if q.get(key):
                st = dict(q[key]); at = st.get("at", 0.6)
                st["_at"] = (word_time(ep, i, at) - tp) if isinstance(at, str) else float(at); q[key] = st
        if q.get("type") == "scheme":                         # схемы: "at" у кружков/строк/колонок → время от начала куска
            import scheme as SC
            q = SC.resolve(json.loads(json.dumps(q)), lambda ln, w: word_time(ep, ln, w), i, tp)
        if q.get("type") == "quiz":
            rv = q.get("reveal")
            q["_rev"] = (word_time(ep, i, rv) - tp) if isinstance(rv, str) else float(rv if rv is not None else 99)
        out.append((piece_kind(p, kind), tp, b - a, q))
    return out


def _need_mask(ps): return bool(ps.get("behind") or ps.get("tg") or ps.get("side"))


def host_prev(ep, mont, plan, fb, app, words, i, tp):
    """(сколько планов было, последний план) в этом выходе ведущего до куска (i, tp) — планы идут сквозной чередой по репликам."""
    j = i
    while j > 0 and mont[j - 1]["kind"] == "host" and app[j - 1] == app[i]: j -= 1
    k, last = 0, None
    for jj in range(j, i + 1):
        for pk, tq, nq, ps in pieces_of(ep, jj, fb[jj] / FPS, fb[jj + 1] - fb[jj], plan.get(jj, {}), mont[jj]["kind"]):
            if pk != "host": continue
            if jj == i and tq >= tp - 1e-6: return k, last
            sh = host_shots(words, tq, nq / FPS, ps.get("app", app[jj]), _need_mask(ps), k, last)[2]; k += len(sh); last = sh[-1][1]
    return k, last


def render_seg(args):
    ep, out_dir, i = args
    set_dirs(ep)
    L, mont, plan, fb, app = load(ep)
    n = fb[i + 1] - fb[i]; T = n / FPS; t0 = fb[i] / FPS; kind = mont[i]["kind"]; spec = plan.get(i, {})
    pcs = pieces_of(ep, i, t0, n, spec, kind)
    words = json.load(open(os.path.join(ep, "audio", "result_final.json")))["words"]
    pcs = [(pk, tp, np_, dict(ps, _prev=host_prev(ep, mont, plan, fb, app, words, i, tp)) if pk == "host" else ps) for pk, tp, np_, ps in pcs]
    hmask = host_mask(ep)
    ctx = {"bg": B.background(brand(ep)), "host": Host(ep), "seg": Seg() if any(k == "host" for k, *_ in pcs) and hmask is None else None,
           "hmask": hmask, "words": words}
    out = os.path.join(out_dir, f"seg_{i:03d}.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    last = None
    for pk, tp, np_, ps in pcs:
        Tp = np_ / FPS
        if pk == "host" and kind != "host": raise SystemExit(f"реплика {i}: кусок «ведущий» в не-ведущей реплике — HeyGen тут нет")
        gen = {"host": lambda: r_host(None, ctx, i, tp, Tp, ps, app[i]), "tv": lambda: r_tv(None, ctx, i, tp, Tp, ps),
               "news": lambda: r_news(None, ctx, i, tp, Tp, ps), "veo": lambda: r_veo(None, ctx, i, tp, Tp, ps),
               "card": lambda: r_card(None, ctx, i, tp, Tp, ps)}[pk]()
        k = 0
        for im in gen:
            if k >= np_: break
            if ps.get("stamp"): im = apply_stamp(im, k / FPS, ps["stamp"])
            last = im.convert("RGB").tobytes(); enc.stdin.write(last); k += 1
        while k < np_: enc.stdin.write(last); k += 1          # недостающие кадры — последний кадр
    enc.stdin.close(); enc.wait(); return i, n


def final(ep, out_dir):
    L, mont, plan, fb, app = load(ep)
    lst = os.path.join(out_dir, "list.txt")
    open(lst, "w").write("".join(f"file 'seg_{i:03d}.mp4'\n" for i in range(len(L))))
    out = os.path.join(out_dir, "final.mp4")
    # звук: озвучка + тихий собственный звук Veo-сценок (толпа, уведомления) под голосом
    ins = ["-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(ep, "audio", "voice_chain.wav")]; fl = []; mix = ["[1:a]"]; nin = 2
    vclips = []
    for i, m in enumerate(mont):
        spec = plan.get(i, {}); n = fb[i + 1] - fb[i]
        for pk, tp, np_, ps in pieces_of(ep, i, fb[i] / FPS, n, spec, m["kind"]):
            if pk == "veo" and ps.get("clip"): vclips.append((tp, np_ / FPS, ps))
    for tp, T, spec in vclips:
        k = nin; nin += 1; ms = int(tp * 1000)
        ins += ["-ss", f"{spec.get('start', 0):.2f}", "-i", spec["clip"]]
        fl.append(f"[{k}:a]atrim=0:{T:.2f},afade=t=in:d=0.3,afade=t=out:st={max(0, T - 0.6):.2f}:d=0.6,volume=0.16,adelay={ms}|{ms}[s{k}]"); mix.append(f"[s{k}]")
    if "--no-sfx" not in sys.argv:                          # звуки монтажа (sfx.py) — отдельной дорожкой под голосом
        import sfx as SX
        ev = sfx_events(ep); wav = os.path.join(out_dir, "sfx.wav")
        SX.write_wav(wav, SX.render(ev, fb[-1] / FPS, float(os.environ.get("SFX_DB", "0")))); print(f"звуки: {len(ev)} шт. → {wav}")
        k = nin; nin += 1; ins += ["-i", wav]; fl.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo[x{k}]"); mix.append(f"[x{k}]")
    fc = ";".join(fl + [f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,alimiter=limit=0.95[a]"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out)


if __name__ == "__main__":
    ep, out_dir = sys.argv[1].rstrip("/"), sys.argv[2]; os.makedirs(out_dir, exist_ok=True); set_dirs(ep)
    if "--final" in sys.argv: final(ep, out_dir); sys.exit()
    L = load(ep)[0]; idx = list(range(len(L)))
    if "--only" in sys.argv: idx = [int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 2
    with Pool(jobs, maxtasksperchild=1) as p:
        for i, n in p.imap_unordered(render_seg, [(ep, out_dir, i) for i in idx]): print(f"seg {i:03d}: {n} кадров", flush=True)
