"""Wire the XLSX catalog and the existing sent-number index."""

from collections.abc import Callable, Iterable
from pathlib import Path

from prospectflow.application.use_cases.catalog import CatalogService
from prospectflow.infrastructure.excel.catalog import WorkbookCatalog


def build_catalog(
    leads_dir: Path, workspace: Path, sent_numbers: Callable[[], Iterable[str]]
) -> CatalogService:
    return CatalogService(WorkbookCatalog(leads_dir, workspace), sent_numbers)
