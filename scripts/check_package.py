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
from importlib.util import find_spec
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


KIT_FILES = (
    "static/workspace.css",
    "static/geist-latin-wght.woff2",
    "static/geist-OFL.txt",
    "static/playfair-display-latin-wght.woff2",
    "static/playfair-display-OFL.txt",
    "templates/pf_ui/shell.html",
    "templates/pf_ui/components.html",
)


def _assert_kit_assets(app_wheel: Path, kit_wheel: Path) -> None:
    with ZipFile(app_wheel) as app, ZipFile(kit_wheel) as kit:
        for file in KIT_FILES:
            expected = kit.read(f"prospectflow_ui_kit/{file}")
            assert expected == app.read(f"prospectflow/ui_kit/prospectflow_ui_kit/{file}")
        assert all(
            name.startswith(("prospectflow_ui_kit/", "prospectflow_ui_kit-"))
            for name in kit.namelist()
        )


def _assert_standalone_install(python: str, folder: Path, kit: Path) -> None:
    subprocess.run([python, "-m", "pip", "install", str(kit)], cwd=folder, check=True)
    program = """
from flask import Flask, render_template
from jinja2 import DictLoader
from prospectflow_ui_kit import register_ui_kit
app = Flask(__name__)
register_ui_kit(app)
app.jinja_loader = DictLoader({
    "demo.html": '''{% extends "pf_ui/shell.html" %}{% block content %}
        {% from "pf_ui/components.html" import heading %}{{ heading("Standalone preview") }}
        {% endblock %}'''
})
app.add_url_rule("/", view_func=lambda: render_template("demo.html"))
client = app.test_client()
assert b"Standalone preview" in client.get("/").data
assert b"--ui-ink" in client.get("/ui-kit/workspace.css").data
for family in ("geist", "playfair-display"):
    assert client.get(f"/ui-kit/{family}-latin-wght.woff2").data.startswith(b"wOF2")
"""
    subprocess.run([python, "-c", program], cwd=folder, check=True)


def main() -> None:
    checkout = Path(__file__).resolve().parent.parent
    with TemporaryDirectory(prefix="prospectflow-package-") as directory:
        folder = Path(directory)
        dist = folder / "dist"
        dist.mkdir()
        build = (
            [sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", str(dist)]
            if find_spec("pip") is not None
            else ["uv", "build", "--wheel", "--out-dir", str(dist), "--python", sys.executable]
        )
        subprocess.run([*build, "."], cwd=checkout, check=True)
        (wheel,) = dist.glob("prospectflow-*.whl")
        subprocess.run([*build, "./apps/api/src/prospectflow/ui_kit"], cwd=checkout, check=True)
        (kit_wheel,) = dist.glob("prospectflow_ui_kit-*.whl")
        _assert_wheel_contents(wheel)
        _assert_kit_assets(wheel, kit_wheel)
        environment = folder / "environment"
        venv.EnvBuilder(with_pip=True).create(environment)
        bin_dir = environment / ("Scripts" if os.name == "nt" else "bin")
        suffix = ".exe" if os.name == "nt" else ""
        python = str(bin_dir / f"python{suffix}")
        subprocess.run([python, "-m", "pip", "install", str(wheel)], cwd=folder, check=True)
        _assert_standalone_install(python, folder, kit_wheel)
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
            with urlopen(f"{origin}/ui-kit/workspace.css", timeout=3) as response:
                assert b"--ui-ink" in response.read()
            for asset in ("wordmark.svg", "monogram.svg"):
                with urlopen(f"{origin}/static/brand/{asset}", timeout=3) as response:
                    assert response.headers.get_content_type() == "image/svg+xml"
                    assert response.read().startswith(b"<svg")
            with urlopen(f"{origin}/static/js/index.js", timeout=3) as response:
                assert b"import" in response.read()
            assert (workspace / "data" / "leads").is_dir()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 5050))  # Fail rather than verifying another local server.
        demo = str(bin_dir / f"prospectflow-demo{suffix}")
        with _local_process([demo], folder, 5050) as origin:
            with urlopen(f"{origin}/api/leads/preview/demo-leads.xlsx", timeout=3) as response:
                fixture = json.load(response)
                assert "Ateliê Aurora" in str(fixture)
        print(
            "Both wheels installed outside the checkout; app commands and standalone Flask kit passed."
        )


if __name__ == "__main__":
    main()
