"""Claude Code Stop hook: format the changed files, then check them.

Formatting is silent. Check errors block the stop (exit code 2) and go back to Claude.
When Claude is already fixing them (stop_hook_active), the errors are shown to the user
instead, so the hook can't loop. It never runs the tests or the app.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VENV_BIN = ROOT / ".venv" / "bin"
FRONTEND = ROOT / "frontend"
NODE_BIN = FRONTEND / "node_modules" / ".bin"

PRETTIER_SUFFIXES = (".ts", ".tsx", ".css", ".html")
TYPESCRIPT_SUFFIXES = (".ts", ".tsx")
MAX_LINES_PER_TOOL = 60


def run(command: list[str], cwd: Path) -> tuple[bool, str]:
    """Run a command, return whether it succeeded and its output."""
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def git_paths(*args: str) -> list[str]:
    output = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [path for path in output.split("\0") if path]


def changed_files() -> list[str]:
    """Tracked files that differ from HEAD (deleted ones left out), plus new untracked ones."""
    tracked = git_paths("diff", "--name-only", "-z", "--diff-filter=d", "HEAD")
    untracked = git_paths("ls-files", "--others", "--exclude-standard", "-z")
    return sorted(set(tracked + untracked))


def check_python(files: list[str], problems: list[str], notes: list[str]) -> None:
    if not files:
        return
    ruff, mypy = str(VENV_BIN / "ruff"), str(VENV_BIN / "mypy")
    if not (Path(ruff).exists() and Path(mypy).exists()):
        notes.append("Python checks skipped: ruff or mypy missing, run sh scripts/setup.sh")
        return

    # Formatting and safe fixes: silent
    run([ruff, "format", "--quiet", *files], ROOT)
    run([ruff, "check", "--fix", "--quiet", *files], ROOT)

    ok, output = run([ruff, "check", "--output-format", "concise", *files], ROOT)
    if not ok:
        problems.append(report("ruff check", output))
    # Whole project: a change can break a file that wasn't touched
    ok, output = run([mypy], ROOT)
    if not ok:
        # The note about unchecked untyped functions is not an error: leave it out
        lines = output.splitlines()
        errors = [line for line in lines if not line.endswith("[annotation-unchecked]")]
        problems.append(report("mypy", "\n".join(errors)))


def check_frontend(files: list[str], problems: list[str], notes: list[str]) -> None:
    # Paths relative to frontend/, where the tools and their configs live
    prefix = "frontend/"
    frontend_files = [
        path.removeprefix(prefix)
        for path in files
        if path.startswith(prefix) and path.endswith(PRETTIER_SUFFIXES)
    ]
    if not frontend_files:
        return
    if not NODE_BIN.is_dir():
        notes.append("Frontend checks skipped: no frontend/node_modules, run sh scripts/setup.sh")
        return

    # Formatting: silent (files listed in .prettierignore are skipped)
    run([str(NODE_BIN / "prettier"), "--write", "--log-level", "silent", *frontend_files], FRONTEND)

    typescript_files = [path for path in frontend_files if path.endswith(TYPESCRIPT_SUFFIXES)]
    if not typescript_files:
        return
    ok, output = run([str(NODE_BIN / "eslint"), "--no-warn-ignored", *typescript_files], FRONTEND)
    if not ok:
        problems.append(report("eslint", output))
    # Whole frontend: a change can break a file that wasn't touched
    ok, output = run([str(NODE_BIN / "tsc"), "-b"], FRONTEND)
    if not ok:
        problems.append(report("tsc", output))


def report(tool: str, output: str) -> str:
    lines = output.splitlines()
    shown = lines[:MAX_LINES_PER_TOOL]
    if len(lines) > MAX_LINES_PER_TOOL:
        shown.append(f"... {len(lines) - MAX_LINES_PER_TOOL} more lines")
    return "\n".join([f"== {tool}", *shown])


def main() -> int:
    raw_payload = sys.stdin.read()
    payload = json.loads(raw_payload) if raw_payload.strip() else {}
    already_fixing = bool(payload.get("stop_hook_active"))

    files = changed_files()
    problems: list[str] = []
    notes: list[str] = []
    check_python([path for path in files if path.endswith(".py")], problems, notes)
    check_frontend(files, problems, notes)

    if not problems:
        if notes:
            print(json.dumps({"systemMessage": " ".join(notes)}))
        return 0

    message = "Checks failed on the changed files:\n\n" + "\n\n".join(problems)
    if already_fixing:
        # Second stop in a row: report to the user instead of blocking again
        print(json.dumps({"systemMessage": message}))
        return 0
    print(message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
