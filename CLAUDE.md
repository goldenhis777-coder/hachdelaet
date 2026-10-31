# Notes for Claude sessions

Video pipeline for vertical Shorts/Reels: topic → facts → TTS voice (GitHub Actions) → render (Lux v2) → cover → description → QA → Telegram → publish via Upload-Post.
Read `docs/format.md` (format, engine, QA, delivery) and `docs/channel.md` (this channel's niche, tone, used topics) before making an episode.
First-time setup: `docs/SETUP.md`.

## Deliver every finished video to Telegram (required)

    python3 pipeline/deliver.py --title "<series> №N — <topic>" --slug <slug> \
        --video <final.mp4> --cover <cover.jpg> [--cover <grid_preview.jpg>] --desc <description.md>

- Pushes a temporary branch `outbox/<slug>-<time>`; `.github/workflows/telegram.yml` sends it to the chats in `config/telegram.json` and deletes the branch.
- Check: `gh run list --workflow telegram.yml -L 3`. A short text: `--note "..."`. Videos over 48 MB are re-encoded automatically.

## Publish every finished, checked video via Upload-Post (Instagram, Facebook, Threads, YouTube Shorts)

    python3 pipeline/publish.py --title "<series> №N — <topic>" --slug <slug> \
        --video <final.mp4> --cover <cover.jpg> --desc <description.md> [--dry-run]

- Builds per-platform captions from description.md, pushes `publish/<slug>-<time>`; `.github/workflows/publish.yml` uploads, waits for the result,
  reports links to Telegram and as run annotations, deletes the branch. Key check without posting: run the workflow manually (check = true).
- Publishing is public and immediate: only finished, checked videos, and never the same video twice.

## Secrets (GitHub → Settings → Secrets and variables → Actions) — never in files, commits, logs or chat
- `ELEVENLABS_API_KEY` — TTS (ElevenLabs API directly, `pipeline/tts.py`)
- `TELEGRAM_BOT_TOKEN` — delivery bot
- `UPLOAD_POST_API_KEY` — publishing
