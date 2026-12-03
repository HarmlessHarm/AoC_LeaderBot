# Advent of Code Telegram Bot

A Telegram bot that watches an Advent of Code private leaderboard and posts in the chat whenever it changes: new stars, rank changes and new members.

## Features

- **One leaderboard per chat**: add the bot to as many chats as you like, each with its own leaderboard
- **Command-based setup**: configure everything from Telegram, no restarts needed
- **Polls every 15 minutes**, in line with AoC's guidance for private leaderboard JSON
- **Only posts on changes**: new stars, rank changes, score updates, new members
- **Mentions**: members can link their Telegram account so they get tagged in updates
- **Admin control**: only chat administrators can set or remove the leaderboard
- **Cookie hygiene**: the bot deletes the `/set_leaderboard` message so your session cookie doesn't stay in the chat
- **Persistent**: configuration and leaderboard state survive restarts

## Deployment

In production the bot runs in Docker on the harmmanders.com VPS, deployed automatically by Watchtower on every push to `main`. See [DOCKER.md](DOCKER.md).

## Running locally

### Prerequisites

- Python 3.13 (the version the Docker image uses)
- [uv](https://github.com/astral-sh/uv)
- A Telegram bot token from [@BotFather](https://t.me/botfather) (send `/newbot`). Use a separate test bot locally: Telegram allows only one poller per token.

### Start the bot

```bash
uv sync
cp .env.example .env    # set TELEGRAM_BOT_TOKEN
uv run python -m aoc_bot.main
```

Or with Docker: `docker compose up --build`.

### Startup options

```bash
uv run python -m aoc_bot.main [--bot-token TOKEN] [--database PATH] [--log-file PATH]
```

- `--bot-token`: required unless `TELEGRAM_BOT_TOKEN` is set
- `--database`: SQLite file, default `data/bot_config.db`
- `--log-file`: default `logs/aoc_bot.log`

## Setting up a chat

1. Add the bot to your group.
2. Make the bot an **admin with the "Delete messages" right**, so it can delete the message that contains your session cookie.
3. As a chat admin, send:

```
/set_leaderboard <leaderboard_id> <session_cookie> [year]
```

For example `/set_leaderboard 123456 abc123def456`. The year defaults to the current one, and the `session=` prefix on the cookie is optional.

The bot deletes your message, tests the connection to AoC, starts monitoring and posts the current rankings. Running `/set_leaderboard` again replaces the chat's leaderboard (for example with a new cookie or a different leaderboard).

## Bot commands

### Everyone

- **`/start`**: welcome message
- **`/help`**: detailed help with examples
- **`/rankings`**: show the current rankings
- **`/status`**: show monitoring status and the next poll time
- **`/link_me <member_name>`**: link your Telegram account to your name on the leaderboard, so you're mentioned in updates (group chats only)
- **`/unlink_me`**: remove that link

### Chat administrators only

- **`/set_leaderboard <id> <cookie> [year]`**: set or replace this chat's leaderboard
- **`/remove_leaderboard`**: stop monitoring this chat's leaderboard

## Getting your AoC session cookie

1. Log into [adventofcode.com](https://adventofcode.com) in your browser
2. Open **Developer Tools** (F12)
3. Go to the **Application** tab (**Storage** in Firefox)
4. Under **Cookies**, click `adventofcode.com`
5. Copy the value of the cookie named `session`

**⚠️ Keep your session cookie secret.** Anyone with it can act as your AoC account. The account it belongs to must be a member of the private leaderboard.

## Example update

```
📊 Leaderboard Update

⭐ New Stars:
  ⭐ John Doe - Day 5 Part 1
  🌟 Jane Smith - Day 3 (Complete!)

📈 Rank Changes:
  Bob Johnson: #8 → #6 (↑2)
```

## Data and logs

Everything lives in `data/` (a Docker volume in production):

- `bot_config.db`: SQLite with each chat's leaderboard ID, session cookie, year, poll interval and enabled flag, plus the `/link_me` links
- `state_{chat_id}_{leaderboard_id}_{year}.json`: the last seen leaderboard, used to detect changes

Logs go to stdout and to `logs/aoc_bot.log` (rotated at 10 MB, 5 backups).

## Error handling

| Situation | Behavior |
|-----------|----------|
| Network error or AoC server error | Retries a few times, then tries again at the next poll |
| AoC rate limit (HTTP 429) | Backs off and retries |
| Invalid or expired session cookie | Posts in the chat and stops polling until you run `/set_leaderboard` again |
| Startup fails (bad token, Telegram unreachable) | Exits with code 1 so Docker restarts it |
| Restart | Resumes monitoring every enabled leaderboard from the database |

## Security considerations

1. **Admin-only setup**: only chat administrators can set or remove a leaderboard.
2. **Cookie message deleted**: the bot deletes `/set_leaderboard` messages that contain a cookie. It still shows briefly, and can appear in notification previews.
3. **Cookies at rest**: session cookies are stored in plain text in the SQLite database, so keep `data/` private.
4. **Bot token**: lives in `.env`, which is gitignored. Never commit it.

## Troubleshooting

### Bot doesn't respond to commands

1. Check the bot is in the chat and running (`docker compose logs aoc-bot` in production).
2. `/set_leaderboard` and `/remove_leaderboard` only work for chat admins.

### "I couldn't delete that message"

The bot isn't an admin with the "Delete messages" right. Delete the message yourself and give the bot that right.

### "Session cookie invalid"

Your cookie expired. Get a new one (see above) and run `/set_leaderboard` again.

### "Leaderboard not found"

Check the leaderboard ID, and that the account the cookie belongs to is a member of that private leaderboard.

## Development

```bash
uv sync --all-extras
uv run pytest
uv run black aoc_bot/
uv run flake8 aoc_bot/
uv run mypy aoc_bot/
```

## Project structure

```
aoc_bot/
├── main.py               # Entry point
├── config.py             # CLI and env configuration
├── database.py           # SQLite layer
├── command_handlers.py   # Telegram commands
├── polling_manager.py    # One polling task per chat's leaderboard
├── telegram_notifier.py  # Sending messages
├── state_manager.py      # Leaderboard state files
├── aoc_api.py            # AoC API client
├── change_detector.py    # Detecting changes between polls
└── message_formatter.py  # Formatting updates and rankings
tests/
Dockerfile, docker-compose.yml, DOCKER.md
```

---

Happy coding and good luck with Advent of Code! 🎄
