# Shorts-пайплайн: истории про деньги (стартовый набор)

Автоматический конвейер вертикальных роликов 60–76 с: Claude сам выбирает тему, проверяет факты, пишет сценарий, озвучивает (напрямую через ElevenLabs API), собирает видео с субтитрами в стиле CapCut Pro, рисует обложку, пишет описание, проверяет результат, присылает всё в Telegram и публикует в Instagram Reels, Facebook Reels, Threads и YouTube Shorts.

## Что понадобится
- GitHub-аккаунт и пустой приватный репозиторий.
- Claude с доступом к GitHub (Claude Code в вебе / приложении) — он всё настроит по `docs/SETUP.md`.
- ElevenLabs (elevenlabs.io) — API-ключ для озвучки (нужен платный тариф: ролик ≈1 300 символов; библиотечные голоса по API на бесплатном тарифе недоступны).
- Telegram-бот (@BotFather) — сюда приходят готовые ролики и отчёты.
- Upload-Post (upload-post.com) — подключённые Instagram (профессиональный аккаунт), Facebook (СТРАНИЦА, не личный профиль), Threads, YouTube; бесплатный тариф ограничен по числу загрузок.

## Как устроено
- `pipeline/` — движок видео (`lux.py`, `luxprops.py`, `noir.py`, `episode.py`), озвучка (`tts.py`, `tighten.py`), доставка (`deliver.py`, `telegram_send.py`), публикация (`publish.py`, `upload_post_send.py`).
- `.github/workflows/` — `tts` (озвучка), `telegram` (доставка), `publish` (публикация). Ключи — только в GitHub Secrets.
- `episodes/example_*` — два готовых образца с озвучкой; `episodes/registry.json` — реестр выпусков.
- `docs/format.md` — формат и движок; `docs/SETUP.md` — пошаговая настройка; `CLAUDE.md` — правила для Claude.
