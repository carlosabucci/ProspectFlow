"""Supported presentation-only language identifiers."""

from typing import Literal

Locale = Literal["pt-BR", "en"]
DEFAULT_LOCALE: Locale = "pt-BR"


def parse_locale(value: str | None) -> Locale | None:
    if value is None:
        return None
    variants: dict[str, Locale] = {"pt-br": "pt-BR", "en": "en"}
    return variants.get(value.casefold())
