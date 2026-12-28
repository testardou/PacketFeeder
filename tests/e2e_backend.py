"""Start the backend for the end-to-end tests (frontend/playwright.config.ts runs it).

Each run starts from scratch, away from the developer's data: its own database, PCAP folder
and port.

Playwright starts it through `setpriv --no-new-privs`: the kernel then ignores the network
capabilities set on .venv/bin/python by scripts/setup.sh, so the backend under test can't open
a raw socket, and no replay can send packets. refuse_network_capabilities() stops the run if
that protection is ever missing.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, make_url, text

from backend.app import create_app
from backend.config import PROJECT_ROOT, load_config

# Bit numbers from linux/capability.h: the capabilities that open raw sockets
NETWORK_CAPABILITIES = {"CAP_NET_ADMIN": 12, "CAP_NET_RAW": 13}

# The developer's own database (packetfeeder) is never touched: only this one is dropped
E2E_DATABASE = "packetfeeder_e2e"

# Emptied at each start, kept after the run (like the database) to look at what a test left
PCAPS_ROOT = Path(tempfile.gettempdir()) / "packetfeeder-e2e"


def effective_capabilities() -> int:
    """The capabilities this process can use right now, as a bit mask (CapEff in /proc)."""
    for line in Path("/proc/self/status").read_text().splitlines():
        name, _, value = line.partition(":")
        if name == "CapEff":
            return int(value, 16)
    raise RuntimeError("no CapEff line in /proc/self/status")


def refuse_network_capabilities() -> None:
    """Stop here if this process could open a raw socket."""
    effective = effective_capabilities()
    held = [name for name, bit in NETWORK_CAPABILITIES.items() if effective & (1 << bit)]
    if held:
        sys.exit(
            f"The end-to-end backend holds {', '.join(held)}: it could send packets. "
            "Start it through `setpriv --no-new-privs` (frontend/playwright.config.ts), "
            "never as root."
        )


def recreate_database(database_url: str) -> str:
    """Drop and recreate the end-to-end database on the server of database_url; return its URL."""
    url = make_url(database_url)
    # Connected to "postgres", the server's maintenance database: a database can't drop itself.
    # AUTOCOMMIT: Postgres refuses CREATE and DROP DATABASE inside a transaction
    engine = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        # FORCE: closes the connections a previous run may have left open
        connection.execute(text(f'DROP DATABASE IF EXISTS "{E2E_DATABASE}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{E2E_DATABASE}"'))
    engine.dispose()
    return url.set(database=E2E_DATABASE).render_as_string(hide_password=False)


def reset_pcaps_root() -> None:
    """Empty the end-to-end PCAP folder: a run never sees the files of the previous one."""
    if PCAPS_ROOT.exists():
        shutil.rmtree(PCAPS_ROOT)
    PCAPS_ROOT.mkdir()


def main() -> None:
    refuse_network_capabilities()
    # Given by frontend/playwright.config.ts
    port = int(sys.argv[1])
    # Read by load_config(): in create_app() below and in Alembic's env.py
    os.environ["DATABASE_URL"] = recreate_database(load_config()["DATABASE_URL"])
    reset_pcaps_root()
    os.environ["PCAPS_ROOT"] = str(PCAPS_ROOT)
    # A separate process, like the migrate service in docker-compose.yml: Alembic's logging setup
    # (fileConfig in env.py) would otherwise turn off the loggers the backend has already created
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=PROJECT_ROOT, check=True
    )
    create_app().run(host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()
