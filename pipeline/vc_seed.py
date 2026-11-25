"""Перекраска голоса открытой моделью Seed-VC (github.com/Plachtaa/seed-vc, MIT): озвучка v3 (правильная интонация)
→ звучание как в образце v2. Работает в GitHub Actions на CPU.

Ограничение канала: применяем ТОЛЬКО к нашей же лицензированной озвучке голосом Daniel (ElevenLabs через Lumean),
образец — тоже Daniel. Чужие голоса и живых людей этим не перекрашиваем.

jobs/vc/<name>.json: {"source": "...", "reference": "...", "out_dir": "...",
                      "variants": [{"name": "sp22k", "f0": false, "steps": 30, "cfg": 0.7}]}"""
import glob, json, os, shutil, subprocess, sys

REPO = os.environ.get("SEEDVC_DIR", "/tmp/seed-vc")

for jp in sorted(glob.glob("jobs/vc/*.json")):
    j = json.load(open(jp)); od = j["out_dir"]; os.makedirs(od, exist_ok=True)
    for v in j["variants"]:
        out = os.path.join(od, v["name"] + ".wav")
        if os.path.exists(out): continue
        tmp = f"/tmp/vc_{v['name']}"; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
        cmd = [sys.executable, "inference.py", "--source", os.path.abspath(j["source"]), "--target", os.path.abspath(j["reference"]),
               "--output", tmp, "--diffusion-steps", str(v.get("steps", 30)), "--length-adjust", "1.0",
               "--inference-cfg-rate", str(v.get("cfg", 0.7)), "--f0-condition", str(v.get("f0", False)),
               "--auto-f0-adjust", "False", "--semi-tone-shift", str(v.get("semitones", 0)), "--fp16", "False"]
        import time; t0 = time.time()
        print("::group::", v["name"]); print(" ".join(cmd), flush=True)
        r = subprocess.run(cmd, cwd=REPO); print("::endgroup::"); print(f"::notice::{v['name']}: {time.time() - t0:.0f} с", flush=True)
        wavs = sorted(glob.glob(os.path.join(tmp, "*.wav")))
        if r.returncode or not wavs: print(f"::warning::{v['name']}: не получилось (код {r.returncode})"); continue
        shutil.copy(wavs[-1], out); print(f"::notice::{v['name']}: готово → {out}")
