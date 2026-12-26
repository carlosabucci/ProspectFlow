"""Run the same Python quality gates on Windows, Linux, and CI."""

import subprocess
import sys


def main() -> None:
    checks = (
        ("ruff", "check", "scripts", "tests", "core/proposal.py"),
        ("ruff", "format", "--check", "scripts", "tests", "core/proposal.py"),
        ("mypy",),
        ("unittest", "discover", "-v"),
        ("compileall", "-q", "server.py", "core", "scripts", "tests"),
        ("pip", "check"),
    )
    for check in checks:
        command = [sys.executable, "-m", *check]
        print(f"+ {' '.join(command)}", flush=True)
        subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
