# Running the Bot with Docker

## How it's deployed

The bot runs on the harmmanders.com VPS as the `aoc-bot` service in that
repo's `compose.yaml`, alongside the rest of the stack:

1. Push to `main` here → GitHub Actions (`.github/workflows/docker.yml`) builds
   the image and pushes `ghcr.io/harmlessharm/aoc-leaderbot:latest` (plus a
   `:<sha>` tag).
2. Watchtower on the VPS polls GHCR, sees the new `:latest` and pulls/restarts
   the `aoc-bot` container. No SSH step.

The bot only makes outbound calls (Telegram long-polling and
adventofcode.com), so it needs no ports and no Caddy route.

### First-time setup on the VPS

```bash
cd ~/harmmanders.com
echo "AOC_BOT_TELEGRAM_TOKEN=123456:ABC..." >> .env
docker compose pull aoc-bot
docker compose up -d aoc-bot
docker compose logs -f aoc-bot
```

Then in Telegram, run `/set_leaderboard <id> <session_cookie> [year]` in each
chat that should receive updates.

## Data

`/app/data` holds the SQLite config DB (`bot_config.db`) and the per-leaderboard
state files. It's a named volume (`aoc_bot_data`), so it survives container
recreation and Watchtower updates.

Back up / restore:

```bash
# backup
docker compose cp aoc-bot:/app/data ./aoc-bot-backup

# restore an old data dir (e.g. from the pre-reinstall server)
docker compose stop aoc-bot
docker compose cp ./old-data/. aoc-bot:/app/data/
docker compose run --rm --user root --entrypoint chown aoc-bot -R bot:bot /app/data
docker compose start aoc-bot
```

Logs go to stdout (`docker compose logs aoc-bot`); the in-container log file
under `/app/logs` is not persisted.

## Running locally

```bash
cp .env.example .env      # set TELEGRAM_BOT_TOKEN
docker compose up --build
```

Use a separate test bot token locally: Telegram only allows one poller per
token, so running the production token in two places makes both of them flaky.

## Image notes

- Python 3.13 slim, deps installed from `uv.lock` with `uv sync --frozen`.
- Runs as non-root user `bot` (uid 1000).
- If startup fails (bad token, Telegram unreachable) the process exits with
  code 1, so `restart: unless-stopped` retries it with Docker's backoff.
