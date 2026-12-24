FROM python:3.13-slim

# uv binary from the official image, pinned to the version used locally
COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /bin/uv

WORKDIR /app

# Dependencies first: this layer is rebuilt only when the lock changes
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache

# The project's venv first on PATH: gunicorn (CMD) and alembic (migrate service) come from it
ENV PATH="/app/.venv/bin:$PATH"

# Configuration d'Alembic (les migrations elles-mêmes sont dans backend/migrations/)
COPY alembic.ini .
COPY backend/ ./backend/
COPY core/ ./core/

ENV PCAPS_ROOT=/app/pcaps
ENV MITRE_ROOT=/app/mitre

EXPOSE 5000

# Localhost only until the app has authentication: with network_mode: host, 0.0.0.0 would
# open the API, replays included, to the whole network.
# "backend.app:create_app()": gunicorn calls the factory itself
CMD ["gunicorn", "-w", "1", "--threads", "100", "-b", "127.0.0.1:5000", "backend.app:create_app()"]
