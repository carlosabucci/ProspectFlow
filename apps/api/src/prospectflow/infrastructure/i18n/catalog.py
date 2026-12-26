"""Load the bundled legacy UI translation catalog."""

import json
from collections.abc import Mapping
from functools import lru_cache
from typing import cast

from prospectflow.domain.locales import DEFAULT_LOCALE, Locale
from prospectflow.paths import PACKAGE_ROOT


@lru_cache(maxsize=2)
def messages_for(locale: Locale) -> Mapping[str, str]:
    if locale == DEFAULT_LOCALE:
        return {}
    catalog = PACKAGE_ROOT / "locales" / f"{locale}.json"
    with catalog.open(encoding="utf-8") as source:
        return cast(dict[str, str], json.load(source))
