# Repository Guidelines

## Project Structure & Module Organization

- `bot/` — Aiogram entry point, routers, FSM, keyboards, middlewares.
- `core/` — runtime settings, logging, JSON i18n loader, shared helpers.
- `services/` — provider stubs (`travelpayouts.py`, `aviasales_flightdata.py`) and price cache facade.
- `domain/` — typed dataclasses (`SearchParams`, `Offer`, `Airport`).
- `db/` — SQLAlchemy models, repositories, session factory, Alembic migrations.
- `i18n/` — JSON locale payloads (`en.json`, `ru.json`).
- `jobs/` — APScheduler bootstrap for background workers.
- `tests/` — pytest suite (start with `test_smoke.py`).

## Build, Test, and Development Commands

- `pip install -e .[dev]` — install project (editable) with linters/tests.
- `python -m bot.main` — run the bot locally (requires `.env`).
- `alembic upgrade head` — apply migrations; use `alembic downgrade -1` to roll back.
- `pytest` — execute smoke tests; extend with async fixtures.
- `docker compose up bot` — run full stack (MySQL + bot) inside containers.

## Coding Style & Naming Conventions

- Python 3.11, type hints everywhere, 4-space indentation.
- Modules/files: `snake_case.py`; classes: `PascalCase`; async funcs: `snake_case` prefixed with verbs.
- Keep side-effects near edges (`bot/`, `services/`); keep domain logic pure.
- Format via `ruff`/`black` if adopted later; today rely on PEP 8 + mypy-friendly typing.

## Testing Guidelines

- Tests live in `tests/` mirroring package layout, named `test_*.py` or `*_test.py`.
- Use `pytest-asyncio` for async handlers/repositories; keep external calls mocked.
- Target ≥80% coverage on `services/` and `db/` layers before production launch.

## Commit & Pull Request Guidelines

- Follow Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`, `test:` …).
- Keep commits focused (one feature/change per commit) and reference issue IDs when available.
- PRs must include: purpose summary, testing notes, migration impact, and rollout/backout plan.

## Security & Configuration

- `.env` values (see `.env.example`): `BOT_TOKEN`, `DB_DSN`, `OPENAI_API_KEY`, `TP_API_TOKEN`, `TP_MARKER`, `AVS_API_TOKEN`, `CURRENCY`.
- Never commit secrets; prefer Docker secrets or systemd `EnvironmentFile` in production.
- Scrub logs for tokens; add structured logging redaction when wiring providers.

## Architecture Overview

- Message flow: Telegram update → `bot/handlers` → repositories/services → provider stubs.
- I18n is JSON-backed via `core.i18n.Translator`; user language saved in `db/models/user.py`.
- Background jobs run through `jobs/scheduler.py`; wire APScheduler once real alerts are ready.

- Always run Python commands through .venv:
  Windows: .venv\Scripts\python.exe
  Linux:   .venv/bin/python
- Never install packages globally.
