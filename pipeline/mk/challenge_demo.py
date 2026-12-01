"""Демо для владельца: одна сделка челленджа №4 (SOL лонг 29.11, по замороженным правилам) — запись TradingView + курсор,
плашка сделки, счётчик депозита, звуки монтажа, голос Седого. Кадры записи привязаны к словам голоса (якоря)."""
import json, math, os, subprocess, sys
import numpy as np
import scipy.ndimage as ndi
from PIL import Image, ImageDraw
ROOT = "/home/claude/hachdelaet"; sys.path[:0] = [ROOT + "/pipeline/mk", ROOT + "/pipeline"]; os.chdir(ROOT)
import ep_v2 as E, sfx as SX
from voice_chain import CHAIN
from brand_mock import W, H, F, INK, GRN, YEL, ease_out

REC, OUT = sys.argv[1], sys.argv[2]                       # samples/tv_scene/markets_04/demo_sol_long.mp4, выход
EP = "episodes/markets_04_demo/audio/groups/00"
E.TVDIR = os.path.dirname(REC); rid = os.path.basename(REC)[:-4]
meta = json.load(open(os.path.join(E.TVDIR, rid + ".json"))); FPS = E.FPS; nrec = meta["frames"]; cur = meta["cursor"]
S = {s["i"]: s for s in meta["log"] if "i" in s}; pos = next(s for s in S.values() if s["do"] == "position")
words = json.load(open(EP + "/result.json"))["words"]
LEAD = 0.4; CUT, INS = 27.6, 1.6                       # пауза в голосе после «Смотрим, что дальше…» — там дорисовываются свечи
def wt(w, k=0):                                            # время k-го вхождения слова в голосе (+ вступление, + пауза)
    t = [x["start"] for x in words if x["word"].strip(".,!…—").lower() == w][k]; return LEAD + t + (INS if t >= CUT else 0)

vdur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", EP + "/voice.mp3"],
                            capture_output=True, text=True).stdout)
T = LEAD + vdur + INS + 1.0; n = int(T * FPS)
step = lambda do: next(s for s in S.values() if s["do"] == do)
pan, pto = step("pan"), step("position_to"); tgt = [s for s in S.values() if s["do"] == "point"][-1]
A = [(0.0, 0), (wt("два", 1) - 0.1, S[1]["f0"]), (wt("от") - 0.15, S[2]["f0"]), (wt("до") - 0.15, S[3]["f0"]), (wt("пятиминутка") - 0.1, S[4]["f0"]),
     (wt("захожу") - 0.2, pos["f0"]), (wt("семьдесят") - 0.05, pos.get("fe", pos["f0"] + 40))]
if "fs" in pos: A += [(wt("стоп") - 0.1, pos["fs"]), (wt("тейк") - 0.1, pos["ft"])]
A += [(wt("смотрим") - 0.15, S[6]["f0"]), (wt("смотрим") + 1.5, pto["f0"]), (wt("час") - 0.5, tgt["f0"]), (wt("тейк", 1), tgt["f0"] + 27),
      (T, nrec - 1)]
A = sorted(A)
fmap = []
for (ta, fa), (tb, fb) in zip(A, A[1:]):                  # меньше кадров записи, чем речи — 1× и пауза; больше — ускорение
    ja, jb = int(round(ta * FPS)), int(round(tb * FPS)); m = max(1, jb - ja)
    for j in range(m): fmap.append(min(fb - 1, fa + j) if fb - fa <= m else int(fa + (fb - fa) * j / m))
fmap = [max(0, min(nrec - 1, f)) for f in (fmap + [nrec - 1] * n)[:n]]
E.tv_fmap = lambda meta_, n_: fmap                        # r_tv берёт наш план кадров
# «будущее» справа от момента входа скрыто (свечи стёрты), пока не скажем «смотрим, что дальше» — тогда дорисовываются до тейка
v = meta["view"]; bars = (E_ts := __import__("tv_scene").ts_of)(v["to"]) - E_ts(v["from"])
vw = next(x["view"] for x in meta["log"] if "view" in x); sp = (vw["x_to"] - vw["x_from"]) / (bars / 300)
edge0 = vw["x_to"] - ((E_ts(v["to"]) - E_ts(pos_at := "2026-11-29 11:35")) / 300 + 0.5) * sp
shift = np.zeros(nrec)
for f in range(max(1, pan["f0"]), pan["f1"]):
    shift[f] = shift[f - 1] + ((cur[f][0] - cur[f - 1][0]) if cur[f][2] and cur[f - 1][2] else 0)
shift[pan["f1"]:] = shift[pan["f1"] - 1]
e_after = pan["x_after"] - 0.5 * sp; print("край после pan: по курсору", round(edge0 + shift[-1], 1), "по карте", round(e_after, 1))
if abs(edge0 + shift[-1] - e_after) > 0.6 * sp: shift[pan["f1"]:] = e_after - edge0
t_r0, t_r1 = wt("смотрим") + 1.6, wt("тейк", 1) + 0.05; reveal = 22 * sp      # 11:35 → 13:25: 22 пятиминутки
KX = W / meta["clip_css"]["width"]


def unfuture(a, x_css):
    out = a
    if x_css < 1543 and (hx := int(max(x_css, 700) * KX)) < int(1543 * KX):   # верх над шапкой (свечи выше 71): шапку слева не трогать
        out = unfuture_box(out, hx, int(1543 * KX), int(28 * KX), int(74 * KX))
    return unfuture_box(out, int(max(0, x_css * KX)), int(1543 * KX), int(72 * KX), int(866 * KX))


def unfuture_box(a, x0, x1, y0, y1):
    if x0 >= x1: return a
    xc = max(0, x0 - 90); full = a[y0:y1, xc:x1].astype(np.int16)                  # с запасом слева — фон для заливки
    r, g, b = full[..., 0], full[..., 1], full[..., 2]; reg = full
    c = ((g > r + 22) & (g > 52) & (b < g + 6)) | ((r > g + 32) & (r > 62))    # свечи и фитили (тусклые края тоже); синие линии — нет
    c = ndi.binary_opening(c, np.ones((4, 1), bool))                       # тонкие горизонтали (сетка в рамке позиции) — не свечи
    lab = ndi.binary_opening(c, np.ones((1, 70), bool))                   # подписи позиции/уровней — широкие плашки: не трогать
    if lab.any(): c &= ~ndi.binary_dilation(lab | ndi.binary_closing(lab, np.ones((41, 1), bool)), np.ones((3, 9), bool))
    c = ndi.binary_dilation(c, np.ones((5, 7), bool))                      # с краями (сглаживание свечей и фитилей)
    if not c.any(): return a
    hh, ww = c.shape; ar = np.broadcast_to(np.arange(ww), (hh, ww))      # заливка — ближайший нестёртый пиксель строки (ближайший)
    nr = np.minimum.accumulate(np.where(~c, ar, ww)[:, ::-1], axis=1)[:, ::-1]; nl = np.maximum.accumulate(np.where(~c, ar, -1), axis=1)
    src = np.where((nr < ww) & ((nl < 0) | (nr - ar <= ar - nl)), nr, np.maximum(nl, 0)); fill = np.take_along_axis(reg, src[..., None].repeat(3, 2), axis=1).astype(np.float32)
    sm = np.where((nr < ww) | (nl >= 0), 1, 0); bg = np.array([0, 0, 0])
    fill[sm < 1] = bg; c[:, : x0 - xc] = False                              # левее края — не трогаем (только фон для окна)
    out = a.copy(); sub = out[y0:y1, xc:x1]; sub[c] = fill[c].astype(np.uint8); return out


class MaskReader(E.Reader):
    j = -1
    def get(self, idx):
        fr = super().get(idx); MaskReader.j += 1; t = MaskReader.j / FPS
        if t >= t_r1: return fr
        x = edge0 + shift[min(idx, nrec - 1)] + (sp * math.floor(reveal * ease_out(min(1, (t - t_r0) / (t_r1 - t_r0))) / sp + 1e-6) if t > t_r0 else 0)
        return unfuture(fr, x)


E.Reader = MaskReader
spec = {"rec": rid}; PILL = "СДЕЛКА №2 · SOL · ЛОНГ ×16"      # плашка слева сверху: по центру она закрывала тейк
t_hit = wt("плюс") - 0.1; dep0, dep1 = 88.64, 104.89
money = lambda v: f"${v:,.2f}".replace(",", " ").replace(".", ",")


m5 = json.load(open("data/challenge/markets_04/SOL.json"))["m5"]
t_in = __import__("tv_scene").ts_of("2026-11-29 11:35"); ENTRY, STOP, TAKE = 70.03, 69.609, 70.872
QTY = dep0 * 0.10 / (ENTRY - STOP); FEE = 0.0005                      # риск 10 % депозита до стопа, комиссия 0,05 % за сторону
closes = [m5[str(t_in + 300 * i)][3] for i in range(22)]               # 11:35 … 13:20 (на 13:20 — тейк)
j_of = lambda f: next((j for j, x in enumerate(fmap) if x >= f), n - 1)
t_open, t_stop, t_take = j_of(pos.get("fe", 0) + 2) / FPS, j_of(pos.get("ft", pos["f1"])) / FPS, j_of(pos["f1"] - 1) / FPS
num = lambda v, d=2: f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def overlay(im, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    p = min(1.0, max(0.0, (t - 0.3) / 0.4))
    if p > 0:
        f = F(40, 900); w = d.textlength(PILL, font=f) + 52; px, py = 96, 92 - 30 * (1 - ease_out(p))
        d.rounded_rectangle((px, py, px + w, py + 70), 35, fill=YEL + (int(255 * min(1, p * 2)),))
        d.text((px + w / 2, py + 35), PILL, font=f, fill=INK + (int(255 * min(1, p * 2)),), anchor="mm")
    # нижняя панель «в сделке» (как терминал под графиком): позиция, вход, цена, стоп, тейк, PnL, депозит
    a = min(1.0, max(0.0, (t - 0.6) / 0.35))
    if a <= 0: im.alpha_composite(lay); return
    x0, x1, y0, y1 = 96, 1800, 884, 1024
    d.rounded_rectangle((x0, y0, x1, y1), 22, fill=(22, 24, 30, int(238 * a)), outline=(70, 74, 86, int(255 * a)), width=2)
    A = lambda c, k=1.0: tuple(c[:3]) + (int(255 * a * k),)
    u = min(1.0, max(0.0, (t - t_hit) / 0.9)); dep = dep0 + (dep1 - dep0) * ease_out(u)
    hdr = F(24, 800); val = F(38, 900); grey = (140, 146, 160)
    d.text((x1 - 36, y0 + 22), "ДЕПОЗИТ", font=hdr, fill=A(grey), anchor="ra")
    d.text((x1 - 36, y0 + 60), num(dep) + " $", font=val, fill=A((255, 255, 255)), anchor="ra")
    if t < t_open:
        d.text((x0 + 36, y0 + 22), "ПОЗИЦИИ", font=hdr, fill=A(grey))
        d.text((x0 + 36, y0 + 60), "Открытых позиций нет — ждём пробой коридора", font=F(34, 700), fill=A((200, 204, 214)))
        im.alpha_composite(lay); return
    closed = t >= t_r1 - 0.05
    if closed: price = TAKE
    elif t > t_r0:
        k = int(reveal * ease_out(min(1, (t - t_r0) / (t_r1 - t_r0))) / sp); price = closes[k - 1] if k >= 1 else ENTRY
    else: price = ENTRY
    pnl = 16.25 if closed else QTY * (price - ENTRY) - QTY * ENTRY * FEE
    cols = [("ПОЗИЦИЯ", "SOL/USD · ЛОНГ ×16", (255, 255, 255)), ("ВХОД", num(ENTRY), (255, 255, 255)),
            ("ЦЕНА", num(price), (255, 255, 255)), ("СТОП", num(STOP) if t >= t_stop else "—", (242, 54, 69)),
            ("ТЕЙК", num(TAKE) if t >= t_take else "—", (8, 190, 150)),
            ("ЗАКРЫТО: ТЕЙК" if closed else "PnL", ("+" if pnl >= 0 else "−") + num(abs(pnl)) + " $", (8, 200, 150) if pnl >= 0 else (242, 70, 80))]
    xs = [x0 + 36, x0 + 540, x0 + 720, x0 + 900, x0 + 1080, x0 + 1260]
    for (h, v, c), x in zip(cols, xs):
        d.text((x, y0 + 22), h, font=hdr, fill=A(grey)); d.text((x, y0 + 60), v, font=val, fill=A(c))
    im.alpha_composite(lay)


enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "/tmp/demo_v.mp4"], stdin=subprocess.PIPE)
for j, im in enumerate(E.r_tv(None, {}, 0, 0.0, n / FPS, spec)):
    overlay(im, j / FPS); enc.stdin.write(im.convert("RGB").tobytes())
enc.stdin.close(); enc.wait()
# звуки (правила №4+): клик — нажатие курсора; блуп — позиция готова; счётчик депозита — пик + тики. Плашка сверху — без звука.
ev, seen = [], set()
for j, f in enumerate(fmap):
    if f < len(cur) and cur[f][2] and (f == 0 or not cur[f - 1][2]) and f not in seen: seen.add(f); ev.append({"t": j / FPS, "k": "click"})
j_pos = next(j for j, f in enumerate(fmap) if f >= pos["f1"] - 1); ev.append({"t": j_pos / FPS + 0.08, "k": "bloop"})
ev.append({"t": t_hit, "k": "pik", "db": -2})
for i in range(1, 13): ev.append({"t": t_hit + 0.05 + 0.9 * (1 - (1 - i / 12) ** (1 / 3)), "k": "tick"})
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", EP + "/voice.mp3", "-filter_complex",
                f"[0]asplit[a][b];[a]atrim=0:{CUT}[a1];[b]atrim={CUT},asetpts=PTS-STARTPTS[b1];aevalsrc=0:d={INS}:s=44100[z];"
                f"[a1][z][b1]concat=n=3:v=0:a=1,adelay={int(LEAD * 1000)},{CHAIN}", "-ar", "48000", "-ac", "1", "/tmp/demo_voice.wav"], check=True)
st = SX.render(ev, T); v = SX._read_mono("/tmp/demo_voice.wav")[: len(st)]; st[: len(v)] += v[:, None] * 10 ** (-3 / 20)
SX.write_wav("/tmp/demo_a.wav", st[: int(T * SX.SR)])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/demo_v.mp4", "-i", "/tmp/demo_a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", OUT], check=True)
print(OUT, f"{T:.1f} с; клики {len(seen)}; якоря", [(round(a, 2), b) for a, b in A])
