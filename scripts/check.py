"""Run the same Python quality gates on Windows, Linux, and CI."""

import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path


def main() -> None:
    checks = (
        ("ruff", "check", "scripts", "apps/api/tests", "apps/api/src/prospectflow"),
        ("ruff", "format", "--check", "scripts", "apps/api/tests", "apps/api/src/prospectflow"),
        ("mypy",),
        ("unittest", "discover", "-s", "apps/api/tests", "-v"),
        (
            "compileall",
            "-q",
            "server.py",
            "prospectflow",
            "apps/api/src",
            "scripts",
            "apps/api/tests",
        ),
    )
    for check in checks:
        command = [sys.executable, "-m", *check]
        print(f"+ {' '.join(command)}", flush=True)
        subprocess.run(command, check=True)
    root = Path(__file__).resolve().parents[1]
    lint_command = [
        sys.executable,
        "-c",
        "from importlinter.cli import lint_imports_command; lint_imports_command()",
        "--no-logo",
        "--no-cache",
        "--config",
        str(root / "pyproject.toml"),
    ]
    print("+ lint-imports", flush=True)
    subprocess.run(lint_command, cwd=root / "apps" / "api" / "src", check=True)
    dependency_check = (
        [sys.executable, "-m", "pip", "check"]
        if find_spec("pip") is not None
        else ["uv", "pip", "check", "--python", sys.executable]
    )
    print(f"+ {' '.join(dependency_check)}", flush=True)
    subprocess.run(dependency_check, check=True)


if __name__ == "__main__":
    main()
