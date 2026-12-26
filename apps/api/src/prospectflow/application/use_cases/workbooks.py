"""Browse and fetch exported workbooks without choosing their storage location."""

from pathlib import Path, PurePath

from prospectflow.application.ports.workbooks import WorkbookStore
from prospectflow.domain.workbooks import WorkbookPreview, WorkbookSummary


class WorkbookService:
    def __init__(self, store: WorkbookStore) -> None:
        self._store = store

    def list(self) -> list[WorkbookSummary]:
        return self._store.summaries()

    def preview(self, filename: str) -> WorkbookPreview | None:
        return self._store.preview(PurePath(filename).name)

    def download(self, filename: str) -> tuple[Path, str] | None:
        name = PurePath(filename).name
        path = self._store.download(name)
        return (path, name) if path is not None else None
