"""Build and run the local Flask API and React UI together in an explicit mode."""

import argparse
import shutil
import subprocess
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("real", "demo"))
    args = parser.parse_args()
    pnpm = shutil.which("pnpm")
    if pnpm is None:
        parser.error("Install the workspace version of pnpm before developing the React bundle.")
    checkout = Path(__file__).resolve().parent.parent
    subprocess.run([pnpm, "web:bundle"], cwd=checkout, check=True)
    if args.mode == "demo":
        from prospectflow.cli import demo

        demo()
    else:
        from prospectflow.app import run
        from prospectflow.interfaces.cli.options import parse_runtime_options

        run(parse_runtime_options(["--no-browser"]))


if __name__ == "__main__":
    main()
