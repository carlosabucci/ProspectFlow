"""Read the existing export directory and preview its Lead sheets."""

from datetime import datetime
from pathlib import Path, PureWindowsPath

from prospectflow.domain.workbooks import WorkbookPreview, WorkbookSummary, format_size


def existing_workbook(directory: Path, name: str) -> Path | None:
    if (
        not name
        or Path(name).name != name
        or PureWindowsPath(name).name != name
        or PureWindowsPath(name).drive
        or Path(name).suffix.lower() != ".xlsx"
        or any(ord(char) < 32 for char in name)
    ):
        return None
    candidate = directory / name
    try:
        if candidate.is_symlink() or not candidate.is_file():
            return None
        resolved = candidate.resolve(strict=True)
        return resolved if resolved.parent == directory.resolve(strict=True) else None
    except OSError:
        return None


def workspace_workbooks(directory: Path) -> list[Path]:
    candidates: list[tuple[float, Path]] = []
    for entry in directory.glob("*.xlsx"):
        path = existing_workbook(directory, entry.name)
        if path is not None:
            try:
                candidates.append((path.stat().st_mtime, path))
            except OSError:
                continue
    return [path for _, path in sorted(candidates, key=lambda pair: pair[0], reverse=True)]


def outreach_workbook(value: str, *directories: Path) -> Path | None:
    candidate = Path(value)
    for directory in directories:
        if candidate.is_absolute() and candidate.parent not in {directory, directory.resolve()}:
            continue
        result = existing_workbook(directory, candidate.name if candidate.is_absolute() else value)
        if result is not None:
            return result
    return None


class LocalWorkbookStore:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def summaries(self) -> list[WorkbookSummary]:
        files: list[tuple[float, WorkbookSummary]] = []
        for path in workspace_workbooks(self._directory):
            try:
                stat = path.stat()
                rows: str | int = "?"
                niche = city = ""
                try:
                    import openpyxl

                    workbook = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
                    try:
                        sheet = workbook["Leads"]
                        rows = max(0, sheet.max_row - 1)
                        niche = str(sheet.cell(2, 2).value or "")
                        city = str(sheet.cell(2, 3).value or "")
                    finally:
                        workbook.close()
                except Exception:
                    pass
                files.append(
                    (
                        stat.st_mtime,
                        {
                            "name": path.name,
                            "nicho": niche,
                            "cidade": city,
                            "size": format_size(stat.st_size),
                            "date": datetime.fromtimestamp(stat.st_mtime).strftime(
                                "%d/%m/%Y %H:%M"
                            ),
                            "rows": rows,
                        },
                    )
                )
            except Exception:
                continue
        return [item for _, item in sorted(files, key=lambda pair: pair[0], reverse=True)]

    def preview(self, name: str) -> WorkbookPreview | None:
        path = self.download(name)
        if path is None:
            return None
        import openpyxl

        workbook = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
        try:
            sheet = workbook["Leads"]
            columns = range(1, min(sheet.max_column + 1, 20))
            headers = [sheet.cell(1, column).value for column in columns]
            rows = []
            for index in range(2, min(sheet.max_row + 1, 52)):
                row = [str(sheet.cell(index, column).value or "") for column in columns]
                if any(row):
                    rows.append(row)
            return {"headers": headers, "rows": rows, "total": sheet.max_row - 1}
        finally:
            workbook.close()

    def download(self, name: str) -> Path | None:
        return existing_workbook(self._directory, name)
