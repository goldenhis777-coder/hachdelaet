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
from debreath import debreath, debreath_deep
from voice_chain import CHAIN

SR = 44100
PAUSE, LEAD, PRE, POST = 0.15, 0.3, 0.10, 0.25          # PRE/POST — ведущий в кадре чуть раньше/позже своих слов
HANDLE_PRE, HANDLE_POST, MERGE = 1.0, 0.4, 0.0          # разгон 1 с до выхода ведущего; близкие выходы НЕ склеиваем (лимиты HeyGen)
KIND = {"host": "ВЕДУЩИЙ", "tv": "график TradingView", "news": "новость", "card": "карточка/3D", "veo": "сценка Veo"}


def wav_out(x, path):
    tmp = path + ".raw"; x.astype(np.float32).tofile(tmp)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp, "-c:a", "pcm_s16le", path],
                   check=True); os.remove(tmp)


def plain_norm(src, dst, I=-14.0, TP=-1.5):
    """Без компрессора и эквалайзера (компрессор вытягивает вдохи): двухпроходный loudnorm в линейном режиме —
    одно усиление на весь файл, соотношение речь/вдохи не меняется."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"loudnorm=I={I}:TP={TP}:LRA=20:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = (f"loudnorm=I={I}:TP={TP}:LRA=20:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", af, "-ar", str(SR), "-ac", "1", dst], check=True)


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def voice_track(ep, x, words):
    """Полная дорожка для ролика → audio/voice_chain.wav по настройкам episodes/<ep>/voice.json:
    "debreath": off | deep | (по умолчанию — у границ фраз), "chain": false — без цепочки №2, только громкость.
    Общая для heygen_audio и respeak (чтобы правки фраз не возвращали обработку Седого)."""
    au = os.path.join(ep, "audio"); vj = os.path.join(ep, "voice.json")
    ov = json.load(open(vj, encoding="utf-8")) if os.path.exists(vj) else {}
    if ov.get("debreath") == "off":                      # голос как есть (Мэд, владелец 29.11: «как в пробе — всё норм»)
        y = x.copy(); print("вдохи не трогаем")
    elif ov.get("debreath") == "deep":                   # вдохи убираются по всему файлу (−32 дБ)
        y, n = debreath_deep(x, SR); print("вдохов убрано (deep):", n, debreath_deep.stats)
    else:
        y, n = debreath(x, SR, words); print("вдохов приглушено:", n)
    wav_out(y, os.path.join(au, "_clean.wav"))
    use_chain = ov.get("chain", True)
    if use_chain:                                        # цепочка №2 (голос Седого/Daniel)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(au, "_clean.wav"), "-af", CHAIN, "-ar", str(SR), "-ac", "1",
                        os.path.join(au, "voice_chain.wav")], check=True)
    else:                                                # голос как есть, только громкость
        plain_norm(os.path.join(au, "_clean.wav"), os.path.join(au, "voice_chain.wav"))
    print("обработка голоса:", "цепочка №2" if use_chain else "без цепочки (только громкость)")
    os.remove(os.path.join(au, "_clean.wav"))
    return ov


def main(ep):
    au = os.path.join(ep, "audio")
    res = json.load(open(os.path.join(au, "result_final.json")))
    mont = json.load(open(os.path.join(ep, "montage.json")))
    x = load_wav(os.path.join(au, "voice_final.wav"), SR).astype(np.float32)
    ov = voice_track(ep, x, res["words"])
    v = load_wav(os.path.join(au, "voice_chain.wav"), SR).astype(np.float32)
    lines = res["lines"]; assert len(lines) == len(mont), (len(lines), len(mont))

    runs = []                                            # подряд идущие реплики ведущего — один выход в кадр
    for i, m in enumerate(mont):
        if m["kind"] != "host": continue
        if runs and runs[-1][-1] == i - 1: runs[-1].append(i)
        else: runs.append([i])
    T = len(v) / SR; ws = res["words"]
    # Куски для HeyGen — НЕПРЕРЫВНАЯ речь с запасом: HANDLE_PRE с до выхода ведущего и HANDLE_POST после (губы и мимика
    # успевают «войти» в речь, на склейке ведущий уже говорит). Близкие выходы (разрыв < MERGE с) — один общий кусок.
    # Запасы потом отрезаются в монтаже; в кадре остаётся только своё время (ep_t0..ep_t1).
    chunks = []
    for r in runs:
        a0, b0 = lines[r[0]]["start"], lines[r[-1]]["end"]
        a = max([0.0] + [w["start"] for w in ws if w["start"] <= a0 - HANDLE_PRE])          # от начала слова
        b = min([T] + [w["end"] + .08 for w in ws if w["end"] >= b0 + HANDLE_POST])          # до конца слова
        if chunks and a - chunks[-1]["b"] < MERGE: chunks[-1]["b"] = b; chunks[-1]["runs"].append(r)
        else: chunks.append(dict(a=a, b=b, runs=[r]))
    pause = float(ov.get("heygen_pause", PAUSE))           # тишина между кусками в файле HeyGen
    parts, cuts, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
    for ci_, c in enumerate(chunks):
        seg = v[int(c["a"] * SR):int(c["b"] * SR)].copy(); f = int(.02 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        c["file_a"] = t
        for r in c["runs"]:
            e0 = max(c["a"], lines[r[0]]["start"] - PRE); e1 = min(c["b"], lines[r[-1]]["end"] + POST)
            cuts.append(dict(seg=len(cuts) + 1, chunk=ci_ + 1, lines=r, ep_t0=round(e0, 3), ep_t1=round(e1, 3),
                             file_t0=round(t + e0 - c["a"], 3), file_t1=round(t + e1 - c["a"], 3),
                             text=" ".join(lines[i]["text"] for i in r)))
        parts += [seg, np.zeros(int(pause * SR), np.float32)]; t += len(seg) / SR + pause
    host = np.concatenate(parts)
    print("кусков для HeyGen:", len(chunks), "; выходов ведущего:", len(cuts),
          "; самый короткий кусок %.1f с" % min(c["b"] - c["a"] for c in chunks))
    wav_out(host, os.path.join(au, "_host.wav"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(au, "_host.wav"), "-c:a", "libmp3lame", "-b:a", "256k",
                    os.path.join(au, "heygen_host.mp3")], check=True); os.remove(os.path.join(au, "_host.wav"))
    json.dump(cuts, open(os.path.join(ep, "heygen_cuts.json"), "w"), ensure_ascii=False, indent=1)

    total, hsum = len(v) / SR, sum(c["ep_t1"] - c["ep_t0"] for c in cuts)
    md = [f"# Карта монтажа — {os.path.basename(ep)}", "",
          f"Ролик ≈ {mmss(total)}, ведущий в кадре ≈ {mmss(hsum)} ({len(cuts)} выходов). Файл для HeyGen — {mmss(len(host) / SR)}: "
          f"{len(chunks)} кусков непрерывной речи, у каждого запас {HANDLE_PRE:g} с до и {HANDLE_POST:g} с после выхода ведущего "
          f"(запас в ролик не идёт), между кусками {float(ov.get('heygen_pause', PAUSE)):g} с тишины.", "",
          "| Время в ролике | Что в кадре | Файл HeyGen | Текст |", "|---|---|---|---|"]
    ci = {i: c for c in cuts for i in c["lines"]}
    for i, m in enumerate(mont):
        L = lines[i]; c = ci.get(i)
        hg = f"кусок {c['chunk']}: {mmss(c['file_t0'])}–{mmss(c['file_t1'])}" if c and c["lines"][0] == i else ""
        what = KIND[m["kind"]] + (f" — {m['note']}" if m["note"] else "")
        txt = L["text"] if len(L["text"]) < 70 else L["text"][:67] + "…"
        md.append(f"| {mmss(L['start'])} | {what} | {hg} | {txt} |")
    open(os.path.join(ep, "montage.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"ролик {mmss(total)}, ведущий {mmss(hsum)} в {len(cuts)} кусках, файл HeyGen {mmss(len(host) / SR)}")


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"))
