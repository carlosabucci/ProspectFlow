"""Read the catalog from existing workbook sources."""

from collections.abc import Iterable, Sequence
from typing import Protocol

from prospectflow.domain.catalog import CatalogFacets, LeadRecord


class CatalogSource(Protocol):
    def leads(self) -> Iterable[LeadRecord]: ...

    def facets(self, filenames: Sequence[str]) -> CatalogFacets: ...
