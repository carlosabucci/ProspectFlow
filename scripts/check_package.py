"""Build a wheel, install it outside the checkout, and verify local HTTP behavior."""

import json
import os
import socket
import subprocess
import sys
import time
import venv
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile


def _port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


@contextmanager
def _local_process(command: list[str], folder: Path, port: int) -> Iterator[str]:
    origin = f"http://127.0.0.1:{port}"
    env = {**os.environ, "PROSPECTFLOW_HOME": str(folder / "workspace")}
    env.pop("PYTHONPATH", None)
    with (folder / "service.log").open("w+", encoding="utf-8") as log:
        with subprocess.Popen(
            command, cwd=folder, env=env, stdout=log, stderr=subprocess.STDOUT
        ) as proc:
            try:
                for _ in range(60):
                    if proc.poll() is not None:
                        break
                    try:
                        with urlopen(origin, timeout=0.5) as response:
                            assert response.status == 200
                    except URLError:
                        time.sleep(0.25)
                        continue
                    yield origin
                    return
                log.seek(0)
                raise RuntimeError(f"Local packaged app did not start: {log.read()}")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=10)


def _assert_wheel_contents(wheel: Path) -> None:
    with ZipFile(wheel) as archive:
        filenames = set(archive.namelist())
    assert "prospectflow/templates/index.html" in filenames
    assert "prospectflow/templates/components/crm.html" in filenames
    assert "core/lead_scorer.py" in filenames
    assert "server.py" in filenames
    forbidden = {".env", "config.json", "credentials.json", "token.json", "data", "wa_profile"}
    assert all(forbidden.isdisjoint(name.split("/")) for name in filenames)


def main() -> None:
    checkout = Path(__file__).resolve().parent.parent
    with TemporaryDirectory(prefix="prospectflow-package-") as directory:
        folder = Path(directory)
        dist = folder / "dist"
        dist.mkdir()
        build = [sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", str(dist), "."]
        subprocess.run(build, cwd=checkout, check=True)
        (wheel,) = dist.glob("prospectflow-*.whl")
        _assert_wheel_contents(wheel)
        environment = folder / "environment"
        venv.EnvBuilder(with_pip=True).create(environment)
        bin_dir = environment / ("Scripts" if os.name == "nt" else "bin")
        suffix = ".exe" if os.name == "nt" else ""
        python = str(bin_dir / f"python{suffix}")
        subprocess.run([python, "-m", "pip", "install", str(wheel)], cwd=folder, check=True)
        workspace = folder / "workspace"
        command = str(bin_dir / f"prospectflow{suffix}")
        help_result = subprocess.run(
            [command, "--help"], cwd=folder, check=True, capture_output=True
        )
        assert b"--no-browser" in help_result.stdout
        port = _port()
        with _local_process([command, "--no-browser", "--port", str(port)], folder, port) as origin:
            for route in ("/", "/central", "/relatorio"):
                with urlopen(f"{origin}{route}", timeout=3) as response:
                    assert response.status == 200
            with urlopen(f"{origin}/?lang=en", timeout=3) as response:
                assert b'<html lang="en">' in response.read()
            assert (workspace / "data" / "leads").is_dir()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 5050))  # Fail rather than verifying another local server.
        demo = str(bin_dir / f"prospectflow-demo{suffix}")
        with _local_process([demo], folder, 5050) as origin:
            with urlopen(f"{origin}/api/leads/preview/demo-leads.xlsx", timeout=3) as response:
                fixture = json.load(response)
                assert "Ateliê Aurora" in str(fixture)
        print("Wheel installed outside the checkout; both commands and bundled templates passed.")


if __name__ == "__main__":
    main()
