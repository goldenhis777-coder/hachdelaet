"""Удаление всех метаданных перед отправкой (владелец 03.12.2026: «в ТГ видосы с удалением всех метаданных»).
Видео: без тегов контейнера и дорожек (encoder, handler, даты, язык), без SEI в H.264 (строка настроек x264), без глав.
Картинки: пересохраняются без EXIF/комментариев.
python3 pipeline/vanya_mont/strip_meta.py <in> <out>"""
import os, subprocess, sys
from PIL import Image

def strip_video(src, dst):
    tmp = dst + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a:0?", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000",                       # звук заново: иначе в AAC остаётся метка Lavc
                    "-bsf:v", "filter_units=remove_types=6", "-map_metadata", "-1", "-map_metadata:s:v", "-1", "-map_metadata:s:a", "-1",
                    "-map_chapters", "-1", "-metadata:s:v", "handler_name=", "-metadata:s:a", "handler_name=",
                    "-metadata:s:v", "vendor_id=", "-metadata:s:a", "vendor_id=", "-metadata:s:v", "language=", "-metadata:s:a", "language=",
                    "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact", "-movflags", "+faststart", tmp], check=True)
    raw = bytearray(open(tmp, "rb").read())                                  # имена обработчиков дорожек (VideoHandler/SoundHandler) → пусто
    for name in (b"VideoHandler", b"SoundHandler"):
        i = raw.find(name)
        while i >= 0:
            raw[i:i + len(name)] = b"\0" * len(name); i = raw.find(name, i + 1)
    open(tmp, "wb").write(raw); os.replace(tmp, dst)

def strip_image(src, dst):
    im = Image.open(src); im = im.convert("RGB")
    Image.frombytes("RGB", im.size, im.tobytes()).save(dst, quality=95)   # без EXIF / ICC / комментариев

def check(path):
    tags = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags:stream_tags", "-of", "compact", path],
                          capture_output=True, text=True).stdout.strip()
    raw = open(path, "rb").read()
    return tags, [s for s in (b"x264", b"Lavf", b"Lavc", b"libx264", b"HandBrake") if s in raw]

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    (strip_image if src.lower().endswith((".jpg", ".jpeg", ".png")) else strip_video)(src, dst)
    if not dst.lower().endswith((".jpg", ".jpeg", ".png")): print(check(dst))
    print(dst)
