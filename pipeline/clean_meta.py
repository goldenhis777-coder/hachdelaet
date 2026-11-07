"""Чистка технических метаданных видео перед отправкой/публикацией: видео без перекодирования (звук пережимается без подписи кодека): убираем теги контейнера
(encoder Lavf, handler_name, vendor_id) и SEI-строку x264 с настройками кодека. Картинка и звук не меняются.
    python3 pipeline/clean_meta.py in.mp4 out.mp4"""
import os, subprocess, sys, tempfile


def clean(src, dst=None):
    dst = dst or os.path.join(tempfile.mkdtemp(), os.path.basename(src))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a?", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-map_metadata", "-1", "-map_chapters", "-1", "-bsf:v", "filter_units=remove_types=6",
                    "-metadata:s:v", "handler_name=", "-metadata:s:a", "handler_name=",
                    "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact",
                    "-movflags", "+faststart", dst], check=True)
    return dst


if __name__ == "__main__":
    print(clean(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
