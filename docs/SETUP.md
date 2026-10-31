# Настройка с нуля — пошагово (для Claude)

Цель: у владельца свой приватный GitHub-репозиторий с полным пайплайном — тема → факты → озвучка → видео 9:16 → обложка → описание → проверка → Telegram → публикация в Instagram / Facebook / Threads / YouTube Shorts → запланированная задача, которая делает это сама.

Ключи и токены НИКОГДА не попадают в файлы, коммиты, логи и чат — только в GitHub Secrets. Если владелец пришлёт ключ в чат — не используй его в файлах, попроси удалить сообщение и добавить ключ в секреты сам.

## 0. Что нужно от владельца (спроси одним сообщением, если чего-то нет)
1. Пустой приватный репозиторий на GitHub (owner/repo), подключённый к этой сессии с правом push.
2. Канал: название серии (для плашки «<СЕРИЯ> · №N»), ниша и тон, язык (по умолчанию русский), примеры уже вышедших тем (чтобы не повторять).
3. Аккаунты (каждый — свой, не чужой):
   - **ElevenLabs** (elevenlabs.io) — платный тариф (Starter и выше), API-ключ (Developers → API Keys; права: Text to Speech, Voices read/write) → секрет `ELEVENLABS_API_KEY`. Голос по умолчанию — «Artem», можно выбрать другой (`voice_id` в `config/voice.json`).
   - **Telegram-бот** через @BotFather → токен в секрет `TELEGRAM_BOT_TOKEN`. Владелец должен написать боту /start; свой chat id он узнаёт у @userinfobot → в `config/telegram.json`.
   - **Upload-Post** (upload-post.com) — подключить в кабинете Instagram (профессиональный аккаунт), Facebook (именно СТРАНИЦУ, не личный профиль — иначе публикация в Facebook не пройдёт), Threads, YouTube → API-ключ в секрет `UPLOAD_POST_API_KEY`. На бесплатном тарифе мало загрузок в месяц — предупреди владельца.
   Секреты добавляются так: репозиторий → Settings → Secrets and variables → Actions → New repository secret.

## 1. Залить стартовый набор
- Распакуй архив в корень репозитория (структура: `pipeline/`, `.github/workflows/`, `config/`, `docs/`, `episodes/`, `CLAUDE.md`, `README.md`), закоммить и запушь в `main`.
- Создай `docs/channel.md`: название серии, ниша, тон, аудитория, язык, запрещённые/уже сделанные темы, хэштеги серии. В `docs/format.md` и примерах замени «Истории денег» на название серии там, где это про формат (примеры можно оставить как есть — это образцы кода).
- Создай `docs/backlog.md` — 10 кандидатов тем в нише владельца (каждая: заголовок, хук с цифрами, ключевые факты, 2 ссылки; факты проверь поиском).
- `config/telegram.json` → `{"chat_ids": [<chat id владельца>]}`.

## 2. Проверить окружение (локально в сессии)
- `python3 -c "import numpy, PIL"`; `ffmpeg -version`; шрифты Inter и FreeSerif (см. `docs/format.md`). Чего нет — доставь.
- `python3 pipeline/tighten.py episodes/example_barings` и предпросмотр `FRAMES=/tmp/ex FRAME_RANGE=0:2300:60 python3 episodes/example_barings/render.py x.mp4` — посмотри кадры. Это проверка, что движок работает.

## 3. Проверить интеграции (после того как владелец добавил секреты)
- **Upload-Post**: `gh api -X POST repos/<owner>/<repo>/actions/workflows/publish.yml/dispatches -f ref=main -F 'inputs[check]=true'` → дождись запуска → аннотации (`gh api repos/<owner>/<repo>/check-runs/<job_id>/annotations`) покажут профиль и подключённые площадки; отчёт придёт и в Telegram. Если площадки не подключены или Facebook — не страница, скажи владельцу, что исправить.
- **Telegram**: `python3 pipeline/deliver.py --title "Тест доставки" --slug test --note "Пайплайн подключён"` → `gh run list --workflow telegram.yml -L 3`.
- **Озвучка**: проверится на первом выпуске (шаг 4). Первый запуск добавит библиотечный голос в аккаунт ElevenLabs (если его там нет).
- Логи GitHub Actions из облачной сессии могут быть недоступны — читай аннотации запусков (скрипты пишут итоги в `::notice::`).

## 4. Первый выпуск вручную (полный цикл, всё по `docs/format.md`)
1. Тема из `docs/backlog.md` → факты по 2+ источникам → запись в `episodes/registry.json` (status "in_progress").
2. `episodes/story01/voiceover.txt` → commit + push → workflow `tts` → `git pull` → `tighten.py`.
3. `episodes/story01/render.py` по образцу примеров (CHANNEL_NO=1) → предпросмотр → исправления → полный рендер в фоне.
4. `cover.py` и `description.md` по образцам.
5. Проверка (раздел «Проверка» в `docs/format.md`).
6. Telegram (`deliver.py`) → показать владельцу → по его согласию публикация (`publish.py --dry-run`, затем без него) → реестр.

## 5. Автоматизация
После удачного первого выпуска и согласия владельца создай запланированную задачу (инструмент create_trigger; частоту выбирает владелец — учти лимиты подписки Claude и тарифа Upload-Post; 1–2 ролика в день обычно разумно). Промт задачи — полный и самостоятельный, по шаблону ниже (подставь owner/repo и название серии).

```
Ты делаешь ОДИН новый выпуск «<СЕРИЯ>» — полностью: тема → факты → озвучка → видео → превью → описание → проверка → Telegram → публикация в соцсети. Работаешь без человека: решения принимай сам и кратко отмечай в итоге. Язык — <ЯЗЫК>.
0. Репозиторий <owner>/<repo>: если его нет в /home/claude/<repo> — подключи (add_repo, access push), склонируй, register_repo_root; git pull --rebase. Прочитай CLAUDE.md, docs/format.md, docs/channel.md, docs/backlog.md, episodes/registry.json. Новый выпуск: folder = следующий storyNN, channel_no = max+1; запись "in_progress" старше 4 ч пометь "failed". Сразу после выбора темы добавь свою запись (status "in_progress", started) и запушь.
1. Тема: 3–4 веб-поиска (годовщины ближайших 7 дней, свежие истории) или лучшая невычеркнутая из backlog (вычеркни её). Не повторять темы реестра и не брать подряд однотипные. Каждую цифру/дату/цитату — по 2 источникам.
2. Озвучка: voiceover.txt 175–190 слов по структуре из docs/format.md; push → workflow tts (при падении на «Commit results» — перезапусти через workflow_dispatch; 2 неудачи → шаг 9); git pull; tighten.py (60–76 с).
3. Видео: render.py по образцу episodes/example_barings/render.py (10–14 сцен по словам, EMPH, STAMPS, red_fn, звук). Реквизит — из luxprops (новый через _ss). Контент в y≈330–1150. Предпросмотр, контактные листы — посмотри глазами, исправь. Полный рендер в фоне в /home/claude/out.
4. cover.py и description.md строго по образцам.
5. Проверка из docs/format.md — обязательно; публиковать только проверенное.
6. Commit + push (без mp4/png).
7. Telegram: pipeline/deliver.py … ; проверь telegram.yml.
8. Публикация: pipeline/publish.py … --dry-run → проверь подписи → без --dry-run; дождись publish.yml, итоги в аннотациях. Один ролик — одна публикация, повторно не запускать. Реестр: status "ready", telegram, published (дата, площадки, ссылки).
9. Если не получилось: реестр "failed" с причиной + deliver.py --title "<СЕРИЯ> — выпуск не собрался" --note "<что и где>".
10. Итог (уйдёт уведомлением): №, тема, длительность, заголовок, Telegram, ссылки публикаций, проблемы. Секреты не выводить никогда.
```
