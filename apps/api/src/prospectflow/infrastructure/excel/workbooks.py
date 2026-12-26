"""Read the existing export directory and preview its Lead sheets."""

from datetime import datetime
from pathlib import Path

from prospectflow.domain.workbooks import WorkbookPreview, WorkbookSummary, format_size


class LocalWorkbookStore:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def summaries(self) -> list[WorkbookSummary]:
        files: list[WorkbookSummary] = []
        for path in sorted(
            self._directory.glob("*.xlsx"), key=lambda item: item.stat().st_mtime, reverse=True
        ):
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
                    {
                        "name": path.name,
                        "nicho": niche,
                        "cidade": city,
                        "size": format_size(stat.st_size),
                        "date": datetime.fromtimestamp(stat.st_mtime).strftime("%d/%m/%Y %H:%M"),
                        "rows": rows,
                    }
                )
            except Exception:
                continue
        return files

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
        path = self._directory / name
        return path if path.exists() else None
