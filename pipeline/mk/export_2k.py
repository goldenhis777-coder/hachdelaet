"""Выдача готового ролика владельцу: 2K (2560×1440, lanczos + лёгкая резкость), CRF 16, AAC 320k, БЕЗ метаданных
(владелец 02.12.2026: «в хорошем качестве в 2К + с удалением метаданных»): -map_metadata -1, bitexact, без SEI x264, без тегов encoder.

    python3 pipeline/mk/export_2k.py in.mp4 out.mp4"""
import subprocess, sys
src, out = sys.argv[1], sys.argv[2]; tmp = out + ".tmp.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", "scale=2560:1440:flags=lanczos,unsharp=5:5:0.6:5:5:0.0",
                "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-profile:v", "high", "-level", "5.1", "-pix_fmt", "yuv420p", "-r", "30", "-g", "60",
                "-bsf:v", "filter_units=remove_types=6", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-map_metadata", "-1", "-map_chapters", "-1",
                "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact", tmp], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-map", "0", "-c", "copy", "-map_metadata", "-1", "-map_chapters", "-1",
                "-metadata:s:v:0", "encoder=", "-metadata:s:a:0", "encoder=", "-metadata:s:v:0", "handler_name=", "-metadata:s:a:0", "handler_name=",
                "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact", "-movflags", "+faststart", out], check=True)
subprocess.run(["rm", "-f", tmp])
data = open(out, "rb").read()
print(out, f"{len(data) / 1e6:.0f} МБ", "| следы кодировщика:", {s: data.count(s.encode()) for s in ("x264", "Lavf", "Lavc", "encoder")})
