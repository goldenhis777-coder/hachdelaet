"""Сборка ролика челленджа №4 (сценарий v2): хук → Седой (вступление, ч.1) → «как я торгую» → Седой (ч.2) → сделки 1–12 →
Седой (финал). Сцены — готовые mp4 challenge_trade.py; Седой — видео HeyGen (если есть) или фото с медленным наездом и наш голос.

    python3 pipeline/mk/challenge_assemble.py <scenes_dir> <out.mp4> [--intro heygen_intro.mp4] [--final heygen_final.mp4]

Вступление HeyGen режется по словам озвучки episodes/markets_04_intro (ч.1 «Тысяча долларов… доги.», ч.2 «Сколько осталось…
Поехали.»); сдвиг HeyGen относительно нашего аудио ищется по корреляции звука. На вступление — титр «24 ЧАСА · $1000 · ×10»,
на финал — плашки итога по словам группы 14. Рядом с out.mp4 пишется out_chapters.txt (тайм-коды для описания)."""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT + "/pipeline/mk"]; os.chdir(ROOT)
from voice_chain import CHAIN
from brand_mock import F, INK, YEL

ap = argparse.ArgumentParser(); ap.add_argument("scenes"); ap.add_argument("out")
ap.add_argument("--intro"); ap.add_argument("--final"); a = ap.parse_args()
EP = "episodes/markets_04"; TMP = "/tmp/asm04"; os.makedirs(TMP, exist_ok=True)
HOST = "samples/images/fin_host01/center.png"; W, H, FPS = 1920, 1080, 30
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


def offset(video, voice):                     # где в звуке HeyGen начинается наша озвучка (с)
    x, y = pcm(video), pcm(voice); n = 1 << int(np.ceil(np.log2(len(x) + len(y))))
    ex, ey = np.abs(x), np.abs(y)
    c = np.fft.irfft(np.fft.rfft(ex - ex.mean(), n) * np.conj(np.fft.rfft(ey - ey.mean(), n)), n)
    lag = int(np.argmax(c[: len(x)])); return lag / 8000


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


def host(tag, voice, t0, t1, heygen=None, hoff=0.0, overlays=()):
    """Седой: кусок HeyGen [t0, t1] нашего аудио (со сдвигом hoff) или фото с наездом + голос; поверх — плашки."""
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
    chain, last = vf, "v0"
    for i, (png, a0, a1) in enumerate(overlays):
        a0 = max(0.0, a0)
        ins += ["-loop", "1", "-t", f"{d_:.3f}", "-i", png]; idx = (2 if not heygen else 1) + i
        chain += (f";[{idx}:v]format=rgba,fade=t=in:st={a0:.2f}:d=0.25:alpha=1,fade=t=out:st={max(a0, a1 - 0.3):.2f}:d=0.3:alpha=1[o{i}]"
                  f";[{last}][o{i}]overlay=0:0:enable='between(t,{a0:.2f},{a1:.2f})'[w{i}]"); last = f"w{i}"
    run("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", chain + ";" + af, "-map", f"[{last}]", "-map", "[a]",
        "-t", f"{d_:.3f}", *ENC, out)
    return out


# ---- вступление: ч.1 «Тысяча долларов… доги.», ч.2 «Сколько осталось… Поехали.» ----
IV = "episodes/markets_04_intro/audio/groups/00"; iw = words(IV)
i_doge = next(e for w, s, e in iw if w == "доги"); i_sk = next(s for w, s, e in iw if w == "сколько")
hoff_i = offset(a.intro, IV + "/voice.mp3") if a.intro else 0.0
title = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(title)
for j, (txt, f, fill, col) in enumerate([("24 ЧАСА · $1000 · ×10", F(96, 900), YEL, INK), ("ТОРГУЮ ТОЛЬКО ПРОБОИ", F(56, 900), (255, 255, 255), INK)]):
    tw = d.textlength(txt, font=f) + 80; y = 700 + j * 150; hh = 130 if j == 0 else 100
    d.rounded_rectangle((96, y, 96 + tw, y + hh), 22, fill=fill + (255,)); d.text((96 + 40, y + hh / 2), txt, font=f, fill=col + (255,), anchor="lm")
title.save(f"{TMP}/title.png")
seg = {"intro1": host("intro1", IV + "/voice.mp3", 0.0, i_doge, a.intro, hoff_i, [(f"{TMP}/title.png", 0.3, i_doge + 0.3)]),
       "intro2": host("intro2", IV + "/voice.mp3", i_sk, iw[-1][2], a.intro, hoff_i)}

# ---- финал: плашки итога по словам ----
FV = f"{EP}/audio/groups/14"; fw = words(FV)
def at(w, k=0): return [s for ww, s, e in fw if ww == w][k]
fc = cards([(at("итог") - 0.1, at("минус") - 0.2, "12 СДЕЛОК: 4 В ПЛЮС, 8 В МИНУС", "$1000 → $934,62"),
            (at("минус"), at("кто") - 0.2, "−6,5 % ЗА СУТКИ", "$1000 → $934,62"),
            (at("первое"), at("второе") - 0.2, "«НЕ ПОШЛА — ВЫХОЖУ»", "5 сделок: −135 $ вместо −399 $"),
            (at("второе"), at("третье") - 0.2, "ОБЪЁМ ×30 И ×15 — ОБА В МИНУС", "Объём на пробое — не гарантия"),
            (at("третье"), at("повторить") - 0.2, "ПЛЕЧО ×10 УМНОЖАЕТ ВСЁ", "Без плеча: ≈ −6,5 $ · С плечом: −65 $"),
            (at("повторить"), fw[-1][2] + 0.3, "ПОВТОРИТЬ ЗАХОД?", "Пишите в комментариях")], "fin")
hoff_f = offset(a.final, FV + "/voice.mp3") if a.final else 0.0
seg["final"] = host("final", FV + "/voice.mp3", 0.0, fw[-1][2] + 0.6, a.final, hoff_f, fc)

# ---- порядок и склейка ----
S = a.scenes
order = [("Хук: до плюса 11 $", f"{S}/t00.mp4"), (None, seg["intro1"]), ("Как я торгую", f"{S}/rules.mp4"), (None, seg["intro2"])]
names = {1: "SOL шорт", 2: "ETH шорт", 3: "SOL лонг", 4: "ETH шорт — тейк", 5: "SOL шорт", 6: "XRP шорт", 7: "BTC лонг",
         8: "SOL шорт", 9: "DOGE лонг", 10: "ETH шорт", 11: "SOL лонг — тейк", 12: "BTC лонг: объём ×30"}
order += [(f"Сделка №{n}: {names[n]}", f"{S}/t{n:02d}.mp4") for n in range(1, 13)] + [("Итог", seg["final"])]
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
print(a.out, f"{dur(a.out):.1f} с", "HeyGen:", bool(a.intro), bool(a.final), f"сдвиги {hoff_i:.2f}/{hoff_f:.2f}")
