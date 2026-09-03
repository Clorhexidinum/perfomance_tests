"""One-shot developer setup after ``git clone``.

Run ``uv run python scripts/bootstrap.py`` (``uv run`` already syncs the virtualenv). It is the
same as doing by hand::

    copy .env.example .env          # cp on Unix; skipped when .env exists
    mkdir reports
    uv run python scripts/generate_proto.py
    uv run pre-commit install
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def ensure_env_file() -> None:
    """Create ``.env`` from the example unless the developer already has one."""
    env_file = ROOT / ".env"
    if env_file.exists():
        print(".env already exists - left untouched (compare with .env.example for new variables)")
        return
    shutil.copyfile(ROOT / ".env.example", env_file)
    print("created .env from .env.example - point it at your targets")


def ensure_reports_dir() -> None:
    """Locust writes reports here; the directory is git-ignored except for a placeholder."""
    (ROOT / "reports").mkdir(exist_ok=True)


def generate_proto_stubs() -> None:
    """Regenerate ``proto/*_pb2*`` so local edits to ``.proto`` files are picked up."""
    subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_proto.py")], check=True, cwd=ROOT)


def install_pre_commit() -> None:
    """Install the git hook so ruff/ty run before every commit."""
    uv = shutil.which("uv")
    if uv is None:
        print("uv not found on PATH - skipping `pre-commit install`", file=sys.stderr)
        return
    subprocess.run([uv, "run", "pre-commit", "install"], check=True, cwd=ROOT)


def main() -> int:
    """Run all setup steps in order."""
    ensure_env_file()
    ensure_reports_dir()
    generate_proto_stubs()
    install_pre_commit()
    print(
        "\nDone. Try it:\n"
        "  uv run uvicorn mock_service.http_app:app --port 8000\n"
        "  uv run locust -f scenarios/http/smoke/scenario.py --config profiles/smoke.conf\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
