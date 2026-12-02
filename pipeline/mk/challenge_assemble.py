"""Сборка ролика челленджа №4 (сценарий v2): Седой в кадре (начало) → «как я торгую» → сделки 1–12 → Седой (финал).
Седой (финал). Сцены — готовые mp4 challenge_trade.py; Седой — видео HeyGen (если есть) или фото с медленным наездом и наш голос.

    python3 pipeline/mk/challenge_assemble.py <scenes_dir> <out.mp4> [--intro heygen_intro.mp4] [--final heygen_final.mp4]

Начало — Седой в кадре (группа озвучки 00; HeyGen --intro) с титром и врезкой графика №12 (t00.mp4) на «биткоин дал самый сильный
сигнал… заход»; сдвиг HeyGen относительно нашего аудио ищется по корреляции звука. На начало — титр «24 ЧАСА · $1000 · ×10»,
на финал — плашки итога по словам группы 14. Рядом с out.mp4 пишется out_chapters.txt (тайм-коды для описания)."""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT + "/pipeline/mk"]; os.chdir(ROOT)
from voice_chain import CHAIN
from brand_mock import F, INK, YEL
import challenge_inserts as I

ap = argparse.ArgumentParser(); ap.add_argument("scenes"); ap.add_argument("out")
ap.add_argument("--intro", help="HeyGen начала (группа 00)"); ap.add_argument("--final"); a = ap.parse_args()
EP = "episodes/markets_04"; TMP = "/tmp/asm04"; os.makedirs(TMP, exist_ok=True)
HOST = "samples/images/fin_host03/center.png"; W, H, FPS = 1920, 1080, 30
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
norm = lambda w: w.strip(".,!?…—:;«»\"").lower()
dur = lambda f: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                     capture_output=True, text=True).stdout)
run = lambda *c: subprocess.run(list(c), check=True)


def words(gdir):
    return [(norm(x["word"]), x["start"], x["end"]) for x in json.load(open(gdir + "/result.json"))["words"]]


def pcm(f, sr=8000):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32)


def offset(video, voice):                     # где в звуке HeyGen начинается наша озвучка (с): корреляция огибающих, сдвиг −1…4 с
    env = lambda a: np.sqrt((a[: len(a) // 80 * 80].reshape(-1, 80) ** 2).mean(1))
    x, y = env(pcm(video)), env(pcm(voice)); best = (-2.0, 0)
    for lag in range(-100, 400):
        a_, b_ = x[max(0, lag):], y[max(0, -lag):]; m = min(len(a_), len(b_))
        if m < 300: continue
        c = float(np.corrcoef(a_[:m], b_[:m])[0, 1])
        if c > best[0]: best = (c, lag)
    print(f"HeyGen {os.path.basename(video)}: сдвиг {best[1] / 100:.2f} с, совпадение {best[0]:.2f}")
    if best[0] < 0.5: sys.exit(f"HeyGen {video}: звук не совпадает с нашей озвучкой ({best[0]:.2f}) — не тот файл?")
    return best[1] / 100


def cards(items, tag):                        # плашки по времени: [(t0, t1, строка1, строка2)] → [(png, t0, t1)]
    out = []
    for i, (t0, t1, l1, l2) in enumerate(items):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 760
        f1, f2 = F(64, 900), F(48, 800)
        w1 = d.textlength(l1, font=f1) + 64; d.rounded_rectangle((96, y, 96 + w1, y + 96), 18, fill=YEL + (255,))
        d.text((96 + 32, y + 48), l1, font=f1, fill=INK + (255,), anchor="lm")
        if l2:
            w2 = d.textlength(l2, font=f2) + 56; d.rounded_rectangle((96, y + 112, 96 + w2, y + 192), 16, fill=(255, 255, 255, 245))
            d.text((96 + 28, y + 152), l2, font=f2, fill=INK + (255,), anchor="lm")
        p = f"{TMP}/{tag}_{i}.png"; im.save(p); out.append((p, t0, t1))
    return out


def host(tag, voice, t0, t1, heygen=None, hoff=0.0, overlays=(), cut=None, cuts=()):
    """Седой: кусок HeyGen [t0, t1] нашего аудио (со сдвигом hoff) или фото с наездом + голос; поверх — плашки;
    cut=(видео, с какой секунды, c0, c1) — врезка другого видео (без звука) на весь кадр с c0 по c1."""
    out = f"{TMP}/{tag}.mp4"; d_ = t1 - t0 + 0.35
    if heygen:
        ins = ["-ss", f"{max(0, t0 + hoff - 0.1):.3f}", "-t", f"{d_:.3f}", "-i", heygen]
        vf = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS}[v0]"
        af = "[0:a]anull[a]"                      # звук HeyGen — наш голос, уже с цепочкой
    else:
        ins = ["-loop", "1", "-t", f"{d_:.3f}", "-i", HOST, "-ss", f"{max(0, t0 - 0.1):.3f}", "-t", f"{d_:.3f}", "-i", voice]
        n = int(d_ * FPS)
        vf = (f"[0:v]scale=2880:-2,zoompan=z='1.0+0.06*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},"
              f"setsar=1[v0]")
        af = f"[1:a]{CHAIN}[a]"
    chain, last = vf, "v0"; nin = 1 if heygen else 2
    for ci, (cv, cs, c0, c1) in enumerate(([cut] if cut else []) + list(cuts)):
        ins += ["-ss", f"{cs:.3f}", "-t", f"{c1 - c0:.3f}", "-i", cv]
        chain += (f";[{nin}:v]scale={W}:{H},setsar=1,fps={FPS},format=yuva420p,fade=t=in:st=0:d=0.2:alpha=1,"
                  f"fade=t=out:st={max(0, c1 - c0 - 0.2):.3f}:d=0.2:alpha=1,setpts=PTS-STARTPTS+{c0:.3f}/TB[cv{ci}]"
                  f";[{last}][cv{ci}]overlay=0:0:eof_action=pass:enable='between(t,{c0:.3f},{c1:.3f})'[vc{ci}]"); last = f"vc{ci}"; nin += 1
    for i, (png, a0, a1) in enumerate(overlays):
        a0 = max(0.0, a0)
        ins += ["-loop", "1", "-t", f"{d_:.3f}", "-i", png]; idx = nin + i
        chain += (f";[{idx}:v]format=rgba,fade=t=in:st={a0:.2f}:d=0.25:alpha=1,fade=t=out:st={max(a0, a1 - 0.3):.2f}:d=0.3:alpha=1[o{i}]"
                  f";[{last}][o{i}]overlay=0:0:enable='between(t,{a0:.2f},{a1:.2f})'[w{i}]"); last = f"w{i}"
    run("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", chain + ";" + af, "-map", f"[{last}]", "-map", "[a]",
        "-t", f"{d_:.3f}", *ENC, out)
    return out


S = a.scenes; LEAD = 0.4
def gat(g):
    ww = words(f"{EP}/audio/groups/{g:02d}")
    return lambda w, k=0, end=False: LEAD + [(e if end else s_) for x, s_, e in ww if x == w][k]


def scene_ins(tag, f, cuts):
    import sfx as SX
    out = f"{TMP}/si_{tag}.mp4"; d_ = dur(f); ins = ["-i", f]; chain = "[0:v]null[v0]"; last = "v0"
    for ci, (cv, cs, c0, c1) in enumerate(cuts):
        ins += ["-ss", f"{cs:.3f}", "-t", f"{c1 - c0:.3f}", "-i", cv]
        chain += (f";[{ci + 1}:v]scale={W}:{H},setsar=1,fps={FPS},format=yuva420p,fade=t=in:st=0:d=0.2:alpha=1,"
                  f"fade=t=out:st={max(0, c1 - c0 - 0.2):.3f}:d=0.2:alpha=1,setpts=PTS-STARTPTS+{c0:.3f}/TB[c{ci}]"
                  f";[{last}][c{ci}]overlay=0:0:eof_action=pass:enable='between(t,{c0:.3f},{c1:.3f})'[w{ci}]"); last = f"w{ci}"
    wav = f"{TMP}/si_{tag}.wav"; st = SX.render([{"t": c0, "k": "whoosh"} for _, _, c0, _ in cuts], d_); SX.write_wav(wav, st[: int(d_ * SX.SR)])
    ins += ["-i", wav]; na = len(cuts) + 1
    run("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", chain + f";[0:a][{na}:a]amix=inputs=2:normalize=0:duration=first[a]",
        "-map", f"[{last}]", "-map", "[a]", *ENC, out)
    return out


def clipf(name, fn, d_): return I.render(fn, d_, f"{TMP}/ins_{name}.mp4")


def host2(tag, gdir, heygen, hoff, caps, cuts=(), tail=0.6):
    """Седой (HeyGen или фото) с планами общий/средний/крупный (ep_v2.host_shots, паспорт п.7) и подписью в одну строку внизу
    (B.kinetic_line, как front в №3): caps = [(t0, t1, [(текст, цвет, t_слова)])], время — от начала нашей озвучки группы.
    cuts — врезки поверх (как scene_ins, с «вжухом»)."""
    import ep_v2 as EV, brand_mock as B
    ws = json.load(open(gdir + "/result.json"))["words"]; T = ws[-1]["end"] + tail; n = int(round(T * FPS))
    zf, hard, plan = EV.host_shots(ws, 0.0, T, 0)
    if heygen:
        src = ["-ss", f"{max(0.0, hoff):.3f}", "-t", f"{T + 0.2:.3f}", "-i", heygen]
        rd = subprocess.Popen(["ffmpeg", "-v", "error", *src, "-vf", f"scale={W}:{H},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        still = None
    else:
        still = np.asarray(Image.open(HOST).convert("RGB").resize((W, H), Image.LANCZOS)); rd = None
    vout = f"{TMP}/{tag}_v.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", vout], stdin=subprocess.PIPE)
    fr = still
    for k in range(n):
        if rd:
            buf = rd.stdout.read(W * H * 3)
            if len(buf) == W * H * 3: fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        t = k / FPS; im = Image.fromarray(EV.zoom_center(fr, zf(k))).convert("RGBA")
        for c0, c1, parts in caps:
            if c0 <= t < c1: B.kinetic_line(t, parts, size=92, y=985, base=im, tag=False)
        B.tg(im); enc.stdin.write(im.convert("RGB").tobytes())
    enc.stdin.close(); enc.wait()
    if rd: rd.stdout.close(); rd.wait()
    out = f"{TMP}/{tag}.mp4"
    if heygen: run("ffmpeg", "-v", "error", "-y", "-i", vout, "-ss", f"{max(0.0, hoff):.3f}", "-t", f"{T:.3f}", "-i", heygen, "-map", "0:v", "-map", "1:a",
                   "-af", "apad", "-t", f"{T:.3f}", *ENC, out)
    else: run("ffmpeg", "-v", "error", "-y", "-i", vout, "-i", gdir + "/voice.mp3", "-map", "0:v", "-map", "1:a", "-af", f"{CHAIN},apad",
              "-t", f"{T:.3f}", *ENC, out)
    print(tag, "планы:", plan)
    return scene_ins(tag + "_c", out, list(cuts)) if cuts else out


# ---- начало: Седой (группа 00) — планы + подписи в одну строку; врезка графика №12 на «Спойлер… долларов» ----
OV = f"{EP}/audio/groups/00"; ow = words(OV)
def oat(w, k=0, end=False): return [(e if end else s_) for ww, s_, e in ow if ww == w][k]
hoff_o = offset(a.intro, OV + "/voice.mp3") if a.intro else 0.0
WH = (255, 255, 255)
ocaps = [(oat("сегодня"), oat("скальпера", end=True) + 0.35, [("СУТКИ", WH, oat("сутки")), ("СКАЛЬПЕРА", YEL, oat("скальпера"))]),
         (oat("не"), oat("стоп", end=True) + 0.35, [("НЕ НАРЕЗКА —", WH, oat("не")), ("ВСЁ ПОДРЯД", YEL, oat("всё"))]),
         (oat("тысяча"), oat("монет", end=True) + 0.35, [("$1000", WH, oat("тысяча")), ("ПЛЕЧО ×10", YEL, oat("плечо")), ("5 МОНЕТ", WH, oat("пять"))]),
         (oat("правила"), oat("трогаю", end=True) + 0.35, [("ПРАВИЛА", WH, oat("правила")), ("ДО СТАРТА", YEL, oat("заранее"))]),
         (oat("а", 1), ow[-1][2] + 0.6, [("КАК Я", WH, oat("как", 1)), ("ТОРГУЮ", YEL, oat("торгую"))])]
c0, c1 = oat("спойлер") - 0.15, oat("долларов", 1, end=True) + 0.6
seg = {"open": None}
OPEN_ARGS = (OV, a.intro, hoff_o, ocaps, [(f"{a.scenes}/t00.mp4", 7.0, c0, c1)])

# ---- финал: врезки на белом (итог 12 плиток, «не пошла», объём, плечо) + подписи в одну строку на Седом ----
FV = f"{EP}/audio/groups/14"; fw = words(FV)
def at(w, k=0, end=False): return [(e if end else s_) for ww, s_, e in fw if ww == w][k]
def clip(name, fn, d_): return I.render(fn, d_, f"{TMP}/ins_{name}.mp4")
fcut = []
c0, c1 = 0.0, at("пять", 0, end=True) + 0.5; fcut.append((clip("tiles", I.tiles(), c1 - c0), 0.0, c0, c1))
c0, c1 = at("первое") - 0.15, at("доллара", 0, end=True) + 0.6; fcut.append((clip("bars", I.bars(at("сберегло") - c0), c1 - c0), 0.0, c0, c1))
c0, c1 = at("второе") - 0.15, at("гарантия", 0, end=True) + 0.6; fcut.append((clip("vol", I.volume(at("оба") - c0, at("огромный") - c0), c1 - c0), 0.0, c0, c1))
c0, c1 = at("третье") - 0.15, at("минус", 3, end=True) + 0.6; fcut.append((clip("lev", I.lever(at("плечом") - c0, at("умножает") - c0), c1 - c0), 0.0, c0, c1))
WH = (255, 255, 255)
fcaps = [(at("минус", 1), at("есть", end=True) + 0.35, [("−6,5 %", YEL, at("минус", 1)), ("ЗА СУТКИ", WH, at("процентов"))]),
         (at("кто"), at("угадал", 1, end=True) + 0.35, [("КТО УГАДАЛ", YEL, at("кто")), ("ЦИФРУ?", WH, at("цифру"))]),
         (at("что"), at("вынес", end=True) + 0.35, [("ЧТО Я", WH, at("что")), ("ВЫНЕС", YEL, at("вынес"))]),
         (at("повторить"), fw[-1][2] + 0.6, [("ПОВТОРИТЬ", YEL, at("повторить")), ("ИЛИ ПОМЕНЯТЬ?", WH, at("поменять"))])]
hoff_f = offset(a.final, FV + "/voice.mp3") if a.final else 0.0
seg["final"] = host2("final", FV, a.final, hoff_f, fcaps, fcut)
seg["open"] = host2("open", *OPEN_ARGS)

# ---- врезки на белом поверх сцен сделок (по словам их групп озвучки) + «вжух» на входе врезки ----

sc = {}
q = gat(1); c0, c1 = q("три") - 0.2, q("жду", 1, True) + 0.5
sc["rules"] = scene_ins("rules", f"{S}/rules.mp4", [(clipf("cheat", I.cheat(q("плюсе") - c0, q("прошла") - c0, q("полчаса") - c0), c1 - c0), 0, c0, c1)])
q = gat(3); c0, c1 = 0.3, q("жду", 0, True) + 0.4
sc[2] = scene_ins("t02", f"{S}/t02.mp4", [(clipf("clock", I.clock(c1 - c0), c1 - c0), 0, c0, c1)])
q = gat(4); c0, c1 = q("ещё") - 0.2, q("дала", 0, True) + 0.7
sc[3] = scene_ins("t03", f"{S}/t03.mp4", [(clipf("be", I.be(q("цент-полтора") - c0, q("безубыток") - c0, q("дала") - c0), c1 - c0), 0, c0, c1)])
q = gat(5); c0, c1 = q("вот") - 0.1, q("напишите", 0, True) + 0.5
sc[4] = scene_ins("t04", f"{S}/t04.mp4", [(clipf("curve4", I.curve(4, "1 059 $ · +59 $ с начала", I.GRN), c1 - c0), 0, c0, c1)])
q = gat(9); c0, c1 = q("четыре") - 0.1, q("девять", 0, True) + 0.3; cuts8 = [(clipf("curve8", I.curve(8, "912 $ · 4 минуса подряд"), c1 - c0), 0, c0, c1)]
VEO = "samples/royal/m04_veo/tilt.mp4"
if os.path.exists(VEO): v0, v1 = q("вот") - 0.1, min(q("вот") - 0.1 + 7.5, q("меняю", 0, True) + 0.5); cuts8.append((I.veo_framed(VEO, 0.3, v1 - v0, f"{TMP}/ins_veo.mp4"), 0, v0, v1))
sc[8] = scene_ins("t08", f"{S}/t08.mp4", cuts8)
q = gat(12); c0 = q("до") - 0.2; c1 = dur(f"{S}/t11.mp4") - 0.05
sc[11] = scene_ins("t11", f"{S}/t11.mp4", [(clipf("curve11", I.curve(11, "989 $ · до плюса 11 $", I.YEL), c1 - c0), 0, c0, c1)])
chapters = {1: ("ВЕЧЕР", "16:20 · СТАРТ"), 4: ("ПОЛНОЧЬ", "00:05"), 5: ("НОЧЬ", "01:40 – 06:52 · 4 СДЕЛКИ"), 9: ("УТРО", "07:15 – 11:27")}
chap_mp4 = {n: I.render(I.chapter(t_, s_), 2.0, f"{TMP}/chap{n}.mp4", audio=[(0.05, "whoosh")]) for n, (t_, s_) in chapters.items()}

# ---- порядок и склейка ----
order = [("Начало: $1000, плечо ×10, сутки", seg["open"]), ("Как я торгую", sc["rules"])]
names = {1: "SOL шорт", 2: "ETH шорт", 3: "SOL лонг", 4: "ETH шорт", 5: "SOL шорт", 6: "XRP шорт", 7: "BTC лонг",
         8: "SOL шорт", 9: "DOGE лонг", 10: "ETH шорт", 11: "SOL лонг", 12: "BTC лонг: объём ×30"}
for n in range(1, 13):
    if n in chap_mp4: order.append((None, chap_mp4[n]))
    order.append((f"Сделка №{n}: {names[n]}", sc.get(n, f"{S}/t{n:02d}.mp4")))
order.append(("Итог", seg["final"]))
parts, t, chap = [], 0.0, []
for i, (name, f) in enumerate(order):
    p = f"{TMP}/p{i:02d}.mp4"
    sp_ = p + ".src.json"                                    # часть уже перекодирована из того же (не изменённого) файла — не повторяем
    if not (os.path.exists(p) and os.path.exists(sp_) and json.load(open(sp_)) == f and os.path.getmtime(p) > os.path.getmtime(f)):
        run("ffmpeg", "-v", "error", "-y", "-i", f, "-vf", f"scale={W}:{H},setsar=1,fps={FPS}", "-af", "aresample=48000", *ENC, p)
        json.dump(f, open(sp_, "w"))
    if name: chap.append((t, name))
    t += dur(p); parts.append(p)
open(f"{TMP}/list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{TMP}/list.txt", "-c", "copy", "-movflags", "+faststart", a.out)
mm = lambda s: f"{int(s // 60):02d}:{int(s % 60):02d}"
open(a.out[:-4] + "_chapters.txt", "w").write("".join(f"{mm(s)} {n}\n" for s, n in chap))
print(a.out, f"{dur(a.out):.1f} с", "HeyGen:", bool(a.intro), bool(a.final), f"сдвиги {hoff_o:.2f}/{hoff_f:.2f}")
