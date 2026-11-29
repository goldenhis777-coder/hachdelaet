"""Аудио ведущего для HeyGen + карта монтажа.

episodes/<ep>/audio/voice_final.wav + result_final.json (из pipeline/group_mix.py) + episodes/<ep>/montage.json
  → audio/voice_chain.wav        вся озвучка: вдохи приглушены (debreath) + дикторская цепочка №2 (для финального сведения)
  → audio/heygen_host.mp3        только куски ведущего, которые реально в кадре (по plan.json/seq), между кусками пауза (ведущий молчит)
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

    # Владелец 29.11.2026: «чела с HeyGen генерим только то, что в кадре покажется — чтоб просто так кредиты не тратить».
    # Поэтому берём не целые реплики «host», а только КУСКИ ведущего из plan.json (seq): если внутри реплики ведущего
    # идут карточка/график/новость — этот отрезок в HeyGen не отправляем. plan.json должен быть готов ДО этого шага.
    T = len(v) / SR; ws = res["words"]
    import ep_v2 as EV
    EV.set_dirs(ep); _, _, plan, fb, _ = EV.load(ep)
    iv = []                                               # [t0, t1, реплика] — ведущий в кадре
    for i, m in enumerate(mont):
        if m["kind"] != "host": continue
        n = fb[i + 1] - fb[i]
        for pk, tp, np_, ps in EV.pieces_of(ep, i, fb[i] / EV.FPS, n, plan.get(i, {}), "host"):
            if pk != "host": continue
            t1 = tp + np_ / EV.FPS
            if iv and abs(iv[-1][1] - tp) < 0.02: iv[-1][1] = t1; iv[-1][2].append(i)        # стык кусков — один выход
            else: iv.append([tp, t1, [i]])
    pause = float(ov.get("heygen_pause", PAUSE))
    # Кусок для HeyGen = выход ведущего + разгон HANDLE_PRE до и HANDLE_POST после (губы входят в речь; запас в ролик не идёт).
    # Соседние выходы склеиваем, только если так файл КОРОЧЕ (разрыв меньше, чем два запаса + пауза) — экономия кредитов.
    chunks = []
    for e0, e1, ls in iv:
        a = max([0.0] + [w["start"] for w in ws if w["start"] <= e0 - HANDLE_PRE])          # от начала слова
        b = min([T] + [w["end"] + .08 for w in ws if w["end"] >= e1 + HANDLE_POST])          # до конца слова
        if chunks and a - chunks[-1]["b"] < pause: chunks[-1]["b"] = max(chunks[-1]["b"], b); chunks[-1]["runs"].append((e0, e1, ls))
        else: chunks.append(dict(a=a, b=b, runs=[(e0, e1, ls)]))
    parts, cuts, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
    for ci_, c in enumerate(chunks):
        seg = v[int(c["a"] * SR):int(c["b"] * SR)].copy(); f = int(.02 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        c["file_a"] = t
        for e0, e1, r in c["runs"]:
            cuts.append(dict(seg=len(cuts) + 1, chunk=ci_ + 1, lines=sorted(set(r)), ep_t0=round(e0, 3), ep_t1=round(e1, 3),
                             file_t0=round(t + e0 - c["a"], 3), file_t1=round(t + e1 - c["a"], 3),
                             text=" ".join(w["word"] for w in ws if e0 - 0.05 <= w["start"] < e1)))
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
          f"Ролик ≈ {mmss(total)}, ведущий в кадре ≈ {mmss(hsum)} ({len(cuts)} выходов). Файл для HeyGen — {mmss(len(host) / SR)} "
          f"(только куски, где ведущий в кадре, + разгоны для губ; карточки/графики внутри реплик ведущего в HeyGen не идут): "
          f"{len(chunks)} кусков непрерывной речи, у каждого запас {HANDLE_PRE:g} с до и {HANDLE_POST:g} с после выхода ведущего "
          f"(запас в ролик не идёт), между кусками {float(ov.get('heygen_pause', PAUSE)):g} с тишины.", "",
          "| Время в ролике | Что в кадре | Файл HeyGen | Текст |", "|---|---|---|---|"]
    ci = {i: c for c in cuts for i in c["lines"]}
    for i, m in enumerate(mont):
        L = lines[i]; c = ci.get(i)
        hg = "; ".join(f"кусок {c['chunk']}: {mmss(c['file_t0'])}–{mmss(c['file_t1'])}" for c in cuts if c["lines"][0] == i)
        what = KIND[m["kind"]] + (f" — {m['note']}" if m["note"] else "")
        txt = L["text"] if len(L["text"]) < 70 else L["text"][:67] + "…"
        md.append(f"| {mmss(L['start'])} | {what} | {hg} | {txt} |")
    open(os.path.join(ep, "montage.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"ролик {mmss(total)}, ведущий {mmss(hsum)} в {len(cuts)} кусках, файл HeyGen {mmss(len(host) / SR)}")


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"))
