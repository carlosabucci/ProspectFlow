"""Select the HTML language without changing API values or workspace data."""

from flask import Flask, Response, request

from prospectflow.application.ports.locales import LocaleCatalog
from prospectflow.domain.locales import DEFAULT_LOCALE, parse_locale

COOKIE_NAME = "prospectflow_locale"
HTML_PAGES = frozenset({"index", "central_leads", "relatorio_mobile"})


def register_locales(app: Flask, messages_for: LocaleCatalog) -> None:
    @app.context_processor
    def localized_context() -> dict[str, object]:
        locale = parse_locale(request.args.get("lang")) or parse_locale(
            request.cookies.get(COOKIE_NAME)
        )
        selected = locale or DEFAULT_LOCALE
        messages = messages_for(selected)

        def translate(text: str) -> str:
            return messages.get(text, text)

        return {"ui_locale": selected, "ui_messages": messages, "t": translate}

    @app.after_request
    def remember_locale(response: Response) -> Response:
        if request.endpoint not in HTML_PAGES or response.status_code != 200:
            return response
        response.vary.add("Cookie")
        selected = parse_locale(request.args.get("lang"))
        if selected is not None:
            response.set_cookie(
                COOKIE_NAME,
                selected,
                max_age=60 * 60 * 24 * 365,
                httponly=True,
                secure=request.is_secure,
                samesite="Lax",
            )
        return response
