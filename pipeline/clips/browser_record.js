// Запись кусков видео со страницы (YouTube и любой сайт с <video>) во встроенном браузере владельца.
// Почему так: YouTube не даёт качать с GitHub Actions («Sign in to confirm you're not a bot»), а у владельца браузер
// пускает. Окно браузера обычно скрыто → кадры приходят ~10 к/с, поэтому видео пишем на скорости 0.25 (все кадры),
// звук — отдельно на 1×.
// ОДНО ПОДТВЕРЖДЕНИЕ НА РОЛИК (владелец 11.12: на каждый файл приложение спрашивало «скачать?» — 3 раза за пробу):
// куски копятся в IndexedDB страницы (переживают перезагрузку, свои у каждого сайта), в конце __bagDownload(name) отдаёт
// ВСЁ одним .tar в Загрузки владельца → device_stage_files → tar -xf → pipeline/clips/assemble.py <dir>/<id> <out>.
// Разрешение владельца на скачивание видео с YouTube и других источников без отдельных вопросов — 11.12.2026 (паспорт «Рынков»).
// Вставить в страницу через javascript_tool, затем: await __clipMem(t0, t1, "id") … await __bagDownload("<ep>_klipy.tar").
window.__db = () => new Promise((res, rej) => { const r = indexedDB.open('clipbag', 1);
  r.onupgradeneeded = () => r.result.createObjectStore('f'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
window.__put = async (name, blob) => { const db = await __db(); await new Promise((res, rej) => {
  const tx = db.transaction('f', 'readwrite'); tx.objectStore('f').put(blob, name); tx.oncomplete = res; tx.onerror = () => rej(tx.error); }); };
window.__all = async () => { const db = await __db(); return await new Promise((res, rej) => { const out = [];
  const c = db.transaction('f').objectStore('f').openCursor();
  c.onsuccess = () => { const cur = c.result; if (cur) { out.push([cur.key, cur.value]); cur.continue(); } else res(out); };
  c.onerror = () => rej(c.error); }); };
window.__clear = async () => { const db = await __db(); await new Promise(res => {
  const tx = db.transaction('f', 'readwrite'); tx.objectStore('f').clear(); tx.oncomplete = res; }); };
window.__recMem = async (t0, t1, rate, audio, name) => {
  const v = document.querySelector('video'); v.muted = true; v.pause(); v.playbackRate = rate;
  try { document.querySelector('#movie_player').setPlaybackQualityRange('hd1080', 'hd1080'); } catch (e) {}
  await new Promise(r => { let d = false; const f = () => { if (d) return; d = true; v.removeEventListener('seeked', f); r(); };
    v.addEventListener('seeked', f); v.currentTime = t0; setTimeout(f, 4000); });
  await new Promise(r => setTimeout(r, 400));
  const ms = v.captureStream(); const tr = audio ? ms.getAudioTracks() : ms.getVideoTracks();
  const mt = audio ? 'audio/webm;codecs=opus' : 'video/webm;codecs=vp9';
  const rec = new MediaRecorder(new MediaStream(tr), { mimeType: mt, videoBitsPerSecond: 8e6, audioBitsPerSecond: 192e3 });
  const ch = []; rec.ondataavailable = e => { if (e.data.size) ch.push(e.data); };
  // журнал кадров (12.12): wall-время от старта записи → mediaTime; assemble.py расставляет кадры по нему (подвисания браузера не дают лагов)
  const log = []; let done = false; const st0 = performance.now();
  const cb = (now, md) => { log.push([+(now - st0).toFixed(2), +md.mediaTime.toFixed(4), md.presentedFrames]); if (!done) v.requestVideoFrameCallback(cb); };
  rec.start(1000); if (!audio) v.requestVideoFrameCallback(cb);
  await v.play(); const st = performance.now();
  const lim = ((t1 - t0) / rate + 15) * 1000;                 // без жёсткого потолка 44 с: вызов асинхронный, ждать через опрос
  while (v.currentTime < t1 && performance.now() - st < lim) await new Promise(r => setTimeout(r, 50));
  done = true; v.pause(); rec.stop(); await new Promise(r => rec.onstop = r); v.playbackRate = 1;
  const b = new Blob(ch, { type: mt }); await __put(name, b);
  if (!audio) await __put(name.replace('.webm', '.json'), new Blob([JSON.stringify({ t0, t1, rate, log })], { type: 'application/json' }));
  return [name, b.size, log.length];
};
// ПРАВКА 12.12 (владелец: «с ютуба подлагивает… но чтоб времени занимало мало, как раньше»): пишем на 0.25× + журнал кадров
// (_v.json) → assemble.py ставит каждый кадр на его время в источнике (подвисания браузера не превращаются в рывки), затем
// judder.py; только если в куске остались замирания (браузер потерял кадры) — перезапись этого куска на 0.1×. Вызов — без await:
//   window.__last = null; __clipMem(t0, t1, id).then(r => window.__last = r)   … потом читать window.__last.
// После сборки — pipeline/clips/judder.py <mp4>: замирания > 70 мс источника = перезаписать.
window.CLIP_RATE = 0.25;   // быстро, как раньше; если judder.py найдёт замирания — перезаписать этот кусок с CLIP_RATE = 0.1
window.__clipMem = async (t0, t1, id) => [await __recMem(t0, t1, window.CLIP_RATE, false, id + '_v.webm'),
                                         await __recMem(t0, t1, 1, true, id + '_a.webm')];
window.__tar = async (files) => { const enc = new TextEncoder(); const parts = [];
  const oct = (n, len) => n.toString(8).padStart(len - 1, '0') + '\0';
  for (const [name, blob] of files) { const h = new Uint8Array(512);
    const w = (s, off) => { const b = enc.encode(s); h.set(b.subarray(0, Math.min(b.length, 512 - off)), off); };
    w(name.slice(0, 99), 0); w('0000644\0', 100); w('0000000\0', 108); w('0000000\0', 116); w(oct(blob.size, 12), 124);
    w(oct(Math.floor(Date.now() / 1000), 12), 136); w('        ', 148); w('0', 156); w('ustar\0', 257); w('00', 263);
    let sum = 0; for (const x of h) sum += x; w(sum.toString(8).padStart(6, '0') + '\0 ', 148);
    parts.push(h, blob); const pad = (512 - blob.size % 512) % 512; if (pad) parts.push(new Uint8Array(pad)); }
  parts.push(new Uint8Array(1024)); return new Blob(parts, { type: 'application/x-tar' }); };
window.__bagDownload = async (name) => { const files = await __all(); if (!files.length) return 'empty';
  const t = await __tar(files); const a = document.createElement('a'); a.href = URL.createObjectURL(t); a.download = name;
  document.body.appendChild(a); a.click(); await __clear(); return [name, files.map(f => f[0]), t.size]; };
