"""Select the HTML language without changing API values or workspace data."""

from flask import Flask, Response, request

from prospectflow.domain.locales import DEFAULT_LOCALE, Locale, parse_locale

COOKIE_NAME = "prospectflow_locale"
HTML_PAGES = frozenset({"index", "central_leads", "relatorio_mobile"})


def current_locale() -> Locale:
    return (
        parse_locale(request.args.get("lang"))
        or parse_locale(request.cookies.get(COOKIE_NAME))
        or DEFAULT_LOCALE
    )


def register_locales(app: Flask) -> None:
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
