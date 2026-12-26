"""Select the HTML language without changing API values or workspace data."""

import json
from collections.abc import Mapping
from functools import lru_cache
from typing import Literal, cast

from flask import Flask, Response, request

from prospectflow.paths import PACKAGE_ROOT

Locale = Literal["pt-BR", "en"]
DEFAULT_LOCALE: Locale = "pt-BR"
COOKIE_NAME = "prospectflow_locale"
HTML_PAGES = frozenset({"index", "central_leads", "relatorio_mobile"})


def _locale(value: str | None) -> Locale | None:
    if value is None:
        return None
    variants: dict[str, Locale] = {"pt-br": "pt-BR", "en": "en"}
    return variants.get(value.casefold())


@lru_cache(maxsize=2)
def messages_for(locale: Locale) -> Mapping[str, str]:
    if locale == DEFAULT_LOCALE:
        return {}
    catalog = PACKAGE_ROOT / "locales" / f"{locale}.json"
    with catalog.open(encoding="utf-8") as source:
        return cast(dict[str, str], json.load(source))


def register_locales(app: Flask) -> None:
    @app.context_processor
    def localized_context() -> dict[str, object]:
        locale = _locale(request.args.get("lang")) or _locale(request.cookies.get(COOKIE_NAME))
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
        selected = _locale(request.args.get("lang"))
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
