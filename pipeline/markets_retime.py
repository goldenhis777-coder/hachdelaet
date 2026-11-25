"""Ведущий без ускорений: клипы Veo идут с родной скоростью, его речь заменена голосом Андрея (ElevenLabs Voice Changer,
pipeline/eleven_sts.py → samples/sts/<ep>/out/hNN.mp3). Куски с ведущим занимают столько, сколько говорил Veo; остальное
(графики, карточки) — как в обычном монтаже. Надписи внутри кусков привязаны к словам через выравнивание речи (host.inv).

    python3 pipeline/markets_retime.py <ep> <img_dir> <out.mp4> <t0> <t1> [--veo-audio]
t0, t1 — отрезок по времени обычного монтажа (с). --veo-audio: вместо голоса Андрея оставить звук Veo (для проверки)."""
import os, sys, runpy, subprocess, numpy as np

ep, img, out, T0, T1 = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
VEO = "--veo-audio" in sys.argv
sys.argv = ["x", ep, img, "/tmp/retime_scratch", "--noop"]
g = runpy.run_path(os.path.join(os.path.dirname(__file__), "markets_render.py"), run_name="mr")
from mk import host as HM
W, H, FPS, SH, TOT, HOST = g["W"], g["H"], g["FPS"], g["SHOTS"], g["TOTAL"], g["HOST"]
over, ease, kb, img_bg = g["over"], g["ease"], g["kb"], g["img_bg"]
SR = 44100; VOICE = g["voice_track"](SR)
STS = os.path.join("samples", "sts", os.path.basename(ep.rstrip("/")), "out")


def load(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


# --- отрезки: обычные и куски ведущего ---
segs, t = [], T0
for k, c in enumerate(HOST.chunks):
    if c["d1"] <= T0 + 1e-3 or c["d0"] >= T1 - 1e-3: continue
    if c["d0"] > t + 1e-3: segs.append(("plain", t, c["d0"]))
    M = HOST.prep(k); segs.append(("host", k, c, M)); t = c["d1"]
if t < T1 - 1e-3: segs.append(("plain", t, T1))


def seg_len(s):
    if s[0] == "plain": return s[2] - s[1]
    _, k, c, M = s
    return (c["a0"] - c["d0"]) + (M["ve"] - M["vs"]) + (c["d1"] - c["a1"])


# --- звук ---
parts = []
for s in segs:
    n = round(seg_len(s) * FPS) * SR // FPS          # длина ровно по кадрам, чтобы звук не уползал
    if s[0] == "plain":
        a = VOICE[int(s[1] * SR):int(s[1] * SR) + n]
    else:
        _, k, c, M = s
        src = os.path.join(STS, c["id"] + ".mp3")
        conv = load(M["path"] if VEO or not os.path.exists(src) else src)
        if not VEO and not os.path.exists(src): print(f"   {c['id']}: нет голоса Андрея — звук Veo", flush=True)
        lead = c["a0"] - c["d0"]; pad0, pad1 = min(0.04, lead, M["vs"]), 0.06
        sp = conv[int((M["vs"] - pad0) * SR):int((M["ve"] + pad1) * SR)].copy()
        f = int(0.015 * SR); sp[:f] *= np.linspace(0, 1, f); sp[-f:] *= np.linspace(1, 0, f)
        ref = VOICE[int(c["a0"] * SR):int(c["a1"] * SR)]
        sp *= np.sqrt((ref ** 2).mean() + 1e-9) / np.sqrt((sp ** 2).mean() + 1e-9)     # громкость как у озвучки
        a = np.zeros(n, np.float32); i = int((lead - pad0) * SR); a[i:i + len(sp)] = sp[:max(0, n - i)]
    parts.append(np.pad(a, (0, max(0, n - len(a))))[:n])
audio = np.concatenate(parts).astype(np.float32)

# --- картинка ---
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "/tmp/retime_v.mp4"], stdin=subprocess.PIPE)
for s in segs:
    nf = round(seg_len(s) * FPS)
    for j in range(nf):
        u = j / FPS
        if s[0] == "plain":
            t = s[1] + u; fr = None
        else:
            _, k, c, M = s; lead = c["a0"] - c["d0"]; spn = M["ve"] - M["vs"]
            if u < lead: t = c["d0"] + u; vt = M["vs"] - (lead - u)
            elif u < lead + spn: w = u - lead; t = c["a0"] + HOST.inv(k, w); vt = M["vs"] + w
            else: e = u - lead - spn; t = c["a1"] + e; vt = M["ve"] + e
            fr = HOST.frame_v(k, vt)
        idx = max([i for i, x in enumerate(SH) if x["t"] <= t] or [0]); sh = SH[idx]; tn = SH[idx + 1]["t"] if idx + 1 < len(SH) else TOT
        b = sh["bg"]
        if fr is None:
            if b[0] == "host": fr = HOST.frame(t) if HOST.has(t) else kb(img_bg("calm_desk"), t, sh["t"], tn, idx)
            elif b[0] == "img": fr = kb(img_bg(b[1]), t, sh["t"], tn, idx)
            elif b[0] == "chart": fr = b[1].frame(t)
            elif b[0] == "black": fr = g["BLACK"].copy()
            elif b[0] == "slats": fr = g["SLATS"].copy()
            else: fr = g["GREY"].copy()
        for ti, to, lay in sh.get("over", []):
            to = to if to is not None else tn
            if ti <= t < to: fr = over(fr, lay, ease((t - ti) / 0.25))
        if b[0] == "chart": fr = over(fr, g["SRC"])
        fr = over(fr, g["TAG"]); fr = over(fr, g["DISC"])
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
open("/tmp/retime_a.f32", "wb").write(audio.tobytes())
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/retime_v.mp4", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "/tmp/retime_a.f32",
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5:LRA=9", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-shortest", out], check=True)
print(f"готово: {out} — {len(audio) / SR:.1f} c (было {T1 - T0:.1f} c)", flush=True)
