# AoC LeaderBot: a Telegram bot that polls Advent of Code private leaderboards.
# No inbound ports; it only makes outbound calls to Telegram and adventofcode.com.

# --- Build stage: resolve the locked deps into a venv with uv -----------------
FROM python:3.13-slim AS build

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dependencies first so code changes don't bust the dependency layer.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY README.md ./
COPY aoc_bot/ aoc_bot/
RUN uv sync --frozen --no-dev

# --- Runtime stage: just Python, the venv and the code ------------------------
FROM python:3.13-slim

LABEL org.opencontainers.image.source="https://github.com/HarmlessHarm/AoC_LeaderBot" \
      org.opencontainers.image.description="Telegram bot that posts Advent of Code private leaderboard updates"

RUN useradd --create-home --uid 1000 bot

WORKDIR /app
COPY --from=build --chown=bot:bot /app /app

# data/ holds the SQLite DB and per-leaderboard state files: mount a volume here.
# Created as the bot user so a fresh named volume inherits the right ownership.
RUN mkdir -p data logs && chown bot:bot data logs

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

USER bot
VOLUME ["/app/data"]

CMD ["python", "-m", "aoc_bot.main"]
