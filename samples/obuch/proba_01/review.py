"""Пакет приёмки пробы №1: episodes/obuch_p01_risk/render/review/
    sheets/*.jpg — кадр каждые 2 с готового видео с таймкодом, 6×5 на лист
    shots.tsv    — таймкод, длительность, тип кадра, текст голоса (время готового видео, 1.1×)
    static.tsv   — места, где картинка почти не меняется дольше 4 с
    audio.tsv    — громкость по секундам (momentary/short-term LUFS, пик dBFS)
    transcript.txt — текст голоса с таймкодами готового видео
    python3 samples/obuch/proba_01/review.py"""
import json, os, re, shutil, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
EP = os.path.join(ROOT, "episodes", "obuch_p01_risk")
R = os.path.join(EP, "render"); RV = os.path.join(R, "review")
FINAL = os.path.join(R, "final.mp4")
SPEED = 1.1
FONT = os.path.join(ROOT, "assets", "fonts", "InterDisplay-Bold.otf")


def tc(s):
    m, x = divmod(s, 60); return f"{int(m)}:{x:05.2f}"


def main():
    shutil.rmtree(RV, ignore_errors=True); os.makedirs(os.path.join(RV, "sheets"))
    tl = json.load(open(os.path.join(R, ".timeline.json")))
    rf = json.load(open(os.path.join(EP, "audio", "result_final.json")))
    words = rf["words"]; shots, end = tl["shots"], tl["end"]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", FINAL], capture_output=True, text=True).stdout)

    # --- листы: кадр каждые 2 с, 6×5 ---
    dt = "drawtext=fontfile=" + FONT + ":text='%{pts\\:hms}':x=10:y=10:fontsize=34:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=6"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", FINAL, "-vf", f"fps=1/2,{dt},scale=480:270,tile=6x5:padding=4:color=black",
                    os.path.join(RV, "sheets", "sheet_%02d.jpg")], check=True)

    # --- кадры монтажа ---
    KIND = {"g1": "графика: два счёта (хук)", "g1b": "графика: риск 10 $ / 100 $", "zast": "заставка УРОК 1", "breaker": "рисовка-перебивка: автомат в щитке",
            "g2": "графика: 1 % от 1 000 $", "tv": "TradingView в окне: вход и стоп −2 %", "formula": "графика: формула и расчёты",
            "slip": "графика: проскальзывание стопа", "bybit": "карточка-цитата: справка Bybit", "teaser": "графика: тизер урока 2"}
    CROP = {"wide": "ведущий общий", "close": "ведущий крупный", "sh1": "лицо + карточка (общий)", "sh2": "лицо + карточка (крупнее)", "term": "ведущий общий, сдвиг"}
    with open(os.path.join(RV, "shots.tsv"), "w") as f:
        f.write("таймкод\tдлительность_с\tтип\tголос\n")
        for i, (sid, t0, kind, *o) in enumerate(shots):
            t1 = shots[i + 1][1] if i + 1 < len(shots) else end
            o = o[0] if o else {}
            if kind == "host":
                tp = CROP[o["crop"]]
                ex = []
                if o.get("card") == "two": ex = ["карточка ДВЕ ЦИФРЫ"]
                if o.get("card") == "term": ex = ["карточка ТЕРМИН"]
                if o.get("card") == "plan": ex = ["карточка ПЛАН"]
                if o.get("cap"): ex.append("надпись: " + " ".join(re.sub("<[^>]+>", "", w[0]) for w in o["cap"]["w"]))
                tp += (" + " + ", ".join(ex)) if ex else ""
            else:
                tp = KIND[kind]
            txt = " ".join(w["word"] for w in words if t0 <= w["start"] < t1)
            f.write(f"{tc(t0 / SPEED)}\t{(t1 - t0) / SPEED:.2f}\t{tp}\t{txt}\n")

    # --- текст голоса ---
    with open(os.path.join(RV, "transcript.txt"), "w") as f:
        for ln in rf["lines"]:
            f.write(f"[{tc(ln['start'] / SPEED)}–{tc(ln['end'] / SPEED)}] {ln['text']}\n")

    # --- статика: разница кадров через 0,5 с (160×90, серый) ---
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", FINAL, "-vf", "fps=10,scale=160:90,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160).astype(np.float32)
    d = np.abs(fr[5:] - fr[:-5]).mean(axis=(1, 2))          # i ↔ i+0,5 с
    calm = d < 0.8
    with open(os.path.join(RV, "static.tsv"), "w") as f:
        f.write("начало\tконец\tдлительность_с\tсредняя_разница_0.5с\tкадр\n")
        i, n = 0, len(calm)
        while i < n:
            if calm[i]:
                j = i
                while j < n and calm[j]: j += 1
                if (j - i + 5) / 10 > 4.0:
                    t0, t1 = i / 10, (j + 5) / 10
                    k = [x for x, (sid, *_r) in enumerate(shots) if shots[x][1] / SPEED <= t0 + .05]
                    f.write(f"{tc(t0)}\t{tc(t1)}\t{t1 - t0:.1f}\t{d[i:j].mean():.2f}\t{shots[k[-1]][0] if k else ''}\n")
                i = j
            else:
                i += 1
    print("разница кадров: медиана", f"{np.median(d):.2f}", "мин", f"{d.min():.2f}")

    # --- громкость по секундам ---
    r = subprocess.run(["ffmpeg", "-nostats", "-v", "verbose", "-i", FINAL, "-map", "0:a", "-af", "ebur128=framelog=verbose:peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    M = {}
    for m in re.finditer(r"t:\s*([\d.]+)\s+TARGET:.*?M:\s*(-?[\d.inf]+)\s+S:\s*(-?[\d.inf]+)", r):
        t = float(m.group(1)); M.setdefault(int(t - 1e-6), []).append((float(m.group(2)), float(m.group(3))))
    a = subprocess.run(["ffmpeg", "-v", "error", "-i", FINAL, "-map", "0:a", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.abs(np.frombuffer(a, np.float32).reshape(-1, 2)).max(axis=1)     # пик по двум каналам
    with open(os.path.join(RV, "audio.tsv"), "w") as f:
        f.write("секунда\tmomentary_max_LUFS\tshort_term_LUFS\tпик_dBFS\n")
        for s in range(int(np.ceil(len(x) / 48000))):
            seg = x[s * 48000:(s + 1) * 48000]; pk = 20 * np.log10(np.abs(seg).max() + 1e-9)
            mm = M.get(s, [(-70, -70)])
            f.write(f"{tc(s)}\t{max(v[0] for v in mm):.1f}\t{mm[-1][1]:.1f}\t{pk:.1f}\n")
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    print(f"готово: {RV}; длительность {dur:.2f} с; интегральная громкость {I[-1] if I else '?'} LUFS; true peak {TP[-1] if TP else '?'} dBTP")


if __name__ == "__main__":
    main()
