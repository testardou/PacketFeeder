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
  `package.json` and `vite.config.ts` live at the **repo root**, not in `frontend/`.
- `pcaps/`, `mitre/` — data: uploaded PCAPs + technique datasets; tactic/technique JSON definitions.
- `lab/` — lab VM configs, not part of the app.
- `docker/`, `docker-compose.yml` — db + migrate + backend + frontend (host networking).

## Commands (from repo root; Python is `venv/bin/python`)
- Backend: `npm run server` (port 5000). Swagger UI `/swagger-ui`, spec `/openapi.json`
- Frontend: `npm run dev` (port 3000) · `npm run build` · `npm run lint`
- Frontend API types: `npm run api` (needs backend on 5000) → `frontend/src/types/api-types.ts`
- Database: `docker compose up -d db` (Postgres on **5433**) · `alembic upgrade head`
- CLI: `venv/bin/python packetFeeder.py`
- Tests: none yet (pytest planned)

## Rules
- **Never send real packets without explicit approval**: no replay, no `core/replay/*`, no call to
  the `/replay*` routes, even for a quick test. Scapy injects on real network interfaces.
- Before starting a server, check whether 5000/3000 are already in use (the user often runs their own)
  and ask instead of probing or killing the process.
- Before a backend refactor, capture the affected API responses (golden master) and compare after.
  Use the browser only when frontend code changes.
- Changing a smorest schema changes the API contract: say so, and ask before running `npm run api`.
- Code, identifiers, comments and docstrings in English. Existing French comments: leave them
  unless you're already editing that code.
- Git workflow (branches, issues, PRs, Conventional Commits): follow CONTRIBUTING.md.
  Never add a `Co-Authored-By` trailer to commits.
