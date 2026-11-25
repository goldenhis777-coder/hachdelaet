"""Проба Veo-сценки-истории. ВНИМАНИЕ: текст внизу на сценках владелец запретил 25.11.2026 (там голос) — в выпусках не использовать.
    python3 pipeline/mk/scene_demo.py <out.mp4> <clip1.mp4>:<t_crash> [<clip2.mp4>:<t_crash> ...]
t_crash — секунда, когда график «переворачивается»: до неё одна фраза, после — другая. Звук берётся из роликов Veo."""
import os, sys, subprocess
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import brand_mock as B, brand_anim as A
from brand_mock import W, H, YEL, RED

FPS = 30; WHITE = (255, 255, 255)
_grad = (np.clip((np.arange(H) - H * 0.70) / (H * 0.30), 0, 1) * 150 / 255).astype(np.float32)[:, None, None]


def clip_scene(path, t_crash, lines1, lines2, T=8.0):
    frs = A.clip_frames(path, 0.0, T + 0.1); n = len(frs)
    for k in range(int(T * FPS)):
        t = k / FPS; fr = frs[min(n - 1, int(t * 24))].astype(np.float32)
        im = Image.fromarray((fr * (1 - _grad)).clip(0, 255).astype(np.uint8)).convert("RGBA")
        if t < t_crash - 0.15: B.kinetic_line(t - 0.35, lines1, base=im, tag=False)
        else: B.kinetic_line(t - t_crash, lines2, base=im, tag=False)
        yield im


def main(out, specs):
    tmp = out + ".video.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    L1 = [("ВСЕ ДЕНЬГИ", WHITE, 0.0), ("В ОДНУ МОНЕТУ", YEL, 0.35)]
    L2 = [("И ВСЁ", WHITE, 0.0), ("ПОТЕРЯЛИ", RED, 0.3)]
    clips = []
    for sp in specs:
        path, tc = sp.rsplit(":", 1); clips.append(path)
        for im in clip_scene(path, float(tc), L1, L2): enc.stdin.write(im.convert("RGB").tobytes())
    enc.stdin.close(); enc.wait()
    ins = sum([["-i", c] for c in clips], [])
    fl = "".join(f"[{i + 1}:a]atrim=0:8,asetpts=PTS-STARTPTS[a{i}];" for i in range(len(clips))) + "".join(f"[a{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=0:a=1[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, *ins, "-filter_complex", fl, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)
    os.remove(tmp); print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
