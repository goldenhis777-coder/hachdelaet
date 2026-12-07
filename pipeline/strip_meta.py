#!/usr/bin/env python3
"""Убрать ВСЕ метаданные из готового видео/картинки без пережатия (правило владельца 07.12.2026).

    python3 pipeline/strip_meta.py in.mp4 out.mp4     # видео: теги контейнера, главы, handler/vendor, x264-строка (SEI) — поток не пережимается
    python3 pipeline/strip_meta.py in.jpg out.jpg     # картинка: EXIF/XMP/ICC-комментарии, пиксели те же (JPEG q=97, PNG без потерь)
Проверка: в конце печатает, что осталось (ffprobe / EXIF).
"""
import os, subprocess, sys


def video(src, dst):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v", "-map", "0:a?", "-c", "copy",
                    "-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact",
                    "-bsf:v", "filter_units=remove_types=6", "-metadata:s", "handler_name=", "-metadata:s", "vendor_id=",
                    "-movflags", "+faststart", dst], check=True)
    print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags:stream_tags", "-of", "default=nw=1", dst],
                         capture_output=True, text=True).stdout or "метаданных нет")


def image(src, dst):
    from PIL import Image
    im = Image.open(src)
    clean = Image.new(im.mode, im.size)
    clean.putdata(list(im.getdata()))
    if dst.lower().endswith((".jpg", ".jpeg")):
        clean.convert("RGB").save(dst, quality=97, subsampling=0)
    else:
        clean.save(dst)
    print("EXIF:", dict(Image.open(dst).getexif()) or "нет")


if __name__ == "__main__":
    s, d = sys.argv[1], sys.argv[2]
    (image if s.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) else video)(s, d)
