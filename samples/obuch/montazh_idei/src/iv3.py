import sys
sys.path.insert(0, "/tmp/mi")
from vid import *
import ideas3 as S3
import ideas2 as S2


# ---------- 6. пролёт ×3 с полосой форматов ----------
def idea6():
    T0, T1 = 314.1, 420.0; SP = 3.0
    D = (T1 - T0) / SP; n = int(D * FPS)
    rng = [s for s in S2.SEGS if s[1] + s[2] > T0 and s[1] < T1]
    bx0, bx1, by, bh = 40, 1880, 1030, 26
    # полоса: серая подложка + цветные куски (заполняются по ходу)
    base_bar = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(base_bar)
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0)); df = ImageDraw.Draw(full)
    d.rounded_rectangle((bx0 - 8, by - 48, bx1 + 8, by + bh + 10), 16, fill=(255, 255, 255, 235))
    for nme, s, dur in rng:
        a = max(s, T0); b = min(s + dur, T1)
        xa = bx0 + (a - T0) / (T1 - T0) * (bx1 - bx0); xb = bx0 + (b - T0) / (T1 - T0) * (bx1 - bx0)
        d.rounded_rectangle((xa + 1, by, xb - 1, by + bh), 5, fill=(226, 230, 237, 255))
        df.rounded_rectangle((xa + 1, by, xb - 1, by + bh), 5, fill=S2.FCOL[S2.fmt_of(nme)] + (255,))
    lx = bx0 + 6
    for k in ["ведущий", "графика", "TradingView", "скрин", "рисовка"]:
        d.rounded_rectangle((lx, by - 36, lx + 18, by - 18), 4, fill=S2.FCOL[k] + (255,)); d.text((lx + 26, by - 42), k, font=inter(22, 600), fill=INK2)
        lx += 52 + tw(d, k, inter(22, 600))
    d.text((bx1 - 330, by - 42), "5:14 → 7:00 · ускорено ×3", font=inter(22, 700), fill=INK2)
    base_bar = np.asarray(base_bar); full = np.asarray(full)

    cmd = ["ffmpeg", "-v", "error", "-ss", f"{T0}", "-t", f"{T1 - T0}", "-i", FINAL, "-vf", f"setpts=PTS/{SP},fps={FPS}",
           "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]

    def gen():
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        fr = None
        for k in range(n):
            b = p.stdout.read(W * H * 3)
            if len(b) == W * H * 3: fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
            t = T0 + k / FPS * SP
            x = int(bx0 + (t - T0) / (T1 - T0) * (bx1 - bx0))
            f = over(fr, base_bar)
            f = over(f, full[:, :x + 1], (0, 0)) if x > 0 else f
            f[by - 6:by + bh + 6, max(0, x - 2):x + 2] = INK
            yield put_badge(f, 6, "ПРОЛЁТ ×3", bottom=960)
        p.stdout.close(); p.wait()
    # звук: голос ×3 без смены высоты, тише обычного
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{T0}", "-t", f"{T1 - T0}", "-i", FINAL, "-af", "atempo=2.0,atempo=1.5",
                        "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    a = np.frombuffer(r, np.float32).reshape(-1, 2).copy()
    a = fade(a, 30)
    a = a * loud_gain(a, -20.0)
    return encode("idea_06", gen(), a, n, loud=False)


# ---------- 12. заглушка записи экрана ----------
def idea12():
    n = 3 * FPS
    base = np.asarray(S3.placeholder_phone())
    px, py, pw = 1180, 100, 430

    def gen():
        for k in range(n):
            z = 1 + 0.02 * k / n
            f = cv2.warpAffine(base, np.float32([[z, 0, (1 - z) * 960], [0, z, (1 - z) * 540]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
            a = 0.5 + 0.5 * math.cos(k / FPS * 2 * math.pi * 1.2)
            cx, cy = (px + pw / 2 - 960) * z + 960, (py + 264 - 540) * z + 540
            L = Image.new("RGBA", (120, 120), (0, 0, 0, 0)); dd = ImageDraw.Draw(L)
            dd.ellipse((60 - 52 * z, 60 - 52 * z, 60 + 52 * z, 60 + 52 * z), outline=RED + (int(150 * a),), width=6)
            f = over(f, np.asarray(L), (cx - 60, cy - 60))
            yield put_badge(f, 12, "ЗАГЛУШКА")
    return encode("idea_12", gen(), silence(3.0), n, loud=False)


# ---------- титры и общий ролик ----------
def title_card(nn):
    c = new_canvas(1080).crop((0, 0, 1920, 1080)); d = ImageDraw.Draw(c)
    pill(d, (960, 400), f"ИДЕЯ {nn:02d}", inter(34, 700), TEAL, (255, 255, 255), padx=26, pady=12, sp=4, anchor="c")
    s = TITLES[nn]; f = mont(84, 900)
    d.text((960 - tw(d, s, f) / 2, 490), s, font=f, fill=INK)
    sub = "было → стало · материал выпуска 2" if nn not in (6, 12) else ("пролёт по отрезку 5:14–7:00" if nn == 6 else "честная заглушка: нужна запись владельца")
    d.text((960 - tw(d, sub, inter(34, 500)) / 2, 610), sub, font=inter(34, 500), fill=INK2)
    return np.asarray(c.convert("RGB"))


def titles():
    for nn in range(1, 13):
        img = title_card(nn); n = int(1.5 * FPS)

        def gen(img=img):
            for k in range(n):
                a = min(1, k / 8)
                yield (img.astype(np.float32) * a + 244 * (1 - a)).astype(np.uint8)
        encode(f"_title_{nn:02d}", gen(), silence(1.5), n, loud=False, outdir=TMP)


def combine():
    lst = f"{TMP}/concat.txt"
    with open(lst, "w") as f:
        for nn in range(1, 13):
            f.write(f"file '{TMP}/_title_{nn:02d}.mp4'\nfile '{VOUT}/idea_{nn:02d}.mp4'\n")
    out = f"{OUT}/montazh_idei_video.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
                    "-movflags", "+faststart", out], check=True)
    return out


if __name__ == "__main__":
    import time
    for x in sys.argv[1:]:
        t = time.time(); r = globals()[x]() if not x.isdigit() else globals()[f"idea{x}"](); print(r, f"{time.time() - t:.0f} c", flush=True)
