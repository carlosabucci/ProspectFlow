"""Exercise new presentation behavior using only local, intercepted provider requests."""

import json
from pathlib import Path

from playwright.sync_api import Browser, Page, Route, expect

SAMPLE_COUNTS = {
    "total": 0,
    "wpp": 0,
    "cnpj": 0,
    "email": 0,
    "insta": 0,
    "sem_site": 0,
    "social": 0,
    "site": 0,
}


def mock_sse(route: Route) -> None:
    route.fulfill(
        status=200,
        content_type="text/event-stream",
        body="retry: 60000\n\n"
        + "".join(
            f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            for event in (
                {"type": "init", "stats": SAMPLE_COUNTS, "running": True},
                {"type": "stats", "data": {**SAMPLE_COUNTS, "total": 2, "wpp": 1}},
                {"type": "stats", "data": {**SAMPLE_COUNTS, "total": 7, "wpp": 3, "email": 4}},
                {"type": "stats", "data": {**SAMPLE_COUNTS, "total": 8, "wpp": 4, "email": 4}},
                {
                    "type": "progress",
                    "data": {"current": 3, "total": 4, "percent": 75, "label": "Fixture progress"},
                },
                {"type": "log", "msg": "Fixture: 8 leads", "level": "success", "ts": "16:00:00"},
            )
        ),
    )


def verify_running(page: Page, origin: str, output: Path | None) -> None:
    page.route("**/api/stream", mock_sse)
    page.goto(f"{origin}/?lang=en")
    expect(page.locator("#s-total")).to_have_text("8")
    expect(page.locator("#s-total-delta")).to_have_text("+8")
    expect(page.locator("#s-wpp-delta")).to_have_text("+4")
    expect(page.locator("#s-cnpj-delta")).to_be_hidden()
    expect(page.locator("#s-total-trend")).to_be_visible()
    expect(page.locator("#dashboard-leads-trend .ui-series-line")).to_have_attribute(
        "d", "M2.00 62.00 L107.33 47.00 L212.67 9.50 L318.00 2.00"
    )
    expect(page.get_by_role("progressbar")).to_have_attribute("aria-valuenow", "75")
    expect(page.get_by_text("Fixture: 8 leads", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Stop", exact=True)).to_be_enabled()
    expect(page.locator("#logBody")).to_have_count(0)
    if output:
        page.screenshot(path=output / "dashboard-active-fixture-1280.png", animations="disabled")
    page.unroute("**/api/stream", mock_sse)


def verify_search_form(page: Page, origin: str, sent: list[str]) -> None:
    page.goto(f"{origin}/?lang=en")
    expect(page.locator("#s-total-delta")).to_be_hidden()
    expect(page.locator("#dashboard-chart")).to_be_hidden()
    page.locator("#btnStart").click()
    expect(page.get_by_text("Select at least one city.")).to_be_visible()
    expect(page.locator("#prospecting-settings-button")).to_have_attribute("aria-expanded", "true")
    expect(page.locator("#prospecting-settings > summary")).to_be_focused()
    page.locator("#cidadeList input").first.check()
    page.locator("#nichoList input").first.check()
    expect(page.get_by_role("switch", name="Look up CNPJ", exact=True)).to_have_attribute(
        "aria-checked", "true"
    )
    page.locator("#btnStart").click()
    dialog = page.get_by_role("dialog", name="Start search?")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_role("button", name="Cancel")).to_be_focused()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    assert sent == []
    page.locator("#btnStart").click()
    dialog.get_by_role("button", name="Start search").click()
    expect(dialog).to_be_hidden()
    expect(page.get_by_text("Fixture: no providers contacted", exact=True)).to_be_visible()
    assert len(sent) == 1
    payload = json.loads(sent[0])
    assert set(payload) == {
        "cidades",
        "nichos",
        "cnpj",
        "gerar_email",
        "max_leads",
        "auto_save",
        "moeda",
        "precos",
        "retype",
        "retype_prioridades",
    }
    assert len(payload["cidades"]) == len(payload["nichos"]) == 1
    assert payload["cnpj"] is True


def verify_keyboard_and_catalog(page: Page, origin: str) -> None:
    page.goto(f"{origin}/?lang=en&tab=planilhas")
    page.get_by_title("Preview", exact=True).click()
    preview = page.get_by_role("dialog")
    expect(preview.get_by_text("Ateliê Aurora", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    expect(preview).to_be_hidden()
    expect(page.get_by_title("Preview", exact=True)).to_be_focused()

    page.goto(f"{origin}/central?lang=en")
    expect(page.locator("tbody tr")).to_have_count(4)
    page.locator("#f-cidade").select_option("Londrina")
    page.get_by_role("button", name="Apply filters", exact=True).click()
    expect(page.locator("tbody tr")).to_have_count(3)
    page.get_by_role("button", name="Clear", exact=True).click()
    expect(page.locator("tbody tr")).to_have_count(4)
    assert page.evaluate("""async () => {
        const fonts = [
            ['600 16px Geist', 'Ateliê Ação'],
            ['700 26px "Playfair Display"', 'ProspectFlow'],
        ];
        const loaded = await Promise.all(fonts.map(([font, text]) => document.fonts.load(font, text)));
        return loaded.every(faces => faces.length > 0 && faces.every(face => face.status === 'loaded'));
    }""")
    page.set_viewport_size({"width": 320, "height": 760})
    table = page.locator("#tabela-wrap")
    table.scroll_into_view_if_needed()
    expect(table).to_be_in_viewport(ratio=0.99)
    assert table.evaluate("(el) => el.scrollWidth > el.clientWidth")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.set_viewport_size({"width": 1280, "height": 820})


def verify_outreach_dialogs(
    page: Page, origin: str, saves: list[object], output: Path | None
) -> None:
    page.goto(f"{origin}/?lang=en&tab=enviar")
    config_button = page.locator('[data-on-click="openAcConfig"]')
    history_button = page.locator('[data-on-click="loadAcConversas"]')
    config = page.get_by_role("dialog", name="Agent settings")
    config_button.click()
    expect(config).to_be_visible()
    expect(config.get_by_role("button", name="Close")).to_be_focused()
    expect(config.locator("#cfgNomeAgente")).to_have_value("Demo agent")
    config.locator("#tabServicos").click()
    expect(config.locator("#tabServicos")).to_have_attribute("aria-pressed", "true")
    expect(config.locator("#cfgNomeAgente")).to_be_hidden()
    config.locator("#cfgServicos").fill("Example service")
    if output:
        page.screenshot(path=output / "outreach-config-1280.png", animations="disabled")
    config.locator("#smart-config-save").click()
    expect(config.get_by_role("status")).to_have_text("Settings saved.")
    assert saves == [
        {
            "nome_agente": "Demo agent",
            "empresa": "Demo company",
            "objetivo": "",
            "regras_extras": "",
            "servicos": "Example service",
            "system_prompt_custom": "",
        }
    ]
    page.keyboard.press("Escape")
    expect(config).to_be_hidden()
    expect(config_button).to_be_focused()
    history_button.click()
    history = page.get_by_role("dialog", name="Conversation history")
    expect(history.get_by_text("Fixture lead", exact=False)).to_be_visible()
    history.get_by_role("button", name="Close").click()
    expect(history).to_be_hidden()
    expect(history_button).to_be_focused()


def verify_enrichment(page: Page, origin: str, requests: list[object]) -> None:
    page.goto(f"{origin}/?lang=en&tab=enriquecimento")
    site = page.locator("#enrichSiteUrl")
    button = page.locator('[data-on-click="enrichSite"]')
    button.click()
    expect(site).to_be_focused()
    assert requests == []
    site.fill("https://fixture.invalid/")
    button.click()
    expect(page.locator("#enrichSiteResult")).to_have_text('{\n  "title": "Fixture page"\n}')
    assert requests == [{"url": "https://fixture.invalid/"}]


def verify_brand_variants(page: Page, origin: str, output: Path | None) -> None:
    page.goto(f"{origin}/?lang=en")
    brand = page.get_by_role("link", name="ProspectFlow", exact=True)
    wordmark = brand.locator(".pf-brand-wordmark")
    monogram = brand.locator(".pf-brand-icon")
    expect(wordmark).to_be_visible()
    expect(monogram).to_be_hidden()
    assert wordmark.evaluate("(img) => img.decode().then(() => img.naturalWidth > 0)")
    assert monogram.evaluate("(img) => img.decode().then(() => img.naturalWidth > 0)")
    assert page.locator('link[rel="icon"]').get_attribute("href") == "/static/brand/monogram.svg"
    if output:
        page.screenshot(path=output / "brand-full-1280.png", animations="disabled")
    toggle = page.get_by_role("button", name="Collapse sidebar")
    toggle.focus()
    page.keyboard.press("Enter")
    expect(page.get_by_role("button", name="Expand sidebar")).to_be_focused()
    expect(monogram).to_be_visible()
    expect(wordmark).to_be_hidden()
    expect(page.get_by_role("button", name="Dashboard", exact=True)).to_be_visible()
    if output:
        page.screenshot(path=output / "brand-compact-1280.png", animations="disabled")
    page.locator("#workspace-rail").get_by_role("link", name="Lead catalog", exact=True).click()
    expect(monogram).to_be_visible()
    expect(
        page.locator("#workspace-rail").get_by_role("link", name="Lead catalog", exact=True)
    ).to_have_attribute("aria-current", "page")
    page.set_viewport_size({"width": 320, "height": 760})
    expect(wordmark).to_be_visible()
    expect(monogram).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.set_viewport_size({"width": 1280, "height": 820})
    page.get_by_role("button", name="Expand sidebar").click()
    expect(wordmark).to_be_visible()


def verify_workspace_flows(browser: Browser, origin: str, output: Path | None) -> None:
    with browser.new_context(viewport={"width": 1280, "height": 820}) as context:
        payloads: list[str] = []
        saves: list[object] = []
        requests: list[object] = []

        def block_external_or_live_actions(route: Route) -> None:
            url = route.request.url
            if not url.startswith(f"{origin}/"):
                route.abort()
            elif url == f"{origin}/api/start" and route.request.method == "POST":
                payloads.append(route.request.post_data or "")
                route.fulfill(status=409, json={"error": "Fixture: no providers contacted"})
            elif url == f"{origin}/api/autoconversa/config":
                if route.request.method == "POST":
                    saves.append(route.request.post_data_json)
                    route.fulfill(json={"ok": True})
                else:
                    route.fulfill(json={"nome_agente": "Demo agent", "empresa": "Demo company"})
            elif url == f"{origin}/api/autoconversa/historico":
                route.fulfill(
                    json={
                        "total": 1,
                        "conversas": [
                            {
                                "nome": "Fixture lead",
                                "status": "ativo",
                                "ultima_ts": "16:00",
                                "ultima_de": "eles",
                                "ultima_msg": "Fixture message",
                                "nicho": "Fixture",
                                "cidade": "Londrina",
                                "numero": "000",
                                "total_eles": 1,
                                "total_nos": 0,
                            }
                        ],
                    }
                )
            elif url == f"{origin}/api/enrich/site" and route.request.method == "POST":
                requests.append(route.request.post_data_json)
                route.fulfill(json={"title": "Fixture page"})
            elif route.request.method != "GET":
                route.abort()
            else:
                route.continue_()

        context.route("**/*", block_external_or_live_actions)
        page = context.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        verify_running(page, origin, output)
        verify_search_form(page, origin, payloads)
        verify_keyboard_and_catalog(page, origin)
        verify_outreach_dialogs(page, origin, saves, output)
        verify_enrichment(page, origin, requests)
        verify_brand_variants(page, origin, output)
        assert errors == []
