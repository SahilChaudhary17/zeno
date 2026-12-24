"""Dev launcher: `start-dev` (available after activating the venv)."""

import subprocess
import sys


def _run(*args: str) -> None:
    code = subprocess.call([sys.executable, "-m", *args])
    if code:
        raise SystemExit(code)


def main() -> None:
    _run("app.init_db")
    _run("alembic", "upgrade", "head")
    _run("uvicorn", "app.main:app", "--reload", "--port", "8000")


if __name__ == "__main__":
    main()
