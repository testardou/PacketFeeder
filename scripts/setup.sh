#!/bin/sh
# One-command setup for a fresh clone: Python venv and dependencies, frontend dependencies,
# git blame config, and the network capabilities Scapy needs to send packets without root.
# Safe to run again: each step checks the current state and only does what is missing.
#
# Usage: sh scripts/setup.sh [--cli-only] [--no-caps]
#   --cli-only  skip the frontend dependencies (the CLI doesn't need them)
#   --no-caps   skip the network capabilities step (no sudo)

set -eu

UV_INSTALL_URL="https://docs.astral.sh/uv/getting-started/installation/"
VENV_PYTHON=".venv/bin/python"

# Every path below is relative to the repository root, whatever the current directory
cd "$(dirname "$0")/.."
REPO_ROOT=$(pwd -P)

with_frontend=true
with_caps=true

step() {
    printf '\n==> %s\n' "$1"
}

parse_args() {
    for arg in "$@"; do
        case "$arg" in
            --cli-only) with_frontend=false ;;
            --no-caps) with_caps=false ;;
            *)
                echo "Usage: sh scripts/setup.sh [--cli-only] [--no-caps]" >&2
                exit 1
                ;;
        esac
    done
}

# Prints the major.minor version of the given interpreter (e.g. "3.13"), nothing if it can't run
python_version() {
    "$1" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || true
}

check_prerequisites() {
    step "Prerequisites"

    if ! command -v uv >/dev/null 2>&1; then
        echo "uv is missing. Install it: $UV_INSTALL_URL" >&2
        exit 1
    fi

    if command -v python3.13 >/dev/null 2>&1; then
        PYTHON=python3.13
    elif [ "$(python_version python3)" = "3.13" ]; then
        PYTHON=python3
    else
        echo "Python 3.13 is missing: install it with your package manager." >&2
        exit 1
    fi

    echo "uv and Python 3.13 ($PYTHON) found."
}

setup_venv() {
    step "Python virtual environment"

    if [ -L "$VENV_PYTHON" ]; then
        echo "$VENV_PYTHON is a symlink (venv probably created by uv): recreating .venv."
        rm -rf .venv
    elif [ -e "$VENV_PYTHON" ] && [ "$(python_version "$VENV_PYTHON")" != "3.13" ]; then
        echo "$VENV_PYTHON is not Python 3.13: recreating .venv."
        rm -rf .venv
    fi

    if [ -e "$VENV_PYTHON" ]; then
        echo ".venv already has a copied Python 3.13: kept."
    else
        echo "Creating .venv..."
        # --copies: a real interpreter file that setcap can target (a symlink would lead to the
        #   system Python). --without-pip: uv is the only installer, nothing bypasses uv.lock.
        "$PYTHON" -m venv .venv --copies --without-pip
    fi

    uv sync --locked
}

install_node_dependencies() {
    step "Frontend dependencies"

    if [ "$with_frontend" = false ]; then
        echo "Skipped (--cli-only)."
        return
    fi

    if ! command -v npm >/dev/null 2>&1; then
        echo "npm not found: skipped (the CLI and the backend don't need it)."
        return
    fi

    # npm ci deletes and reinstalls node_modules: only run it when package-lock.json changed
    # since the last install (npm writes node_modules/.package-lock.json at each install)
    if [ ! -e node_modules/.package-lock.json ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
        npm ci
    else
        echo "Already up to date with package-lock.json."
    fi
}

configure_git() {
    step "Git"

    if ! git rev-parse --git-dir >/dev/null 2>&1; then
        echo "Not a git clone: skipped."
        return
    fi

    # Local git blame skips the formatting-only commits listed in this file
    git config blame.ignoreRevsFile .git-blame-ignore-revs
    echo "git blame ignores the commits listed in .git-blame-ignore-revs."
}

# getcap is often in /usr/sbin, outside a regular user's PATH
find_getcap() {
    for candidate in "$(command -v getcap 2>/dev/null || true)" /usr/sbin/getcap /sbin/getcap; do
        if [ -n "$candidate" ] && [ -x "$candidate" ]; then
            echo "$candidate"
            return
        fi
    done
}

has_caps() {
    caps=$("$GETCAP" "$VENV_PYTHON")
    echo "$caps" | grep -q cap_net_raw && echo "$caps" | grep -q cap_net_admin
}

set_capabilities() {
    step "Network capabilities"

    if [ "$with_caps" = false ]; then
        echo "Skipped (--no-caps): sending packets will need root."
        return
    fi

    GETCAP=$(find_getcap)
    if [ -z "$GETCAP" ]; then
        echo "getcap/setcap not found (Debian/Ubuntu package: libcap2-bin): skipped." >&2
        return
    fi

    # Only ever give capabilities to the project's own copied interpreter
    if [ -L "$VENV_PYTHON" ] || [ "$(readlink -f "$VENV_PYTHON")" != "$REPO_ROOT/$VENV_PYTHON" ]; then
        echo "Refusing: $VENV_PYTHON is not a real file inside .venv." >&2
        exit 1
    fi

    if has_caps; then
        echo "Already set on $VENV_PYTHON."
        return
    fi

    if [ ! -t 0 ]; then
        echo "Not run from a terminal, sudo can't ask for a password: skipped." >&2
        return
    fi

    cat <<EOF
Scapy needs CAP_NET_RAW and CAP_NET_ADMIN to send packets. Instead of running as root,
they can be given to the project's interpreter only:
    sudo setcap cap_net_raw,cap_net_admin=eip $VENV_PYTHON
Any script run by this interpreter can then open raw sockets; the system Python is not
touched. They are lost whenever .venv is recreated: run this setup again then.
EOF
    printf 'Set them now? [y/N] '
    read -r answer || answer=""
    case "$answer" in
        y | Y | yes) ;;
        *)
            echo "Skipped: sending packets will need root."
            return
            ;;
    esac

    sudo setcap cap_net_raw,cap_net_admin=eip "$VENV_PYTHON"
    if has_caps; then
        echo "Set on $VENV_PYTHON."
    else
        echo "setcap ran, but getcap doesn't show the capabilities on $VENV_PYTHON." >&2
        exit 1
    fi
}

print_next_steps() {
    if [ "$with_frontend" = false ]; then
        printf '\nSetup done. Run the CLI with: uv run python packetFeeder.py\n'
        return
    fi

    cat <<'EOF'

Setup done. Next steps:
  docker compose up -d db          # Postgres on 127.0.0.1:5433 (with sudo if you're not in the docker group)
  uv run alembic upgrade head      # create or update the database schema
  uv run python server.py          # backend on http://127.0.0.1:5000
  npm run dev                      # frontend on http://localhost:3000
  uv run python packetFeeder.py    # CLI
Don't run the server with sudo: the capabilities make it unnecessary, and the files it
creates (uploaded PCAPs, caches) would belong to root.
EOF
}

parse_args "$@"
check_prerequisites
setup_venv
install_node_dependencies
configure_git
set_capabilities
print_next_steps
