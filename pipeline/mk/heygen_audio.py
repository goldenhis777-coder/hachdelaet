"""Аудио ведущего для HeyGen + карта монтажа.

episodes/<ep>/audio/voice_final.wav + result_final.json (из pipeline/group_mix.py) + episodes/<ep>/montage.json
  → audio/voice_chain.wav        вся озвучка: вдохи приглушены (debreath) + дикторская цепочка №2 (для финального сведения)
  → audio/heygen_host.mp3        только реплики «host» подряд, между кусками пауза PAUSE с (ведущий молчит)
  → heygen_cuts.json             кусок → время в ролике (ep_t0..ep_t1) и в файле HeyGen (file_t0..file_t1)
  → montage.md                   карта: где ведущий в кадре, где вставки (для владельца)

    python3 pipeline/mk/heygen_audio.py episodes/<ep>
"""
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from noir import load_wav
from debreath import debreath
from voice_chain import CHAIN

SR = 44100
PAUSE, LEAD, PRE, POST = 0.8, 0.3, 0.10, 0.25
KIND = {"host": "ВЕДУЩИЙ", "tv": "график TradingView", "news": "новость", "card": "карточка/3D", "veo": "сценка Veo"}


def wav_out(x, path):
    tmp = path + ".raw"; x.astype(np.float32).tofile(tmp)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp, "-c:a", "pcm_s16le", path],
                   check=True); os.remove(tmp)


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def main(ep):
    au = os.path.join(ep, "audio")
    res = json.load(open(os.path.join(au, "result_final.json")))
    mont = json.load(open(os.path.join(ep, "montage.json")))
    x = load_wav(os.path.join(au, "voice_final.wav"), SR).astype(np.float32)
    y, n = debreath(x, SR, res["words"]); print("вдохов приглушено:", n)
    wav_out(y, os.path.join(au, "_clean.wav"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(au, "_clean.wav"), "-af", CHAIN, "-ar", str(SR), "-ac", "1",
                    os.path.join(au, "voice_chain.wav")], check=True); os.remove(os.path.join(au, "_clean.wav"))
    v = load_wav(os.path.join(au, "voice_chain.wav"), SR).astype(np.float32)
    lines = res["lines"]; assert len(lines) == len(mont), (len(lines), len(mont))

    runs = []                                            # подряд идущие реплики ведущего — один кусок
    for i, m in enumerate(mont):
        if m["kind"] != "host": continue
        if runs and runs[-1][-1] == i - 1: runs[-1].append(i)
        else: runs.append([i])
    parts, cuts, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
    for k, r in enumerate(runs):
        a = max(0.0, lines[r[0]]["start"] - PRE)
        nxt = lines[r[-1] + 1]["start"] if r[-1] + 1 < len(lines) else len(v) / SR
        b = min(lines[r[-1]]["end"] + POST, (lines[r[-1]]["end"] + nxt) / 2 if nxt > lines[r[-1]]["end"] else lines[r[-1]]["end"] + POST)
        seg = v[int(a * SR):int(b * SR)].copy(); f = int(.01 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        cuts.append(dict(seg=k + 1, lines=r, ep_t0=round(a, 3), ep_t1=round(b, 3), file_t0=round(t, 3), file_t1=round(t + len(seg) / SR, 3),
                         text=" ".join(lines[i]["text"] for i in r)))
        parts += [seg, np.zeros(int(PAUSE * SR), np.float32)]; t += len(seg) / SR + PAUSE
    host = np.concatenate(parts)
    wav_out(host, os.path.join(au, "_host.wav"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(au, "_host.wav"), "-c:a", "libmp3lame", "-b:a", "256k",
                    os.path.join(au, "heygen_host.mp3")], check=True); os.remove(os.path.join(au, "_host.wav"))
    json.dump(cuts, open(os.path.join(ep, "heygen_cuts.json"), "w"), ensure_ascii=False, indent=1)

    total, hsum = len(v) / SR, sum(c["ep_t1"] - c["ep_t0"] for c in cuts)
    md = [f"# Карта монтажа — {os.path.basename(ep)}", "",
          f"Ролик ≈ {mmss(total)}, ведущий в кадре ≈ {mmss(hsum)} ({len(cuts)} кусков). Файл для HeyGen — {mmss(len(host) / SR)}.", "",
          "| Время в ролике | Что в кадре | Файл HeyGen | Текст |", "|---|---|---|---|"]
    ci = {i: c for c in cuts for i in c["lines"]}
    for i, m in enumerate(mont):
        L = lines[i]; c = ci.get(i)
        hg = f"кусок {c['seg']}: {mmss(c['file_t0'])}–{mmss(c['file_t1'])}" if c and c["lines"][0] == i else ""
        what = KIND[m["kind"]] + (f" — {m['note']}" if m["note"] else "")
        txt = L["text"] if len(L["text"]) < 70 else L["text"][:67] + "…"
        md.append(f"| {mmss(L['start'])} | {what} | {hg} | {txt} |")
    open(os.path.join(ep, "montage.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"ролик {mmss(total)}, ведущий {mmss(hsum)} в {len(cuts)} кусках, файл HeyGen {mmss(len(host) / SR)}")


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"))
