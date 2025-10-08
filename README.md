# Flight Bot Scaffold

This repository contains a minimal yet modular scaffold for a Telegram flight-search bot built with **Python 3.11**, **Aiogram 3**, and **MySQL 8**. All integrations with Travelpayouts and Aviasales are stubbed with clear TODO markers so real APIs can be wired in later.

## Project Layout

```
bot/        # command handlers, FSM, keyboards, middlewares
core/       # settings, logging, i18n helpers
services/   # external providers (stubs) and cache helpers
domain/     # typed dataclasses shared across layers
db/         # SQLAlchemy models, repositories, Alembic
i18n/       # JSON locale files (en/ru)
jobs/       # APScheduler setup for future background tasks
tests/      # pytest smoke tests
deploy/     # deployment artifacts (systemd unit, etc.)
```

## Local Development

1. Create a virtual environment targeting Python 3.11.
2. Install dependencies: `pip install -e .[dev]`.
3. Copy `.env.example` to `.env` and fill tokens/DSN. A local DSN example: `mysql+asyncmy://root:password@localhost:3306/flightbot`.
4. Run migrations: `alembic upgrade head` (requires DB accessible via `DB_DSN`).
5. Launch the bot: `python -m bot.main`.

## Docker Workflow

The stack ships with a ready-to-run compose file.

```bash
docker compose build
docker compose up -d db
docker compose run --rm bot alembic upgrade head
docker compose up bot
```

This brings up a MySQL 8 instance and the bot container with hot-reload disabled. Bind mounts expose source code for iterative development.

## Database Migrations

- Create revision: `alembic revision --autogenerate -m "describe change"`
- Apply latest: `alembic upgrade head`
- Downgrade: `alembic downgrade -1`

Metadata lives in `db/models`; Alembic scripts in `db/alembic`. The configuration reads database credentials from `.env`.

## Testing

Execute the smoke suite with `pytest`. Extend tests under `tests/` and prefer asynchronous fixtures (`pytest-asyncio`) for handler or repository coverage.

## Deployment Notes

`deploy/flight-bot.service` shows how to run the bot via systemd after packaging. Provide environment variables via a dedicated file or secret manager before enabling the service.
