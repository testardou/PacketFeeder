# Backend

Flask + flask-smorest REST API, Socket.IO, SQLAlchemy 2 on Postgres.
Being refactored domain by domain: `runs/` is the only fully layered module, copy its
structure. `pcaps/`, `mitre/` and `scenarios/` still hold logic in their routes (to migrate).

## Layout: one folder per domain
`backend/<domain>/` holds the domain's layers, one file each, only those it needs:
- `routes.py`: HTTP adapter. Parse input (schemas), call the service (or a single `core/`
  function when there is no service), map exceptions to HTTP codes, return the response.
  No logic, SQL or file I/O.
- `schemas.py`: marshmallow input/output schemas.
- `service.py`: use cases and business rules; owns the transaction (commit/rollback).
  No Flask (`request`, `abort`, `current_app`): explicit arguments in, domain exceptions out.
- `repository.py`: DB access for the domain's tables. Never commits, no business rules.
- `models.py`: SQLAlchemy models on `backend.db.Base`.
- `exceptions.py`: `<Domain>Error` base with a stable `code` and a client-safe `message`,
  one subclass per failure (see `runs/exceptions.py`).

## When a domain gets a service
Only when it needs one (YAGNI): no pass-through services. A service is due as soon as a
route would hold logic: business rules or checks, several steps to orchestrate, DB writes,
side effects (files, Socket.IO, background tasks), or a second caller (CLI, worker).
Pure, reusable logic goes to `core/` instead. Example without a service: `interfaces/`.
**Ask before creating a service**: propose the extraction, don't do it on the side.

## Dependency rule
routes → service → repository → models; routes or service → `core/`. Never upward.
- Never import another domain's repository or models: go through its service.
- A helper used by one domain lives in it; `backend/utils/` is for code shared by 2+ domains.

## Validation
- Path params: Werkzeug converters (`<int:index>`; plain `<name>` already rejects `/`).
  No `<path:...>` (nested MITRE dataset routes), no `location="path"` schemas.
- Query/body: smorest schemas via `@bp.arguments(..., location="query"|"json"|"form")`.
- Semantic checks (file exists, index in bounds, path traversal, not found): in the service,
  raised as domain exceptions.

## Errors and logging
- Internal details (paths, Scapy messages) go to logs, never to the client.
- Services log with `logging.getLogger(__name__)`, not `current_app.logger`:
  they also run outside a request (background task, future Celery worker).

## Database
- Plain SQLAlchemy 2, no Flask-SQLAlchemy, so a worker can use it without the app.
  Session factory: `app.extensions["db_session_factory"]` (`backend/db.py`).
- Alembic lives in `backend/migrations/`, run from the repo root. Autogenerate misses
  CHECK constraint changes: read and fix the generated revision before upgrading.

## Legacy: don't extend
`routes/replay_*.py`, `schemas/`, `replay/setup_request.py` and `request.form.get` in routes
are being replaced by `runs/`. New features go in a domain module; ask before changing legacy code.

## Golden master procedure (the rule is in the root CLAUDE.md)
- Capture before editing. Already edited: run the old code from
  `git worktree add --detach <scratchpad>/before HEAD`.
- Two servers on separate ports, each with its own copy of `UPLOAD_FOLDER`.
- Replay the exact URLs the frontend sends (missing trailing slash → 308 included),
  with an `Origin` header to compare CORS.
