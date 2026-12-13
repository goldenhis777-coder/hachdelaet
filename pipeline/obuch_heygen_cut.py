"""Аудио для HeyGen: только куски, где ведущий в кадре, уже в скорости 1.1×. Между кусками 0,6 с тишины.
Пишет heygen/heygen_audio.wav + .mp3 и heygen/heygen_map.json (кусок → время в voice_final и в файле HeyGen)."""
import json, subprocess, sys, os
ep = sys.argv[1]; SP = 1.1; GAP = 0.6; PAD0, PAD1, MERGE = 0.15, 0.30, 1.2
r = json.load(open(f'{ep}/audio/result_final.json')); host = set(json.load(open(f'{ep}/host_lines.json'))['host_lines'])
W = r['words']; span = {}
for w in W:
    a, b = span.get(w['line'], (1e9, 0)); span[w['line']] = (min(a, w['start']), max(b, w['end']))
segs = []
for k in sorted(span):
    if k not in host: continue
    a, b = span[k][0] - PAD0, span[k][1] + PAD1
    if segs and a - segs[-1][1] < MERGE and segs[-1][3] == k - 1: segs[-1][1] = b; segs[-1][3] = k
    else: segs.append([a, b, k, k])
os.makedirs(f'{ep}/heygen', exist_ok=True)
fl, t, mp = [], 0.0, []
for i, (a, b, l0, l1) in enumerate(segs):
    a = max(0, a); d = (b - a) / SP
    fl.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,atempo={SP},afade=t=in:d=0.02,afade=t=out:st={max(0,d-0.03):.3f}:d=0.03,apad=pad_dur={GAP}[s{i}]")
    mp.append({"seg": i, "lines": [l0, l1], "voice_final": [round(a, 3), round(b, 3)], "heygen": [round(t, 3), round(t + d, 3)]}); t += d + GAP
fl.append(''.join(f'[s{i}]' for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1[o]")
open('/tmp/hg_filter.txt', 'w').write(';'.join(fl))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{ep}/audio/voice_final.wav', '-filter_complex_script', '/tmp/hg_filter.txt', '-map', '[o]', '-ar', '48000', '-ac', '1', f'{ep}/heygen/heygen_audio.wav'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{ep}/heygen/heygen_audio.wav', '-b:a', '256k', f'{ep}/heygen/heygen_audio.mp3'], check=True)
json.dump({"speed": SP, "gap": GAP, "segments": mp}, open(f'{ep}/heygen/heygen_map.json', 'w'), indent=1)
tot = sum(x['heygen'][1] - x['heygen'][0] for x in mp)
print(len(mp), 'кусков; речь', round(tot, 1), 'с; файл', round(t, 1), 'с; весь голос после 1.1×', round(r['duration_seconds'] / SP if r.get('duration_seconds') else W[-1]['end'] / SP, 1))
