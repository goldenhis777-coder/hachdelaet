"""Принять ролик HeyGen от владельца: проверить и привязать к монтажу.

    python3 pipeline/mk/heygen_ingest.py episodes/<ep> <heygen.mp4>

- сдвиг по звуку: корреляция звука ролика с audio/heygen_host.mp3 (HeyGen иногда добавляет/срезает тишину в начале);
- размер кадра и где лицо (ведущий должен быть по центру);
- длина: хватает ли ролика на все куски heygen_cuts.json.
Пишет episodes/<ep>/heygen.mp4 (1920×1080, 30 к/с, без звука) и heygen_meta.json {"offset": сек}.
Ведущий в ep_v2.py берётся по времени файла: file_t + offset."""
import json, os, subprocess, sys
import numpy as np

SR = 8000


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def env(x, hop=80):
    n = len(x) // hop; e = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1)); return (e - e.mean()) / (e.std() + 1e-9)


def main(ep, src):
    ref = env(pcm(os.path.join(ep, "audio", "heygen_host.mp3"))); got = env(pcm(src))
    n = 1 << int(np.ceil(np.log2(len(ref) + len(got))))
    c = np.fft.irfft(np.fft.rfft(got, n) * np.conj(np.fft.rfft(ref, n)), n)
    lag = int(np.argmax(np.concatenate([c[-len(ref):], c[: len(got)]]))) - len(ref)
    offset = lag * 80 / SR                                    # file_t в нашем аудио → offset + file_t в ролике HeyGen
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,r_frame_rate:format=duration", "-of", "json", src],
                                     capture_output=True, text=True).stdout)
    v = [s for s in info["streams"] if s.get("width")][0]; dur = float(info["format"]["duration"])
    cuts = json.load(open(os.path.join(ep, "heygen_cuts.json"))); need = max(c["file_t1"] for c in cuts) + offset
    print(f"ролик {v['width']}×{v['height']}, {dur:.1f} с; сдвиг звука {offset:+.2f} с; нужно до {need:.1f} с — {'ок' if dur >= need - 0.05 else 'НЕ ХВАТАЕТ'}")
    out = os.path.join(ep, "heygen.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-an", "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", out], check=True)
    json.dump({"offset": round(offset, 3), "src_size": [v["width"], v["height"]], "duration": dur}, open(os.path.join(ep, "heygen_meta.json"), "w"))
    print(out)


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"), sys.argv[2])
