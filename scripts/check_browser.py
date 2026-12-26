"""Browser checks for real local CRM routes using a disposable fictional workbook."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import Browser, Route, expect, sync_playwright
from werkzeug.serving import make_server
from werkzeug.wrappers import Request, Response

import server
from scripts.demo import demo_storage, read_only_demo


@Request.application
def crm_test_app(request: Request) -> Response:
    if (request.method, request.path) in {
        ("GET", "/"),
        ("PATCH", "/api/crm/status"),
        ("POST", "/api/proposal/gerar"),
    }:
        return Response.from_app(server.app, request.environ)
    return Response.from_app(read_only_demo, request.environ)


def verify(browser: Browser, origin: str, output: Path | None) -> None:
    for width, height in [(1280, 820), (390, 844)]:
        with browser.new_context(viewport={"width": width, "height": height}) as context:

            def allow_local_only(route: Route) -> None:
                if route.request.url.startswith(f"{origin}/"):
                    route.continue_()
                else:
                    route.abort()

            context.route("**/*", allow_local_only)
            page = context.new_page()
            page.goto(origin, wait_until="domcontentloaded")
            for tab, slug in [
                ("Enriquecimento", "enriquecimento"),
                ("Proposta", "proposta"),
                ("CRM", "crm"),
            ]:
                page.get_by_role("button", name=tab, exact=True).click()
                expect(page.locator(f"main #page-{slug}")).to_be_visible()
            if width == 1280:
                page.get_by_role("button", name="Proposta", exact=True).click()
                page.get_by_role("button", name="Gerar prévia").click()
                expect(page.locator("#proposalMessage")).to_have_text(
                    "Selecione pelo menos um serviço"
                )
                page.get_by_role("textbox", name="Empresa", exact=True).fill(
                    "Estúdio Aurora & Filhos"
                )
                page.get_by_role("checkbox", name="Site profissional").check()
                page.get_by_role("spinbutton", name="Valor de Site profissional").fill("1450.50")
                page.get_by_role("button", name="Gerar prévia").click()
                preview = page.frame_locator("#propPreview")
                expect(preview.get_by_role("heading", level=1)).to_contain_text(
                    "Estúdio Aurora & Filhos"
                )
                expect(preview.locator(".por")).to_have_text("R$ 1.450,50")
                if output:
                    page.locator("#propPreview").scroll_into_view_if_needed()
                    page.screenshot(path=output / "proposal-preview.png", animations="disabled")
                page.get_by_role("button", name="CRM", exact=True).click()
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
                        verify(browser, f"http://127.0.0.1:{service.server_port}", args.output)
                    finally:
                        browser.close()
            finally:
                service.shutdown()
                worker.join()
                service.server_close()


if __name__ == "__main__":
    main()
