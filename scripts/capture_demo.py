"""Capture the local synthetic demo in Chromium and assemble a short GIF."""

import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import Browser, Route, sync_playwright
from werkzeug.serving import make_server

from prospectflow.demo import demo_storage, read_only_demo


def capture(browser: Browser, origin: str, output: Path) -> None:
    with browser.new_context(viewport={"width": 1280, "height": 820}) as context:

        def allow_local_only(route: Route) -> None:
            if route.request.url.startswith(f"{origin}/") and route.request.method == "GET":
                route.continue_()
            else:
                route.abort()

        context.route("**/*", allow_local_only)
        page = context.new_page()
        page.goto(origin, wait_until="domcontentloaded")
        page.get_by_role("heading", name="Painel de prospecção", exact=True).wait_for()
        page.screenshot(path=output / "dashboard.png", animations="disabled")
        page.get_by_role("link", name="CRM", exact=True).click()
        page.get_by_role("link", name="Planilhas", exact=True).click()
        page.get_by_text("demo-leads.xlsx", exact=True).wait_for()
        page.screenshot(path=output / "spreadsheets.png", animations="disabled")
        page.get_by_role("button", name="Visualizar", exact=True).click()
        page.get_by_text("Ateliê Aurora", exact=True).wait_for()
        page.screenshot(path=output / "spreadsheet-preview.png", animations="disabled")
        page.keyboard.press("Escape")
        page.get_by_role("link", name="CRM", exact=True).click()
        page.get_by_role("button", name="Ateliê Aurora", exact=False).wait_for()
        page.screenshot(path=output / "crm.png", animations="disabled")
        page.goto(f"{origin}/central?lang=pt-BR", wait_until="domcontentloaded")
        page.get_by_text("Ateliê Aurora", exact=True).wait_for()
        page.screenshot(path=output / "catalog.png", animations="disabled")


def make_gif(output: Path) -> None:
    manifest = (
        "file 'dashboard.png'\nduration 1.5\n"
        "file 'spreadsheets.png'\nduration 1.3\n"
        "file 'spreadsheet-preview.png'\nduration 2.5\n"
        "file 'crm.png'\nduration 2.5\n"
        "file 'catalog.png'\nduration 2.5\n"
        "file 'catalog.png'\n"
    )
    inputs = output / "demo-frames.txt"
    inputs.write_text(manifest, encoding="utf-8")
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "1",
                "-i",
                "demo-frames.txt",
                "-vf",
                "fps=10,scale=1040:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                "demo.gif",
            ],
            cwd=output,
            check=True,
        )
    finally:
        inputs.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", help="Use an installed Chromium/Chrome executable")
    parser.add_argument("--output", type=Path, default=Path("docs/demo"))
    args = parser.parse_args()
    output: Path = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="prospectflow-capture-") as directory:
        with demo_storage(Path(directory)):
            demo = make_server("127.0.0.1", 0, read_only_demo, threaded=True)
            worker = Thread(target=demo.serve_forever, daemon=True)
            worker.start()
            try:
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(executable_path=args.browser)
                    try:
                        capture(browser, f"http://127.0.0.1:{demo.server_port}", output)
                    finally:
                        browser.close()
            finally:
                demo.shutdown()
                worker.join()
                demo.server_close()
    make_gif(output)


if __name__ == "__main__":
    main()
