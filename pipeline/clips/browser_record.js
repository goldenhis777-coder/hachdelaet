// Запись куска видео со страницы (YouTube и любой сайт с <video>) во встроенном браузере владельца.
// Почему так: YouTube не даёт качать с GitHub Actions («Sign in to confirm you're not a bot»), а у владельца браузер
// пускает. Окно браузера обычно скрыто → кадры приходят ~10 к/с, поэтому видео пишем на скорости 0.25 (все кадры),
// звук — отдельно на 1×. Файлы скачиваются в Загрузки владельца, оттуда device_stage_files → pipeline/clips/assemble.py.
// Разрешение владельца на скачивание видео с YouTube и других источников без отдельных вопросов — дано 11.12.2026
// (паспорт «Рынков»). Вставить в страницу через javascript_tool, потом: await __clip(t0, t1, "ep_id").
window.__recSeg = async (t0, t1, rate, audio, name) => {
  const v = document.querySelector('video'); v.muted = true; v.pause(); v.playbackRate = rate;
  try { document.querySelector('#movie_player').setPlaybackQualityRange('hd1080', 'hd1080'); } catch (e) {}
  await new Promise(r => { let d = false; const f = () => { if (d) return; d = true; v.removeEventListener('seeked', f); r(); };
    v.addEventListener('seeked', f); v.currentTime = t0; setTimeout(f, 4000); });
  await new Promise(r => setTimeout(r, 400));
  const ms = v.captureStream();
  const tr = audio ? ms.getAudioTracks() : ms.getVideoTracks();
  const mt = audio ? 'audio/webm;codecs=opus' : 'video/webm;codecs=vp9';
  const rec = new MediaRecorder(new MediaStream(tr), { mimeType: mt, videoBitsPerSecond: 16e6, audioBitsPerSecond: 192e3 });
  const ch = []; rec.ondataavailable = e => { if (e.data.size) ch.push(e.data); }; rec.start(1000);
  await v.play(); const st = performance.now();
  while (v.currentTime < t1 && performance.now() - st < 44000) await new Promise(r => setTimeout(r, 50));
  v.pause(); rec.stop(); await new Promise(r => rec.onstop = r); v.playbackRate = 1;
  const b = new Blob(ch, { type: mt }); const a = document.createElement('a');
  a.href = URL.createObjectURL(b); a.download = name; document.body.appendChild(a); a.click();
  return [name, b.size, v.videoWidth + 'x' + v.videoHeight];
};
// Кусок до ~10 с за один вызов (0.25× → 40 с; javascript_tool ждёт до 45 с). Длиннее — несколько кусков подряд.
window.__clip = async (t0, t1, id) => [await window.__recSeg(t0, t1, 0.25, false, id + '_v.webm'),
                                      await window.__recSeg(t0, t1, 1, true, id + '_a.webm')];
