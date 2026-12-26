"""Browser checks for real local CRM routes using a disposable fictional workbook."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import Browser, Route, expect, sync_playwright
from werkzeug.serving import make_server
from werkzeug.wrappers import Request, Response

from prospectflow import app as server
from prospectflow.demo import demo_storage, read_only_demo
from scripts.check_ui_state import verify_workspace_flows


@Request.application
def crm_test_app(request: Request) -> Response:
    if (request.method, request.path) in {
        ("GET", "/"),
        ("GET", "/central"),
        ("GET", "/relatorio"),
        ("GET", "/api/leads/filtros"),
        ("GET", "/api/leads/central"),
        ("GET", "/api/send/relatorio"),
        ("GET", "/api/send/files"),
        ("PATCH", "/api/crm/status"),
    }:
        return Response.from_app(server.app, request.environ)
    return Response.from_app(read_only_demo, request.environ)


def verify(browser: Browser, origin: str, output: Path | None) -> None:
    for width, height in [(1280, 820), (390, 844), (320, 760)]:
        with browser.new_context(viewport={"width": width, "height": height}) as context:

            def allow_local_only(route: Route) -> None:
                if route.request.url.startswith(f"{origin}/"):
                    route.continue_()
                else:
                    route.abort()

            context.route("**/*", allow_local_only)
            page = context.new_page()
            page.goto(origin, wait_until="domcontentloaded")
            expect(page.locator(".tab-btn")).to_have_text(
                ["Dashboard", "Planilhas", "Enviar", "Enriquecimento", "CRM"]
            )
            if output:
                page.screenshot(path=output / f"navigation-{width}.png", animations="disabled")
            for tab, slug in [
                ("Dashboard", "dashboard"),
                ("Planilhas", "planilhas"),
                ("Enviar", "enviar"),
                ("Enriquecimento", "enriquecimento"),
                ("CRM", "crm"),
            ]:
                tab_button = page.get_by_role("button", name=tab, exact=True)
                tab_button.click()
                expect(tab_button).to_have_attribute("aria-current", "page")
                expect(page.locator(f"main #page-{slug}")).to_be_visible()
                if slug in {"dashboard", "enviar"}:
                    assert page.locator("main").evaluate(
                        "el => el.scrollWidth === el.clientWidth"
                    ), (
                        slug,
                        width,
                    )
                if slug == "dashboard":
                    layout = page.locator("#page-dashboard")
                    expect(layout.get_by_role("heading", level=1)).to_be_visible()
                    expect(layout.locator(".stat-card")).to_have_count(8)
                    assert layout.locator(".stat-card, .action-bar button").evaluate_all(
                        "items => items.every(item => item.getBoundingClientRect().right <= innerWidth)"
                    ), width
            expect(page.locator("#crmStatTotal")).to_have_text("4")
            expect(page.locator("#kanbanBoard .crm-card")).to_have_count(4)
            search = page.get_by_role("searchbox", name="Buscar lead")
            search.fill("nenhum resultado")
            expect(page.locator("#crmMessage")).to_have_text("Nenhum lead corresponde aos filtros")
            search.fill("Aurora")
            expect(page.locator("#kanbanBoard .crm-card")).to_have_count(1)
            if width == 1280:
                page.get_by_role("button", name="Ateliê Aurora", exact=False).click()
                dialog = page.get_by_role("dialog", name="Ateliê Aurora")
                expect(dialog).to_be_visible()
                dialog.get_by_label("Status").select_option("interessado")
                dialog.get_by_label("Nota").fill("Interesse na revisão do site")
                with page.expect_response(
                    lambda response: (
                        response.url.endswith("/api/crm/status")
                        and response.request.method == "PATCH"
                    )
                ) as pending:
                    dialog.get_by_role("button", name="Salvar").click()
                assert pending.value.ok
                expect(dialog).not_to_be_visible()
                card = page.locator('[data-status="interessado"] .crm-card')
                expect(card).to_contain_text("Interesse na revisão do site")
                page.reload(wait_until="domcontentloaded")
                page.get_by_role("button", name="CRM", exact=True).click()
                expect(page.locator('[data-status="interessado"] .crm-card')).to_have_count(1)
                expect(page.locator('[data-status="prospectado"] .crm-card')).to_have_count(3)
            else:
                expect(
                    page.locator('.crm-card[data-lead="aurora@example.invalid"]')
                ).to_be_visible()
            search.fill("")
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if output:
                page.get_by_role("heading", name="CRM de leads", exact=True).click()
                page.screenshot(path=output / f"crm-{width}.png", animations="disabled")


def verify_locales(browser: Browser, origin: str, output: Path | None) -> None:
    for width, height in [(1280, 820), (390, 844), (320, 760)]:
        with browser.new_context(viewport={"width": width, "height": height}) as context:

            def allow_local_only(route: Route) -> None:
                if route.request.url.startswith(f"{origin}/"):
                    route.continue_()
                else:
                    route.abort()

            context.route("**/*", allow_local_only)
            page = context.new_page()
            page.goto(origin, wait_until="domcontentloaded")
            page.get_by_role("button", name="CRM", exact=True).click()
            page.get_by_role("link", name="English", exact=True).click()
            expect(page.locator("html")).to_have_attribute("lang", "en")
            expect(page.get_by_role("heading", name="Lead CRM")).to_be_visible()
            expect(page.locator("#kanbanBoard .crm-card")).to_have_count(4)
            assert page.locator(".topbar").evaluate("el => el.scrollWidth === el.clientWidth")
            if output and width != 320:
                page.screenshot(path=output / f"i18n-crm-en-{width}.png", animations="disabled")
            search = page.get_by_role("searchbox", name="Find a lead")
            search.fill("no matches")
            expect(page.locator("#crmMessage")).to_have_text("No leads match your filters")
            page.get_by_role("button", name="Spreadsheets", exact=True).click()
            page.get_by_title("Preview", exact=True).click()
            expect(
                page.locator("#modalTable").get_by_text("Ateliê Aurora", exact=True)
            ).to_be_visible()
            expect(page.locator("#modalTable").get_by_text("Industry", exact=True)).to_be_visible()
            page.goto(f"{origin}/central", wait_until="domcontentloaded")
            expect(page.get_by_role("heading", name="Lead catalog")).to_be_visible()
            expect(page.locator(".pg-info")).to_have_text("Page 1 of 1 (4 leads)")
            expect(page.locator("tbody tr")).to_have_count(4)
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if width != 1280:
                expect(page.get_by_text("Swipe the table to see more columns.")).to_be_visible()
            if output and width == 390:
                page.screenshot(path=output / "i18n-central-en-390.png", animations="disabled")
            page.goto(f"{origin}/relatorio", wait_until="domcontentloaded")
            expect(page.get_by_role("heading", name="Outreach report")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            page.get_by_role("link", name="Português do Brasil").click()
            expect(page.locator("html")).to_have_attribute("lang", "pt-BR")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", help="Use an installed Chromium/Chrome executable")
    parser.add_argument("--output", type=Path, help="Optional directory for PNG evidence")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="prospectflow-browser-") as directory:
        with demo_storage(Path(directory)):
            service = make_server("127.0.0.1", 0, crm_test_app, threaded=True)
            worker = Thread(target=service.serve_forever, daemon=True)
            worker.start()
            try:
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(executable_path=args.browser)
                    try:
                        origin = f"http://127.0.0.1:{service.server_port}"
                        verify(browser, origin, args.output)
                        verify_locales(browser, origin, args.output)
                        verify_workspace_flows(browser, origin, args.output)
                    finally:
                        browser.close()
            finally:
                service.shutdown()
                worker.join()
                service.server_close()


if __name__ == "__main__":
    main()
