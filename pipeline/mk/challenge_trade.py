"""Сцена одной сделки челленджа №4 по конфигу: запись TradingView (tv_scene) + курсор, будущее справа от входа стёрто и
открывается свечами по словам голоса, плашка сделки, нижняя панель «в сделке» (позиция, вход, цена, стоп, тейк, PnL, депозит),
звуки монтажа (клик — нажатие курсора, блуп — позиция готова, пик + тики — депозит), голос Седого (Daniel v4, цепочка).

    python3 pipeline/mk/challenge_trade.py scenes/<scene>.json out.mp4

Конфиг (все слова — как в result.json озвучки, без знаков; k — номер вхождения слова, с 0):
  rec            mp4 записи tv_scene (рядом — .json журнала)
  voice_dir      папка группы озвучки (voice.mp3 + result.json)
  lead           пауза перед голосом, с
  pill           текст плашки слева сверху
  trade          {coin, side, lev, entry, stop, take, t_in ("YYYY-MM-DD HH:MM" UTC), exit, why, pnl, dep_before, dep_after, bars}
                 bars — сколько 5-минуток от входа до выхода (включая свечу выхода)
  anchors        [[слово, k, сдвиг, цель]] — цель: "step:N" (начало шага N записи), "pos.f0|fe|fs|ft|f1", "tgt", "tgt+N", "end"
  reveal         [[слово, k, сдвиг, свечей]] — сколько свечей после входа открыто к этому слову (между — по ступенькам)
  be_at, close_at, dep_at   [слово, k, сдвиг] — стоп в безубыток (панель), сделка закрыта (панель), счёт депозита (панель + звук)
  time           плашка времени рядом с плашкой сделки («21:00 МСК»)
  panel          false — без нижней панели и звука депозита
  example        true — пример правил: панель есть, вместо депозита «ПРИМЕР», без итога и звука депозита
  end_target     цель последнего кадра (по умолчанию конец записи), напр. "pos.f1" — хук без исхода
  result         true (по умолчанию) — крупная подпись итога («+30,83 $») после счёта депозита
  mark           {"at": [слово, k, сдвиг], "dur": с, "t": "YYYY-MM-DD HH:MM" UTC, "p": [низ, верх]} — жёлтая рамка вокруг свечи
  Свечи после выхода (reveal > bars) — с плашкой «ПОСЛЕ ВЫХОДА».
"""
import json, math, os, subprocess, sys
import numpy as np
import scipy.ndimage as ndi
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT + "/pipeline/mk", ROOT + "/pipeline"]; os.chdir(ROOT)
import ep_v2 as E, sfx as SX
from voice_chain import CHAIN
from brand_mock import W, H, F, INK, YEL, ease_out
from tv_scene import ts_of

C = json.load(open(sys.argv[1], encoding="utf-8")); OUT = sys.argv[2]
REC = C["rec"]; E.TVDIR = os.path.dirname(REC); rid = os.path.basename(REC)[:-4]
meta = json.load(open(os.path.join(E.TVDIR, rid + ".json"))); FPS = E.FPS; nrec = meta["frames"]; cur = meta["cursor"]
S = {s["i"]: s for s in meta["log"] if "i" in s}; pos = next(s for s in S.values() if s["do"] == "position")
tgt = [s for s in S.values() if s["do"] == "point"][-1]
VD = C["voice_dir"]; words = json.load(open(VD + "/result.json"))["words"]; LEAD = C.get("lead", 0.4)
norm = lambda w: w.strip(".,!?…—:;«»\"").lower()


def wt(w, k=0, off=0.0):
    ts = [x["start"] for x in words if norm(x["word"]) == w]
    if len(ts) <= k: sys.exit(f"нет слова «{w}» №{k} в озвучке")
    return LEAD + ts[k] + off


vdur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", VD + "/voice.mp3"],
                            capture_output=True, text=True).stdout)
T = LEAD + vdur + C.get("tail", 1.2); n = int(T * FPS)


def target(s):
    if s == "end": return nrec - 1
    if s.startswith("step:"): return S[int(s[5:])]["f0"]
    if s.startswith("pos."): return pos.get(s[4:], pos["f1"])
    if s.startswith("tgt"): return tgt["f0"] + (int(s[4:]) if "+" in s else 0)
    raise ValueError(s)


A = sorted([(0.0, 0)] + [(wt(w, k, o), target(g)) for w, k, o, g in C["anchors"]] + [(T, target(C.get("end_target", "end")))])
fmap = []
for (ta, fa), (tb, fb) in zip(A, A[1:]):                  # меньше кадров записи, чем речи — 1× и пауза; больше — ускорение
    ja, jb = int(round(ta * FPS)), int(round(tb * FPS)); m = max(1, jb - ja)
    for j in range(m): fmap.append(min(fb - 1, fa + j) if fb - fa <= m else int(fa + (fb - fa) * j / m))
fmap = [max(0, min(nrec - 1, f)) for f in (fmap + [nrec - 1] * n)[:n]]
for i in range(1, n): fmap[i] = max(fmap[i], fmap[i - 1])     # кадры записи читаются только вперёд
E.tv_fmap = lambda meta_, n_: fmap

# ---- будущее справа от входа: стёрто, открывается свечами по словам ----
v = meta["view"]; vw = next(x["view"] for x in meta["log"] if "view" in x)
sp = (vw["x_to"] - vw["x_from"]) / ((ts_of(v["to"]) - ts_of(v["from"])) / 300)
tr = C["trade"]; t_in = ts_of(tr["t_in"])
edge0 = vw["x_to"] - ((ts_of(v["to"]) - t_in) / 300 + 0.5) * sp
shift = np.zeros(nrec); pan = next((s for s in S.values() if s["do"] == "pan"), None)
if pan:
    for f in range(max(1, pan["f0"]), pan["f1"]):
        shift[f] = shift[f - 1] + ((cur[f][0] - cur[f - 1][0]) if cur[f][2] and cur[f - 1][2] else 0)
    shift[pan["f1"]:] = shift[pan["f1"] - 1]
    e_after = pan["x_after"] - 0.5 * sp
    if abs(edge0 + shift[-1] - e_after) > 0.6 * sp: shift[pan["f1"]:] = e_after - edge0
RV = sorted((wt(w, k, o), b) for w, k, o, b in C["reveal"])


def bars_at(t):
    k = 0
    for tt, b in RV:
        if t >= tt: k = b
    return k


KX = W / meta["clip_css"]["width"]


def unfuture(a, x_css):
    out = a
    if x_css < 1547 and (hx := int(max(x_css, 700) * KX)) < int(1547 * KX):   # верх над шапкой: шапку слева не трогать
        out = unfuture_box(out, hx, int(1547 * KX), int(28 * KX), int(74 * KX))
    return unfuture_box(out, int(max(0, x_css * KX)), int(1547 * KX), int(72 * KX), int(866 * KX))


def unfuture_box(a, x0, x1, y0, y1):
    if x0 >= x1: return a
    xc = max(0, x0 - 90); reg = a[y0:y1, xc:x1].astype(np.int16)
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    c = ((g > r + 30) & (g > 75) & (b < g + 6)) | ((r > g + 45) & (r > 110))   # свечи и фитили; заливки рамки и синие линии — нет
    zg = (r < 15) & (g >= 38) & (g <= 75) & (b < g); zr = (g < 32) & (r >= 58) & (r <= 140) & (b < 60)   # «пройденная» часть рамки ярче —
    zone = zg | zr | ((r < 9) & (abs(g - 32) < 9) & (abs(b - 26) < 9)) | ((abs(r - 47) < 12) & (g < 22) & (b < 26))
    blue = (b > r + 60) & (b > g + 20); white = r + g + b > 560
    c = c | ((r + g + b > 100) & ~zone & ~blue & ~white)                          # прочее в будущем (пунктир входа→выхода рамки) — стереть
    reg[zg] = (2, 32, 26); reg[zr] = (47, 10, 13)                                  # выдаёт будущее: красим как обычную заливку
    thin = c & ~ndi.binary_opening(c, np.ones((4, 1), bool))                  # тонкие по высоте: сетка/линии — или плоские свечи (доджи)
    longh = ndi.binary_opening(thin, np.ones((1, max(9, int(2.5 * sp * KX))), bool))   # длинные горизонтали — сетка и линии, их оставляем
    c = c & ~longh                                                             # короткие тонкие черточки — это свечи: стираем (раньше оставались следы)
    lab = ndi.binary_opening(c, np.ones((1, 70), bool))                       # подписи — широкие плашки: не трогать
    if lab.any(): c &= ~ndi.binary_dilation(lab | ndi.binary_closing(lab, np.ones((41, 1), bool)), np.ones((3, 9), bool))
    c = ndi.binary_dilation(c, np.ones((5, 7), bool))
    if not c.any() and not (zg | zr)[:, x0 - xc:].any(): return a
    hh, ww = c.shape; ar = np.broadcast_to(np.arange(ww), (hh, ww))          # заливка — ближайший нестёртый пиксель строки
    nr = np.minimum.accumulate(np.where(~c, ar, ww)[:, ::-1], axis=1)[:, ::-1]; nl = np.maximum.accumulate(np.where(~c, ar, -1), axis=1)
    src = np.where((nr < ww) & ((nl < 0) | (nr - ar <= ar - nl)), nr, np.maximum(nl, 0))
    fill = np.take_along_axis(reg, src[..., None].repeat(3, 2), axis=1); fill[(nr >= ww) & (nl < 0)] = 0
    c[:, : x0 - xc] = False; zz = (zg | zr); zz[:, : x0 - xc] = False
    out = a.copy(); sub = out[y0:y1, xc:x1]; sub[zz] = reg[zz].astype(np.uint8); sub[c] = fill[c].astype(np.uint8); return out


class MaskReader(E.Reader):
    j = -1; key = None; out = None
    def get(self, idx):
        fr = super().get(idx); MaskReader.j += 1; t = MaskReader.j / FPS
        x = edge0 + shift[min(idx, nrec - 1)] + sp * bars_at(t)          # после выхода будущее тоже скрыто
        if MaskReader.key != (idx, round(x, 1)):                           # тот же кадр записи и тот же край — маска уже готова
            MaskReader.key, MaskReader.out = (idx, round(x, 1)), unfuture(fr, x)
        return MaskReader.out


E.Reader = MaskReader

# ---- панель «в сделке» ----
m5 = json.load(open(f"data/challenge/markets_04/{tr['coin']}.json"))["m5"]
closes = [m5[str(t_in + 300 * i)][3] for i in range(tr["bars"])]
L = tr["side"] == "long"; ENTRY, STOP, TAKE = tr["entry"], tr["stop"], tr["take"]; FEE = 0.0005
NOTIONAL = tr["dep_before"] * tr.get("lev", 10); QTY = NOTIONAL / ENTRY
j_of = lambda f: next((j for j, x in enumerate(fmap) if x >= f), n - 1)
t_open, t_stop, t_take = j_of(pos.get("fe", 0) + 2) / FPS, j_of(pos.get("ft", pos["f1"])) / FPS, j_of(pos["f1"] - 1) / FPS
t_be = wt(*C["be_at"]) if C.get("be_at") else 1e9
t_close = wt(*C["close_at"]); t_dep = wt(*C["dep_at"])
num = lambda v, d=None: f"{v:,.{d if d is not None else (2 if abs(v) >= 1 else 6)}f}".replace(",", " ").replace(".", ",")
px = lambda v: num(v, 0 if v >= 10000 else 1 if v >= 1000 else 2 if v >= 10 else 4 if v >= 0.1 else 6)
WHY = {"тейк": "ЗАКРЫТО: ТЕЙК", "стоп": "ЗАКРЫТО: СТОП", "безубыток": "ЗАКРЫТО: Б/У", "не пошла": "ВЫШЕЛ: НЕ ПОШЛА",
       "фиксация на откате": "ЗАФИКСИРОВАЛ", "фиксация у уровня": "ЗАФИКСИРОВАЛ", "фиксация у круглого числа": "ЗАФИКСИРОВАЛ",
       "время": "ЗАКРЫТО ПО ВРЕМЕНИ", "конец суток": "ЗАКРЫТО"}
SIDE = f"{tr['coin']}/USD · {'ЛОНГ' if L else 'ШОРТ'} ×{int(tr.get('lev', 10))}"; PILL = C["pill"]


def overlay(im, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    p = min(1.0, max(0.0, (t - 0.3) / 0.4))
    if p > 0:
        f = F(40, 900); w = d.textlength(PILL, font=f) + 52; x, y = 96, 92 - 30 * (1 - ease_out(p))
        d.rounded_rectangle((x, y, x + w, y + 70), 35, fill=YEL + (int(255 * min(1, p * 2)),))
        d.text((x + w / 2, y + 35), PILL, font=f, fill=INK + (int(255 * min(1, p * 2)),), anchor="mm")
        xt = x + w + 16
        if C.get("time"):
            tw = d.textlength(C["time"], font=F(34, 800)) + 40
            d.rounded_rectangle((xt, y + 8, xt + tw, y + 62), 27, fill=(22, 24, 30, int(235 * min(1, p * 2))))
            d.text((xt + tw / 2, y + 35), C["time"], font=F(34, 800), fill=(255, 255, 255, int(255 * min(1, p * 2))), anchor="mm"); xt += tw + 16
        if bars_at(t) > tr["bars"]:
            q = min(1.0, (t - next(tt for tt, b in RV if b > tr["bars"])) / 0.3); aw = d.textlength("ПОСЛЕ ВЫХОДА", font=F(34, 900)) + 40
            d.rounded_rectangle((xt, y + 8, xt + aw, y + 62), 27, fill=(255, 255, 255, int(240 * q)))
            d.text((xt + aw / 2, y + 35), "ПОСЛЕ ВЫХОДА", font=F(34, 900), fill=INK + (int(255 * q),), anchor="mm")
    if MK:
        q = min(1.0, max(0.0, (t - MK[0]) / 0.35)) * min(1.0, max(0.0, (MK[0] + MK[1] - t) / 0.4))
        if q > 0:
            x0m, y0m, x1m, y1m = MK[2]
            d.rounded_rectangle((x0m, y0m, x1m, y1m), 14, outline=YEL + (int(255 * q),), width=7)
    if C.get("result", True) and C.get("panel", True) and not C.get("example") and t >= t_dep:
        q = min(1.0, (t - t_dep) / 0.25) * min(1.0, max(0.0, (t_dep + 2.4 - t) / 0.4))
        if q > 0:
            s_ = ("+" if tr["pnl"] >= 0 else "−") + num(abs(tr["pnl"]), 2) + " $"; fr_ = F(150, 900)
            col = (8, 200, 150) if tr["pnl"] >= 0 else (242, 70, 80); cx, cy = W // 2, 440 - int(30 * (1 - ease_out(min(1.0, (t - t_dep) / 0.35))))
            tw = d.textlength(s_, font=fr_)
            d.rounded_rectangle((cx - tw / 2 - 50, cy - 105, cx + tw / 2 + 50, cy + 105), 40, fill=(255, 255, 255, int(235 * q)))
            d.text((cx, cy), s_, font=fr_, fill=col + (int(255 * q),), anchor="mm")
    a = min(1.0, max(0.0, (t - 0.6) / 0.35))
    if not C.get("panel", True): a = 0
    if a <= 0: im.alpha_composite(lay); return
    x0, x1, y0, y1 = 96, 1800, 884, 1024
    d.rounded_rectangle((x0, y0, x1, y1), 22, fill=(22, 24, 30, int(238 * a)), outline=(70, 74, 86, int(255 * a)), width=2)
    A_ = lambda c: tuple(c[:3]) + (int(255 * a),)
    u = min(1.0, max(0.0, (t - t_dep) / 0.9)); dep = tr["dep_before"] + (tr["dep_after"] - tr["dep_before"]) * ease_out(u)
    hdr = F(24, 800); val = F(36, 900); grey = (140, 146, 160)
    d.text((x1 - 36, y0 + 22), "СЧЁТ" if C.get("example") else "ДЕПОЗИТ", font=hdr, fill=A_(grey), anchor="ra")
    d.text((x1 - 36, y0 + 60), "ПРИМЕР" if C.get("example") else num(dep, 2) + " $", font=val, fill=A_(YEL if C.get("example") else (255, 255, 255)), anchor="ra")
    if t < t_open:
        d.text((x0 + 36, y0 + 22), "ПОЗИЦИИ", font=hdr, fill=A_(grey))
        d.text((x0 + 36, y0 + 60), "Открытых позиций нет — ждём пробой коридора", font=F(34, 700), fill=A_((200, 204, 214)))
        im.alpha_composite(lay); return
    closed = t >= t_close; k = bars_at(t)
    price = tr["exit"] if closed else (closes[min(k, len(closes)) - 1] if k >= 1 else ENTRY)
    pnl = tr["pnl"] if closed else QTY * (price - ENTRY) * (1 if L else -1) - NOTIONAL * FEE
    be = t >= t_be
    cols = [("ПОЗИЦИЯ", SIDE, (255, 255, 255)), ("ВХОД", px(ENTRY), (255, 255, 255)), ("ЦЕНА", px(price), (255, 255, 255)),
            ("СТОП" + (" · Б/У" if be else ""), (px(ENTRY) if be else px(STOP)) if t >= t_stop else "—", (242, 54, 69) if not be else (200, 204, 214)),
            ("ТЕЙК", px(TAKE) if t >= t_take else "—", (8, 190, 150)),
            (WHY.get(tr["why"], "ЗАКРЫТО") if closed else "PnL", ("+" if pnl >= 0 else "−") + num(abs(pnl), 2) + " $",
             (8, 200, 150) if pnl >= 0 else (242, 70, 80))]
    for (h, vv, c), x in zip(cols, [x0 + 36, x0 + 540, x0 + 720, x0 + 900, x0 + 1080, x0 + 1260]):
        d.text((x, y0 + 22), h, font=hdr, fill=A_(grey)); d.text((x, y0 + 60), vv, font=val, fill=A_(c))
    im.alpha_composite(lay)


MK = None
if C.get("mark"):                                                   # рамка вокруг свечи: цена → y по рамке позиции (тейк/стоп)
    mk = C["mark"]; bx = pos["box"]; kk = (bx[1] - bx[0]) / (STOP - TAKE) if L else (bx[1] - bx[0]) / (TAKE - STOP)
    y_of = lambda p_: (bx[0] + (p_ - (TAKE if L else STOP)) * kk) * KX
    xm = (edge0 - ((t_in - ts_of(mk["t"])) / 300 - 0.5) * sp) * KX
    MK = (wt(*mk["at"]), mk.get("dur", 4.0), (xm - 0.9 * sp * KX, min(y_of(mk["p"][1]), y_of(mk["p"][0])) - 22,
                                              xm + 0.9 * sp * KX, max(y_of(mk["p"][1]), y_of(mk["p"][0])) + 22))
TMP = f"/tmp/ct_{os.getpid()}"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", TMP + "_v.mp4"], stdin=subprocess.PIPE)
for j, im in enumerate(E.r_tv(None, {}, 0, 0.0, n / FPS, {"rec": rid})):
    overlay(im, j / FPS); enc.stdin.write(im.convert("RGB").tobytes())
enc.stdin.close(); enc.wait()
# звуки №4: клик — нажатие курсора; блуп — позиция готова; депозит — пик + тики. Плашки/панель — без звука.
ev, seen = [], set()
for j, f in enumerate(fmap):
    if f < len(cur) and cur[f][2] and (f == 0 or not cur[f - 1][2]) and f not in seen: seen.add(f); ev.append({"t": j / FPS, "k": "click"})
ev.append({"t": j_of(pos["f1"] - 1) / FPS + 0.08, "k": "bloop"})
if C.get("panel", True) and not C.get("example") and t_dep < T:
    ev.append({"t": t_dep, "k": "pik", "db": -2})
    for i in range(1, 13): ev.append({"t": t_dep + 0.05 + 0.9 * (1 - (1 - i / 12) ** (1 / 3)), "k": "tick"})
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", VD + "/voice.mp3", "-af", f"adelay={int(LEAD * 1000)},{CHAIN}", "-ar", "48000", "-ac", "1",
                TMP + "_voice.wav"], check=True)
st = SX.render(ev, T); vo = SX._read_mono(TMP + "_voice.wav")[: len(st)]; st[: len(vo)] += vo[:, None] * 10 ** (-3 / 20)
SX.write_wav(TMP + "_a.wav", st[: int(T * SX.SR)])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", TMP + "_v.mp4", "-i", TMP + "_a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", OUT], check=True)
[os.remove(TMP + x) for x in ("_v.mp4", "_a.wav", "_voice.wav") if os.path.exists(TMP + x)]
print(OUT, f"{T:.1f} с; клики {len(seen)}; якоря", [(round(a, 2), b) for a, b in A])
