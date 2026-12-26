"""Build a wheel, install it outside the checkout, and verify local HTTP behavior."""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import venv
from collections.abc import Iterator
from contextlib import contextmanager
from http.cookiejar import CookieJar
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, build_opener, urlopen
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
    env["PATH"] = str(Path(command[0]).parent)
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
    retired = ("templates/", "ui_kit/", "static/brand/", "static/css/", "static/js/")
    assert all(
        not name.startswith(tuple(f"prospectflow/{part}" for part in retired)) for name in filenames
    )
    assert "prospectflow/static/web/index.html" in filenames
    assert any(
        name.startswith("prospectflow/static/web/assets/index-") and name.endswith(".js")
        for name in filenames
    )
    for license_file in ("geist-OFL.txt", "playfair-display-OFL.txt"):
        assert f"prospectflow/static/web/licenses/{license_file}" in filenames
    assert "core/lead_scorer.py" in filenames
    assert "server.py" in filenames
    forbidden = {".env", "config.json", "credentials.json", "token.json", "data", "wa_profile"}
    assert all(forbidden.isdisjoint(name.split("/")) for name in filenames)


def _assert_react(origin: str, *, demo: bool) -> None:
    import re

    client = build_opener(HTTPCookieProcessor(CookieJar()))
    asset_paths: set[str] = set()
    for route in ("/?lang=en", "/central", "/relatorio"):
        with client.open(f"{origin}{route}", timeout=4) as response:
            assert response.status == 200
            assert "Cookie" in response.headers["Vary"]
            source = response.read().decode()
            assert '<html lang="en" data-locale="en">' in source
            assert f'data-demo="{str(demo).lower()}"' in source
            assert '<div id="root"></div>' in source
            asset_paths.update(re.findall(r'(?:src|href)="(/static/web/assets/[^"]+)"', source))
    assert any(path.endswith(".js") for path in asset_paths)
    assert any(path.endswith(".css") for path in asset_paths)
    for asset in sorted(asset_paths):
        with client.open(f"{origin}{asset}", timeout=4) as response:
            assert response.status == 200
            assert len(response.read()) > 200
    try:
        client.open(f"{origin}/api/does-not-exist", timeout=4)
    except HTTPError as error:
        assert error.code == 404
    else:
        raise AssertionError("Unknown API paths must not fall back to React")


def verify_react_browser(
    origin: str,
    *,
    demo: bool,
    chrome: str | None = None,
    output: Path | None = None,
    width: int = 390,
) -> None:
    from playwright.sync_api import Route, expect, sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chrome)
        context = browser.new_context(viewport={"width": width, "height": 800})

        def only_local(route: Route) -> None:
            if route.request.url.startswith(f"{origin}/") and route.request.method == "GET":
                route.continue_()
            else:
                route.abort()

        context.route("**/*", only_local)
        page = context.new_page()
        pages = {
            "/?lang=en": "Prospecting dashboard",
            "/?tab=planilhas": "Saved spreadsheets",
            "/?tab=crm": "Lead CRM",
            "/?tab=enviar": "Outreach",
            "/?tab=enriquecimento": "Prospecting dashboard",
            "/central": "Lead catalog",
            "/relatorio": "Outreach report",
        }
        for path, heading in pages.items():
            page.goto(f"{origin}{path}", wait_until="domcontentloaded")
            expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if output:
                slug = path.removeprefix("/").replace("?tab=", "").replace("?lang=en", "dashboard")
                page.screenshot(path=output / f"installed-{slug}-{width}.png")
        if demo:
            page.goto(f"{origin}/?tab=planilhas")
            page.get_by_role("button", name="Preview", exact=True).click()
            expect(
                page.get_by_role("dialog").get_by_text("Ateliê Aurora", exact=True)
            ).to_be_visible()
            page.keyboard.press("Escape")
            page.goto(f"{origin}/")
            expect(page.get_by_role("button", name="Start search", exact=True)).to_be_disabled()
            page.goto(f"{origin}/?tab=enviar")
            expect(page.get_by_role("button", name="Start outreach", exact=True)).to_be_disabled()
        context.close()
        browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--browser", action="store_true", help="Check the installed UI with Chromium"
    )
    args = parser.parse_args()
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
        source = folder / "source"
        source.mkdir()
        for name in ("pyproject.toml", "requirements.txt", "README.md", "uv.lock", "LICENSE"):
            path = checkout / name
            if path.is_file():
                shutil.copyfile(path, source / name)
        shutil.copytree(
            checkout / "apps" / "api" / "src",
            source / "apps" / "api" / "src",
            ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "build", "dist"),
        )
        subprocess.run([*build, "."], cwd=source, check=True)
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
        chrome = os.environ.get("PROSPECTFLOW_CHROME")
        with _local_process([command, "--no-browser", "--port", str(port)], folder, port) as origin:
            _assert_react(origin, demo=False)
            if args.browser or chrome:
                verify_react_browser(origin, demo=False, chrome=chrome)
            assert (workspace / "data" / "leads").is_dir()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 5050))
        demo = str(bin_dir / f"prospectflow-demo{suffix}")
        with _local_process([demo], folder, 5050) as origin:
            _assert_react(origin, demo=True)
            if args.browser or chrome:
                verify_react_browser(origin, demo=True, chrome=chrome)
            with urlopen(f"{origin}/api/leads/preview/demo-leads.xlsx", timeout=3) as response:
                assert "Ateliê Aurora" in str(json.load(response))
        print(
            "ProspectFlow wheel installed outside the checkout; React served without Node in both modes."
        )


if __name__ == "__main__":
    main()
