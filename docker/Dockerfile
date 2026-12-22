FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .
# Configuration d'Alembic (les migrations elles-mêmes sont dans backend/migrations/)
COPY alembic.ini .
COPY backend/ ./backend/
COPY core/ ./core/

ENV PCAPS_ROOT=/app/pcaps
ENV MITRE_ROOT=/app/mitre

EXPOSE 5000

CMD ["gunicorn", "-w", "1", "--threads", "100", "-b", "0.0.0.0:5000", "server:app"]
