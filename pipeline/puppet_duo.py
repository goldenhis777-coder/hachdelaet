"""Диалог двух марионеток (rig/: A — синяя рубашка, B — зелёное худи с рюкзаком) + новое оформление верхней зоны
(pipeline/topviz.py) + призыв в Telegram крупным планом, как у конкурента.

    python3 pipeline/puppet_duo.py render episodes/<slug> out.mp4      # FRAME_RANGE=a:b[:step] — только кадры
    python3 pipeline/puppet_duo.py cover  episodes/<slug> cover.png

spec.py эпизода: LINES = [dict(spk, text, top=[(элемент, "фраза"|None), ...], gest=[("ИМЯ", "фраза"|None), ...],
                               cta=True, cta_until="Отправляй"), ...]
"""
import importlib.util, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "rig"))
from flat import bg_image, floor_shadow, mont, INK, W, H, BG
from noir import put, norm
from lux import mix_audio, master_mux, X264
import topviz

FPS = 30
DUO = {"A": W * .27, "B": W * .745}
DUO_FLOOR, DUO_H = 1668, 715
SOLO_FLOOR, SOLO_H = 1745, 915
SUB_Y = {"two": 790, "A": 640, "B": 640}
TOP_Y = {"two": 470, "A": 360, "B": 360}

# ---------------------------------------------------------------- жесты
GA = {  # A: (плечо, предплечье, кисть, направление кисти) для L и R
    "REST": {"L": (95, 94, None, None), "R": (85, 86, None, None)},
    "WIDE": {"L": (148, 172, "palm", 185), "R": (32, 8, "palm", -5)},
    "UP": {"L": (160, 235, "palm", 245), "R": (20, -55, "palm", -65)},
    "PRESENT": {"L": (95, 95, None, None), "R": (18, -4, "palm", -12)},
    "CHEST": {"L": (95, 95, None, None), "R": (78, 212, "palm", 240)},
    "HEAD": {"L": (95, 95, None, None), "R": (-72, 205, "relax", 215)},
    "ONE": {"L": (95, 95, None, None), "R": (55, 270, "point", 275)},
    "THUMB": {"L": (125, -10, "thumb", -10), "R": (85, 86, None, None)},
    "WAVE": {"L": (95, 94, None, None), "R": (-60, 232, "palm", 268)},
}
GB = {  # B: двигается только правая рука, левая держит лямку рюкзака
    "REST": {"R": (84.5, 86, None, None)},
    "SHRUG": {"R": (28, -42, "palm", -60)},
    "ONE": {"R": (42, 258, "point", 266)},
    "HEAD": {"R": (-75, 238, "relax", 248)},
    "PRESENT": {"R": (16, -6, "palm", -14)},
    "CHEST": {"R": (78, 215, "palm", 240)},
    "THUMB": {"R": (60, 230, "thumb", 230)},
}
NUM = re.compile(r"тысяч|процент|лет\b|года|двадцат|семьдесят|сорок|сто\b|два\b|три\b|десят|миллион|\d", re.I)


def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)
def sd(a, b): return (b - a + 180) % 360 - 180


def lerp_pose(a, b, u):
    out = {}
    for s in a:
        x, y = a[s], b[s]
        th = x[0] + (y[0] - x[0]) * u; pf = x[1] + sd(x[1], y[1]) * u
        hand = (y[2] if u > .4 else x[2]) if x[2] != y[2] else x[2]
        ha = x[3] if x[3] is not None else x[1]; hb = y[3] if y[3] is not None else y[1]
        if x[2] is None: ha = hb
        if y[2] is None: hb = ha
        out[s] = (th, pf, hand, (ha + sd(ha, hb) * u) if hand else None)
    return out


# ---------------------------------------------------------------- эпизод
def load_spec(ep):
    sp = importlib.util.spec_from_file_location("spec", os.path.join(ep, "spec.py"))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


class Ep:
    def __init__(self, ep, audio_home=None):
        self.ep = ep; ah = audio_home or ep
        self.m = load_spec(ep)
        r = json.load(open(os.path.join(ah, "audio", "result_final.json")))
        self.words = [w for w in r["words"] if norm(w["word"])]
        self.lines = r["lines"]; self.dur = r["duration_seconds"] + .9
        self.voice = os.path.join(ah, "audio", "voice_final.wav")
        assert len(self.lines) == len(self.m.LINES), f"spec {len(self.m.LINES)} vs audio {len(self.lines)} реплик"
        self.lw = [[w for w in self.words if w.get("line") == i] for i in range(len(self.lines))]
        self._plan()

    def at(self, li, phrase):
        """Время начала фразы внутри реплики li."""
        if phrase is None: return self.lines[li]["start"]
        p = [norm(x) for x in phrase.split() if norm(x)]
        ws = self.lw[li]; n = [norm(w["word"]) for w in ws]
        for i in range(len(n) - len(p) + 1):
            if n[i:i + len(p)] == p: return ws[i]["start"]
        raise KeyError(f"фраза {phrase!r} не найдена в реплике {li}")

    def _plan(self):
        L = self.m.LINES
        # планы (камера)
        self.shots = []
        for i, l in enumerate(L):
            sh = l.get("shot") or (l["spk"] if i < getattr(self.m, "SOLO_INTRO", 2) else "two")
            t0 = 0. if i == 0 else self.lines[i]["start"] - .05
            if l.get("cta"):
                self.shots.append((t0, "cta")); self.shots.append((self.at(i, l.get("cta_until")) - .05, "A"))
            else: self.shots.append((t0, sh))
        # верхние элементы
        self.tops = []
        for i, l in enumerate(L):
            for spec, ph in l.get("top", []):
                self.tops.append((max(0., self.at(i, ph) - .08), topviz.build(spec)))
        self.tops.sort(key=lambda x: x[0])
        # жесты: ключевые кадры для A и B
        self.keys = {"A": [(0., "REST")], "B": [(0., "REST")]}
        cyc = {"A": ["PRESENT", "WIDE", "CHEST", "ONE", "UP"], "B": ["SHRUG", "HEAD", "PRESENT", "CHEST"]}
        ci = {"A": 0, "B": 0}; last = {"A": "REST", "B": "REST"}
        for i, l in enumerate(L):
            spk = l["spk"]; ln = self.lines[i]; ks = self.keys[spk]
            if l.get("cta"):
                g = [("WAVE", None), ("PRESENT", l.get("cta_until"))]
            elif l.get("gest"): g = l["gest"]
            else:
                g = []; sents = [s for s in re.split(r"(?<=[.!?…])\s+", l["text"]) if s.strip()]
                for s in sents:
                    fw = s.split()[0]
                    if spk == "B" and s.strip().endswith("?"):
                        name = "SHRUG" if last["B"] != "SHRUG" else "HEAD"
                    elif NUM.search(s): name = "ONE" if last[spk] != "ONE" else "PRESENT"
                    else:
                        name = cyc[spk][ci[spk] % len(cyc[spk])]; ci[spk] += 1
                        if name == last[spk]: name = cyc[spk][ci[spk] % len(cyc[spk])]; ci[spk] += 1
                    g.append((name, fw)); last[spk] = name
                    if len(g) >= 3: break
            for name, ph in g:
                t = max(ln["start"] - .1, self.at(i, ph) - .1) if ph else ln["start"] - .1
                ks.append((t, ks[-1][1])); ks.append((t + .28, name))
            nxt = self.lines[i + 1] if i + 1 < len(L) else None
            if not (nxt and L[i + 1]["spk"] == spk and nxt["start"] - ln["end"] < .8):
                ks.append((ln["end"] + .15, ks[-1][1])); ks.append((ln["end"] + .5, "REST"))
        for s in "AB": self.keys[s].sort(key=lambda x: x[0])

    def shot(self, t):
        cur = self.shots[0][1]
        for t0, s in self.shots:
            if t >= t0: cur = s
        return cur

    def pose(self, who, t):
        ks = self.keys[who]; lib = GA if who == "A" else GB
        for (ta, a), (tb, b) in zip(ks, ks[1:]):
            if ta <= t <= tb:
                p = lerp_pose(lib[a], lib[b], ease((t - ta) / max(1e-6, tb - ta))); break
        else: p = dict(lib[ks[-1][1]])
        bt = self.beat(who, t); out = {}
        for s, (th, pf, hand, ph) in p.items():
            if abs(sd(pf, 90)) > 25:
                sg = 1 if s == "R" else -1
                pf += 2.2 * math.sin(t * 2.1 + (0 if s == "R" else 1.7)) + 5 * bt * sg
                th += 2.5 * math.sin(t * 1.7 + (0 if s == "R" else 2.1)) - 4 * bt * sg
                if ph is not None: ph += 4 * bt
            out[s] = (th, pf, hand, ph)
        if self.shot(t) == "cta" and who == "A":            # машет рукой
            th, pf, hand, ph = out["R"]; out["R"] = (th, pf + 7 * math.sin(t * 9), hand, (ph or pf) + 14 * math.sin(t * 9 + .5))
        return out

    def beat(self, who, t):
        v = 0.
        for w in self.words:
            if w.get("spk") != who: continue
            d = t - w["start"]
            if 0 <= d < .45: v = max(v, math.sin(math.pi * min(1, d / .12) / 2) * math.exp(-d * 7))
        return v

    def mouth(self, who, t):
        for w in self.words:
            if w.get("spk") == who and w["start"] <= t <= w["end"]:
                vs = re.findall(r"[аеёиоуыэюя]", w["word"].lower())
                if not vs: return "slight"
                u = (t - w["start"]) / max(.04, w["end"] - w["start"])
                i = min(len(vs) - 1, int(u * len(vs))); ph = (u * len(vs)) % 1
                if ph < .18 or ph > .85: return "slight"
                return "O" if vs[i] in "оуёю" else ("A" if vs[i] in "ая" else "half")
        return "closed"

    def eyes(self, who, t):
        per, off = (3.7, .4) if who == "A" else (4.3, 2.1)
        ph = ((t + off) % per)
        if ph < .05 or .13 <= ph < .18: return "half"
        if .05 <= ph < .13: return "closed"
        return "open"

    def word(self, t):
        cur = None
        for w in self.words:
            if w["start"] - .03 <= t: cur = w
            else: break
        if not cur or t > cur["end"] + .7: return None, None
        return cur["word"].strip(" .,!?:;—«»"), cur.get("spk", "A")


# ---------------------------------------------------------------- кадр
class Stage:
    def __init__(self, ep):
        from rig2 import Rig2
        from rigB import RigB
        self.ep = ep
        self.rig = {"A": Rig2(ball=True), "B": RigB()}
        self.bb = {k: r.body.im.getbbox() for k, r in self.rig.items()}

    def char(self, img, who, t, cx, floor, h):
        e = self.ep; r = self.rig[who]; bb = self.bb[who]
        fr = r.frame(e.pose(who, t), e.eyes(who, t), e.mouth(who, t))
        fr = fr.rotate(.6 * math.sin(t * 1.25 + (0 if who == "A" else 1.3)) + .45 * e.beat(who, t), Image.BICUBIC, center=(fr.width / 2, bb[3]))
        s = h / (bb[3] - bb[1]) * (1 + .004 * math.sin(t * 1.7 + (0 if who == "A" else 2)))
        sp = fr.resize((round(fr.width * s), round(fr.height * s)), Image.LANCZOS)
        floor_shadow(img, cx, floor + 8, (bb[2] - bb[0]) * s * .62)
        img.alpha_composite(sp, (round(cx - sp.width / 2), round(floor - bb[3] * s)))

    def top(self, img, t, cy):
        cur = prev = None
        for t0, el in self.ep.tops:
            if t >= t0: prev, cur = cur, (t0, el)
        if not cur: return
        k = t - cur[0]
        if prev and k < .1:                                # прошлый уходит, потом впрыгивает новый
            put(img, prev[1], W / 2, cy, 1 - k / .1); return
        k -= .08
        if k <= 0: return
        u = min(1., k / .28)
        sc = (.6 + .4 * (1 - (1 - u) ** 3) + .06 * math.sin(math.pi * u)) * (1 + .01 * math.sin(k * 2.2))
        put(img, cur[1], W / 2, cy + 3 * math.sin(k * 1.6), min(1, k / .12), 0, sc, 0)

    def subtitle(self, img, t, x, y, size=86):
        wd, spk = self.ep.word(t)
        if not wd: return
        f = mont(size, 800); d = ImageDraw.Draw(img); tw = d.textlength(wd, font=f)
        x = min(max(x, tw / 2 + 30), W - tw / 2 - 30)
        d.text((x - tw / 2, y), wd, font=f, fill=INK)

    def cta(self, img, t):
        """Крупный план: лицо главного справа, машет рукой; слева огромные слова по одному."""
        e = self.ep; r = self.rig["A"]
        fr = r.frame(e.pose("A", t), e.eyes("A", t), e.mouth("A", t))
        from rig2 import K
        pad = r.pad
        box = (round((pad + 300) * K), round(40 * K), round((pad + 1700) * K), round(1500 * K))
        cr = fr.crop(box); s = 2.18
        sp = cr.resize((round(cr.width * s), round(cr.height * s)), Image.LANCZOS)
        fx, fy = (pad + 881) * K - box[0], 350 * K - box[1]   # центр лица в кропе
        img.alpha_composite(sp, (round(W * .565 - fx * s), round(760 - fy * s)))
        wd, _ = e.word(t)
        if wd:
            wd = wd.upper(); size = 150; f = mont(size, 900); d = ImageDraw.Draw(img)
            while d.textlength(wd, font=f) > W * .37 and size > 56: size -= 6; f = mont(size, 900)
            d.text((36, 640), wd, font=f, fill=INK)

    def frame(self, i):
        t = i / FPS; e = self.ep
        img = bg_image().convert("RGBA"); sh = e.shot(t)
        if sh == "cta":
            self.cta(img, t)
        elif sh == "two":
            self.top(img, t, TOP_Y["two"])
            for who in "AB": self.char(img, who, t, DUO[who], DUO_FLOOR, DUO_H)
            _, spk = e.word(t); self.subtitle(img, t, DUO.get(spk or "A", W / 2), SUB_Y["two"])
        else:
            self.top(img, t, TOP_Y[sh])
            self.char(img, sh[-1], t, W / 2, SOLO_FLOOR, SOLO_H)
            self.subtitle(img, t, W / 2, SUB_Y[sh])
        if t > e.dur - .5: img.alpha_composite(Image.new("RGBA", (W, H), BG + (int(255 * min(1, (t - e.dur + .5) / .5)),)))
        return np.asarray(img.convert("RGB"))


def music_mix(voice_path, dur, out, gain=.12, sr=44100, style="chill"):
    """Голос + бит (pipeline/beat.py), бит приглушается под голос (сайдчейн) и плавно уходит в конце."""
    import wave
    from noir import load_wav
    import beat as bt
    v = load_wav(voice_path, sr); n = int(dur * sr)
    voice = np.zeros(n, np.float32); voice[:min(n, len(v))] = v[:n]
    m = bt.beat(dur, sr, style=style)[:n]
    env = np.convolve(np.abs(voice), np.ones(sr // 12) / (sr // 12), "same")
    duck = 1 - .45 * np.clip(env / (np.percentile(env, 95) * .35 + 1e-6), 0, 1)
    tt = np.arange(n) / sr
    mix = voice * .95 + m * gain * duck * np.clip((dur - tt) / 1.2, 0, 1)
    mix = mix / max(1, np.max(np.abs(mix)) / .97)
    with wave.open(out, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((mix * 32767).astype(np.int16).tobytes())


def _worker(args):
    ep_dir, ah, lo, hi, seg = args
    st = Stage(Ep(ep_dir, ah))
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + X264 + [seg], stdin=subprocess.PIPE)
    for i in range(lo, hi):
        p.stdin.write(st.frame(i).tobytes())
        if (i - lo) % 150 == 0: print(f"  [{os.path.basename(seg)}] {i - lo}/{hi - lo}", flush=True)
    p.stdin.close(); p.wait()


def render(ep_dir, out):
    ah = os.environ.get("AUDIO_HOME", ep_dir)
    e = Ep(ep_dir, ah); N = int(e.dur * FPS)
    rng = os.environ.get("FRAME_RANGE")
    if rng:
        st = Stage(e); FR = os.environ.get("FRAMES", "/tmp/pd_frames"); os.makedirs(FR, exist_ok=True)
        a, b, *s = map(int, rng.split(":")); s = s[0] if s else 1
        for i in range(a, min(b, N), s): Image.fromarray(st.frame(i)).save(f"{FR}/{i:05d}.jpg", quality=88)
        print("stills ->", FR); return
    procs = max(1, (os.cpu_count() or 2))
    tmp = os.path.splitext(out)[0] + "_parts"; os.makedirs(tmp, exist_ok=True)
    bounds = [N * k // procs for k in range(procs + 1)]
    jobs = [(ep_dir, ah, bounds[k], bounds[k + 1], os.path.join(tmp, f"seg{k}.mp4")) for k in range(procs)]
    import multiprocessing as mp
    ps = [mp.get_context("fork").Process(target=_worker, args=(j,)) for j in jobs]
    for p in ps: p.start()
    for p in ps:
        p.join()
        if p.exitcode: raise SystemExit("render worker failed")
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(j[4])}'\n" for j in jobs))
    wav = os.path.join(tmp, "mix.wav")
    music_mix(e.voice, e.dur, wav, gain=getattr(e.m, "MUSIC_GAIN", .12), style=getattr(e.m, "MUSIC", "chill"))
    master_mux(lst, wav, out); print("done", out)


def cover(ep_dir, out):
    """Обложка: крупная надпись (COVER.lines), элемент верхней зоны (COVER.top) и оба персонажа."""
    e = Ep(ep_dir); c = e.m.COVER; st = Stage(e)
    img = bg_image().convert("RGBA"); y = 150
    for text, col, size in c["lines"]:
        el = topviz.shadow(topviz.fit(topviz.hero_text(text, size, col), 1020, 400)); img.alpha_composite(el, (round(W / 2 - el.width / 2), y - 50)); y += el.height - 80
    if c.get("top"):
        el = topviz.build(c["top"]); img.alpha_composite(el, (round(W / 2 - el.width / 2), y))
    for who in "AB": st.char(img, who, 0., DUO[who], DUO_FLOOR + 120, DUO_H + 60)
    o = img.convert("RGB"); o.save(out, quality=94)
    o.crop((0, 240, W, 1680)).resize((540, 720), Image.LANCZOS).save(os.path.splitext(out)[0] + "_grid_preview.jpg", quality=92)
    print("cover", out)


if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2].rstrip("/")
    if cmd == "render": render(ep, sys.argv[3])
    elif cmd == "cover": cover(ep, sys.argv[3])
