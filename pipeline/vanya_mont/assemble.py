"""Сборка рилса «Дяди Вани» по разметке: HeyGen + вставки-шаблоны + субтитры (без повторов крупного текста) + звуки как у Линецкого.
python3 pipeline/vanya_mont/assemble.py episodes/<ep>/montage.json <out.mp4> [--from S --to S]  (--from/--to — кусок для проверки)"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from pipeline.vanya_mont.kit import W, H, ROOT, ST
from pipeline.vanya_mont import templates as T

FPS = ST["fps"]; SR = 48000
HOST_KIND = {"ваня", "хук-цифра", "хук-буквы", "пуш", "виджет", "ярлыки", "поиск"}
SFX_DIR = os.path.join(ROOT, "assets", "fx", "sfx_vanya")
SFX_DB = {"whoosh": -15, "pop": -11, "boom": -6, "thud": -9, "swish": -14, "click": -11}   # от пика, под голос −16 LUFS

def rp(p): return p if os.path.isabs(p) else os.path.join(ROOT, p)

def series(name):
    i = 0.10 / 12; n = 540; pm = 1e6 * i / ((1 + i) ** n - 1)
    if name == "fv20": return [pm * ((1 + i) ** m - 1) / i for m in range(0, 541, 6)]
    if name == "own20": return [pm * 12 * (a - 20) for a in range(25, 66, 5)]
    raise KeyError(name)

def decode(path, t0, dur, size=None):
    vf = f"fps={FPS}" + (f",scale={size[0]}:{size[1]}" if size else "")
    w, h = size or tuple(map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                                   "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", path, "-t", f"{dur:.3f}", "-vf", vf, "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (w * h * 3)
    return [Image.frombuffer("RGB", (w, h), raw[k * w * h * 3:(k + 1) * w * h * 3]) for k in range(n)]

class Reader:
    """Кадры видео по порядку (без загрузки всего в память): get(k) — k-й кадр с t0 при FPS."""
    def __init__(self, path, t0, dur, size):
        self.w, self.h = size; self.k = -1; self.last = None
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", path, "-t", f"{dur:.3f}", "-vf",
                                   f"fps={FPS},scale={self.w}:{self.h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    def get(self, k):
        while self.k < k:
            raw = self.p.stdout.read(self.w * self.h * 3)
            if len(raw) < self.w * self.h * 3: break
            self.last = Image.frombytes("RGB", (self.w, self.h), raw); self.k += 1
        return self.last
    def close(self): self.p.kill()

def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("out")
    ap.add_argument("--reuse-video", action="store_true", help="картинка уже собрана (out.video.mp4) — только звук и склейка")
    ap.add_argument("--from", dest="t_from", type=float, default=0); ap.add_argument("--to", dest="t_to", type=float, default=None)
    a = ap.parse_args(); P = json.load(open(a.plan, encoding="utf-8"))
    words = json.load(open(rp(P["words"])))["words"]
    voice = load_audio(rp(P["voice"]))
    if P.get("outro"):                                   # концовка (сообщество, «+») озвучена отдельно — приклеиваем после паузы
        o = P["outro"]; t_o = len(voice) / SR + o.get("gap", 0.2)
        ov = load_audio(rp(o["voice"])); pad = np.zeros((int(t_o * SR) - len(voice), 2), np.float32)
        voice = np.concatenate([voice, pad, ov])
        words = words + [dict(w, start=w["start"] + t_o, end=w["end"] + t_o) for w in json.load(open(rp(o["words"])))["words"]]
    ws = [w["start"] for w in words]; total = len(voice) / SR + P.get("tail", 0.8)
    def wt(i, lead=0.08): return total if i is None or i >= len(ws) else max(0.0, ws[i] - lead)

    # ---- куски: вставки по разметке, остальное — Ваня (наезды чередуются 1.0 / 1.12, как у Линецкого) ----
    segs = []
    for s in P["segs"]:
        t0 = 0.0 if s["w"][0] == 0 else wt(s["w"][0]); t1 = wt(s["w"][1])
        prm = dict(s["prm"])
        for k in ("ys", "vals", "curve"):
            if isinstance(prm.get(k), str): prm[k] = series(prm[k])
        if "items" in prm and prm["items"] and isinstance(prm["items"][0], list): prm["items"] = [tuple(x) for x in prm["items"]]
        if "cards" in prm: prm["cards"] = [tuple(x) for x in prm["cards"]]
        if "word_at" in s: prm["word_p"] = max(0.0, (ws[s["word_at"]] - 0.05 - t0) / (0.8 * (t1 - t0)))
        if "club_at" in s: prm["club_p"] = max(0.0, (ws[s["club_at"]] - 0.1 - t0) / (0.8 * (t1 - t0)))
        segs.append(dict(s, t0=t0, t1=t1, prm=prm))
    segs.sort(key=lambda s: s["t0"]); full = []; t = 0.0; zi = 0
    for s in segs:
        if s["t0"] - t > 0.05: full.append(dict(tpl="ваня", t0=t, t1=s["t0"], prm={"zoom": (1.0, 1.12)[zi % 2]})); zi += 1
        full.append(s); t = s["t1"]
    if total - t > 0.05: full.append(dict(tpl="ваня", t0=t, t1=total, prm={"zoom": (1.0, 1.12)[zi % 2]}))

    # ---- субтитры: куски 1–3 слова, держим до следующего куска (не дольше конца слова + 0,5 с) ----
    subs = []
    for k, sb in enumerate(P["subs"]):
        i0, i1, text = sb[0], sb[1], sb[2]; key = sb[3] if len(sb) > 3 else None
        s0 = ws[i0] - 0.04; end = words[min(i1, len(words)) - 1]["end"] + 0.5
        nxt = ws[P["subs"][k + 1][0]] - 0.04 if k + 1 < len(P["subs"]) else end
        subs.append((s0, min(nxt, end), text, key))
    # ---- без обрывков (владелец 03.12: «в субтитрах лагает»): если во вставке скрыта больше половины фраз (повторяют крупный
    # текст), убираем во вставке все субтитры — иначе мигают одиночные «в моде», «есть», «больше» ----
    DEF = {"финал-клуб": ["ПИШИ", "в комментарии", "+", "ЗАКРЫТЫЙ КЛУБ", "В ТЕЛЕГРАМЕ", "TELEGRAM"], "финал-коммент": ["напиши", "в комментариях"]}
    for s in full:
        if s["tpl"] == "ваня" or s.get("no_subs"): continue
        mine = [x for x in subs if s["t0"] - 0.1 <= x[0] < s["t1"] - 0.1]
        shown = T._shown(s["prm"]) + DEF.get(s["tpl"], [])
        hid = sum(1 for x in mine if T.repeats(x[2], shown))
        if mine and hid * 2 > len(mine): s["no_subs"] = True
    def sub_at(t):
        for s0, s1, text, key in subs:
            if s0 <= t < s1: return text, key
        return None, None

    # ---- звуки ----
    events = []; prev_host = True
    for s in full:
        name = s["tpl"]
        if name != "ваня": events += T.sfx_events(name, s["t0"], s["t1"] - s["t0"], after_host=prev_host, prm=s["prm"])
        prev_host = name in HOST_KIND
    t_to = a.t_to if a.t_to is not None else total; t_from = a.t_from
    n0, n1 = int(round(t_from * FPS)), int(round(t_to * FPS))

    # ---- кадры HeyGen (сдвиг звука HeyGen host_offset), клипы Вео, маски ----
    if not (a.reuse_video and os.path.exists(a.out + ".video.mp4")): render_video(a, full, sub_at, P, t_from, t_to, n0, n1)
    mix_and_mux(a, P, voice, events, t_from, t_to, full)

def render_video(a, full, sub_at, P, t_from, t_to, n0, n1):
    host = Reader(P["heygen"], P.get("host_offset", 0.8) + t_from, t_to - t_from + 0.3, (W, H))
    clips = {}; masks = {}
    for idx, s in enumerate(full):
        if s["t1"] <= t_from or s["t0"] >= t_to: continue
        if s.get("masks"):
            d = rp(s["masks"]); fs = sorted(f for f in os.listdir(d) if f.endswith(".png")) if os.path.isdir(d) else []
            masks[idx] = [os.path.join(d, f) for f in fs]

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", a.out + ".video.mp4"], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        t = n / FPS; idx = next(i for i, s in enumerate(full) if s["t0"] <= t < s["t1"] or i == len(full) - 1)
        s = full[idx]; dur = s["t1"] - s["t0"]; p = min(1.0, (t - s["t0"]) / max(0.2, 0.8 * dur))
        prm = dict(s["prm"]); hf = host.get(n - n0); prm["host_img"] = hf
        if not s.get("no_subs"):
            text, key = sub_at(t)
            if text: prm["sub"] = text; prm["key"] = key
        if s.get("clip"):
            if idx not in clips:
                [c[0].close() for c in clips.values()]; clips.clear()
                k0 = max(0.0, t - s["t0"]); size = (W, H) if s["tpl"] == "сценка" else (1200, 675)
                clips[idx] = (Reader(rp(s["clip"]), s.get("clip_t0", 0) + k0, s["t1"] - s["t0"] + 0.3, size), n)
            r, nn = clips[idx]; prm["img"] = r.get(n - nn)
        if idx in masks and masks[idx]:
            k = min(len(masks[idx]) - 1, int(round((t - s["t0"] - s.get("masks_t0", 0)) * FPS)))
            m = Image.open(masks[idx][k]).convert("L").resize((W, H))
            cut = hf.convert("RGBA"); cut.putalpha(m); prm["cut"] = cut
        fr = T.REGISTRY[s["tpl"]](prm, p).convert("RGB")
        enc.stdin.write(fr.tobytes())
    enc.stdin.close(); enc.wait(); host.close(); [c[0].close() for c in clips.values()]

def mix_and_mux(a, P, voice, events, t_from, t_to, full):
    # ---- звук: голос + эффекты, громкость −14 LUFS ----
    L = int((t_to - t_from) * SR) + SR; mix = np.zeros((L, 2), np.float32)
    v = voice[int(t_from * SR):int(t_to * SR)]; mix[:len(v)] += v
    cache = {}
    for te, name in events:
        if not (t_from - 0.5 <= te < t_to): continue
        if name not in cache:
            x = load_audio(os.path.join(SFX_DIR, name + ".mp3")); x = x / max(1e-6, np.abs(x).max()) * 10 ** (SFX_DB[name] / 20); cache[name] = x
        x = cache[name]; i0 = int((te - t_from) * SR)
        if i0 < 0: x = x[-i0:]; i0 = 0
        k = min(len(x), L - i0); mix[i0:i0 + k] += x[:k]
    wav = a.out + ".audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", wav], input=mix.tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.out + ".video.mp4", "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-af", "loudnorm=I=-14:TP=-1.2:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-t", f"{t_to - t_from:.3f}", a.out], check=True)
    os.remove(a.out + ".video.mp4"); os.remove(wav)
    from pipeline.vanya_mont.strip_meta import strip_video                 # в ТГ и дальше — без метаданных (владелец 03.12.2026)
    strip_video(a.out, a.out)
    json.dump(dict(segs=[(s["tpl"], round(s["t0"], 2), round(s["t1"], 2)) for s in full], sfx=[(round(t, 2), n) for t, n in events]),
              open(a.out + ".plan.json", "w"), ensure_ascii=False, indent=0)
    print(a.out)

if __name__ == "__main__":
    main()
