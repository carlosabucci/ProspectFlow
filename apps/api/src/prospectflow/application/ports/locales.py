"""Read optional translations for a supported UI locale."""

from collections.abc import Mapping
from typing import Protocol

from prospectflow.domain.locales import Locale


class LocaleCatalog(Protocol):
    def __call__(self, locale: Locale) -> Mapping[str, str]: ...
