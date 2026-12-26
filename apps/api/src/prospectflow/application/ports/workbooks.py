"""Read access to local workbook assets without an HTTP or Excel dependency."""

from pathlib import Path
from typing import Protocol

from prospectflow.domain.workbooks import WorkbookPreview, WorkbookSummary


class WorkbookStore(Protocol):
    def summaries(self) -> list[WorkbookSummary]: ...

    def preview(self, name: str) -> WorkbookPreview | None: ...

    def download(self, name: str) -> Path | None: ...
