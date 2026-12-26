"""Run the same Python quality gates on Windows, Linux, and CI."""

import subprocess
import sys
from importlib.util import find_spec


def main() -> None:
    checks = (
        ("ruff", "check", "scripts", "tests", "prospectflow"),
        ("ruff", "format", "--check", "scripts", "tests", "prospectflow"),
        ("mypy",),
        ("unittest", "discover", "-v"),
        ("compileall", "-q", "server.py", "core", "scripts", "tests", "prospectflow"),
    )
    for check in checks:
        command = [sys.executable, "-m", *check]
        print(f"+ {' '.join(command)}", flush=True)
        subprocess.run(command, check=True)
    dependency_check = (
        [sys.executable, "-m", "pip", "check"]
        if find_spec("pip") is not None
        else ["uv", "pip", "check", "--python", sys.executable]
    )
    print(f"+ {' '.join(dependency_check)}", flush=True)
    subprocess.run(dependency_check, check=True)


if __name__ == "__main__":
    main()
