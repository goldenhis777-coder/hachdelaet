# Notes for Claude sessions

Video pipeline for vertical Shorts/Reels: topic → facts → TTS voice (GitHub Actions) → render (Lux v2) → cover → description → QA → Telegram → publish via Upload-Post.
Read `docs/format.md` (format, engine, QA, delivery) and `docs/channel.md` (this channel's niche, tone, used topics) before making an episode.
First-time setup: `docs/SETUP.md`.

## Several channels — one passport each (don't mix them)
- Each channel has its own passport: `docs/channels/<channel>.md`. Ask (or infer from the chat name) which channel you are working on, read ONLY that passport, and don't carry rules between channels.
- «Мэд Инвестор» (long 16:9 YouTube, painted animation) → `docs/channels/mad.md`.
- «Бобр с Уолл-стрит» (long 16:9 YouTube, бобр + лесные звери) → `docs/channels/bobr.md`; риг и персонажи — `bobr/`.
- `docs/channel.md` is the older Shorts channel's file; a new channel gets a new `docs/channels/<name>.md`.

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
- `LUMEAN_API_KEY` — TTS (ElevenLabs via Lumean)
- `TELEGRAM_BOT_TOKEN` — delivery bot
- `UPLOAD_POST_API_KEY` — publishing
