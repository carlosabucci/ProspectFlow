"""Bind workbook use cases to the existing local export directory."""

from pathlib import Path

from prospectflow.application.use_cases.workbooks import WorkbookService
from prospectflow.infrastructure.excel.workbooks import LocalWorkbookStore


def build_workbooks(leads_dir: Path) -> WorkbookService:
    return WorkbookService(LocalWorkbookStore(leads_dir))
