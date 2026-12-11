"""Обработка кадров ведущего из HeyGen «под живую камеру» (чтобы меньше палилось, что ИИ). Предложено 11.12.2026, ждёт
одобрения владельца на его ролике HeyGen. Что делает: чуть приподнятые чёрные и мягкие света (как у камеры, а не «цифра»),
лёгкий контраст, −12 % насыщенности, тёплые света/холодные тени, чуть мягче резкость (HeyGen пересушивает кожу и зубы),
лёгкий сдвиг каналов как у объектива, виньетка, живое зерно (у ИИ-видео его нет — главный признак «пластика»).

    python3 pipeline/mk/host_grade.py in.mp4 out.mp4 [--grain 7]
"""
import argparse
import subprocess

def grade(grain=7):
    return ("eq=saturation=0.88:contrast=1.07:gamma=0.97,"
            "curves=master='0/0.04 0.3/0.27 0.7/0.74 1/0.95',"
            "colorbalance=rs=-0.03:bs=0.035:rh=0.015:bh=-0.02,"
            "unsharp=5:5:-0.3,rgbashift=rh=1:bh=-1,vignette=angle=0.55,"
            f"noise=alls={grain}:allf=t+u")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--grain", type=int, default=7)
    a = ap.parse_args()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.inp, "-vf", grade(a.grain), "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "16", "-c:a", "copy", a.out], check=True)
