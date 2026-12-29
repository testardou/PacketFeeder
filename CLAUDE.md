# PacketFeeder

PCAP-based traffic replay platform for IDS/NDR testing: CLI + web GUI, traffic rewriting
(IP/MAC/ports/DNS), 4 replay modes, MITRE ATT&CK simulations, attack scenario builder.
Features, roadmap and the KVM/OVS lab are documented in README.md — don't duplicate them here.

## Repo map
- `core/` — pure Python/Scapy engine (read, rewrite, merge, replay), shared by CLI and backend.
  **Must never import Flask or `backend/`.** Reuse what's here before writing new logic.
- `backend/` — Flask + flask-smorest REST API, Socket.IO (`/realtime` namespace),
  SQLAlchemy 2 + Alembic on Postgres. Being refactored into per-domain modules;
  `backend/runs/` is the reference layout.
- `cli/` + `packetFeeder.py` — cmd2 CLI (interactive console, or `-x <command>`).
- `frontend/` — React 19, Vite, Tailwind 4, shadcn/ui, TanStack Query.
  Self-contained: `package.json`, `vite.config.ts` and `node_modules` are in `frontend/`.
- `pcaps/`, `mitre/` — data: uploaded PCAPs + technique datasets; tactic/technique JSON definitions.
- `lab/` — lab VM configs, not part of the app.
- `docker/`, `docker-compose.yml` — db + migrate + backend + frontend (host networking).

## Commands (Python from the repo root, through uv: `uv run python …`, env in `.venv`; npm from `frontend/`)
- Setup: `sh scripts/setup.sh` (`--cli-only` skips the frontend, `--no-caps` skips setcap); safe to rerun
- Python deps: `uv add <pkg>` (never `pip install`), locked in `uv.lock`; `uv sync --locked` installs them
- Backend: `uv run python -m backend` (port 5000). Swagger UI `/swagger-ui`, spec `/openapi.json`
- Frontend (from `frontend/`): `npm run dev` (port 3000) · `npm run build` · `npm run lint` ·
  `npm run format` (Prettier; `npm run format:check` only checks)
- Frontend API types (from `frontend/`): `npm run api` (needs backend on 5000) → `frontend/src/types/api-types.ts`
- Database: `docker compose up -d db` (Postgres on **5433**) · `uv run alembic upgrade head`
- CLI: `uv run python packetFeeder.py`
- Python lint and format: `uv run ruff check .` (`--fix` applies the safe fixes) ·
  `uv run ruff format .` (`--check` only checks)
- Type check: `uv run mypy` (config in `pyproject.toml`)
- Tests: `uv run pytest`. A guard in `tests/conftest.py` refuses the sockets that can send packets
  (`AF_PACKET`, raw IP), so no test can send; tests that really send come with #37
- Frontend tests (from `frontend/`): `npm test` (Vitest; `npm run test:watch` reruns on change).
  `src/test/networkGuard.ts` makes fetch, XMLHttpRequest and WebSocket throw, so no unit test
  uses the network
- End-to-end tests (from `frontend/`): `npm run test:e2e` (Playwright; downloads Chromium on first
  run). Needs the database (`docker compose up -d db`). Starts its own servers, never 5000/3000:
  backend on 5100 (`tests/e2e_backend.py`: database `packetfeeder_e2e`, PCAPs in
  `/tmp/packetfeeder-e2e`, no network capabilities), frontend on 3100. `e2e/fixtures.ts` aborts
  every POST to `/api/runs` and `/api/replay-*`: tests import `test` from `./fixtures`

## Backlog
Work is tracked in GitHub issues, one milestone per phase (`0 - Dev setup`, `1 - Core refactor`…),
and on the Project board https://github.com/users/testardou/projects/1.
- Before starting a task, read its issue: `gh issue list --milestone "0 - Dev setup"`,
  `gh issue view <n> --json title,body` (without `--json`, gh 2.46 fails on Projects classic).
- Work found along the way that isn't in the issue: propose a new issue instead of doing it on the side.

## Rules
- **Never send real packets without explicit approval**: no replay, no `core/replay/*`, no call to
  the `/replay*` routes, even for a quick test. Scapy injects on real network interfaces.
- Before starting a server, check whether 5000/3000 are already in use (the user often runs their own)
  and ask instead of probing or killing the process.
- Before a backend refactor, capture the affected API responses (golden master) and compare after.
  Use the browser only when frontend code changes.
- Changing a smorest schema changes the API contract: say so, and ask before running `npm run api`.
- Typing (mypy, gradual): a module joins the strict list in `pyproject.toml` once it is refactored
  and fully typed. No `Any`, written or hidden (`dict`/`list` without type arguments): use a precise
  type, or `object` for an unknown value. A case that really needs `Any`: ask first.
- A Stop hook (`.claude/hooks/check_changes.py`) formats the changed files when Claude stops, then
  runs ruff, mypy, ESLint and tsc; errors block until fixed. It sees every change in the working
  tree, the user's too: an error in a file you didn't change, tell the user instead of fixing it.
- Code, identifiers, comments and docstrings in English. Existing French comments: leave them
  unless you're already editing that code.
- Git workflow (branches, issues, PRs, Conventional Commits): follow CONTRIBUTING.md.
