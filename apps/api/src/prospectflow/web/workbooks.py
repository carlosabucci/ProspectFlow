"""Read-only spreadsheet HTTP responses using an explicit lead directory."""

from datetime import datetime
from pathlib import Path

from flask import Response, jsonify, send_file
from flask.typing import ResponseReturnValue


def list_leads(leads_dir: Path) -> Response:
    files = []
    for f in sorted(leads_dir.glob("*.xlsx"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            stat = f.stat()
            rows: str | int = "?"
            nicho = cidade = ""
            try:
                import openpyxl

                wb = openpyxl.load_workbook(str(f), read_only=True, data_only=True)
                ws = wb["Leads"]
                rows = max(0, ws.max_row - 1)
                nicho = str(ws.cell(2, 2).value or "")
                cidade = str(ws.cell(2, 3).value or "")
                wb.close()
            except Exception:
                pass
            files.append(
                {
                    "name": f.name,
                    "nicho": nicho,
                    "cidade": cidade,
                    "size": _format_size(stat.st_size),
                    "date": datetime.fromtimestamp(stat.st_mtime).strftime("%d/%m/%Y %H:%M"),
                    "rows": rows,
                }
            )
        except Exception:
            pass
    return jsonify({"files": files})


def preview_lead(leads_dir: Path, filename: str) -> ResponseReturnValue:
    safe = Path(filename).name
    path = leads_dir / safe
    if not path.exists():
        return jsonify({"error": "Nao encontrado"}), 404
    try:
        import openpyxl

        wb = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
        ws = wb["Leads"]
        hdrs = [ws.cell(1, c).value for c in range(1, min(ws.max_column + 1, 20))]
        rows = []
        for r in range(2, min(ws.max_row + 1, 52)):
            row = [str(ws.cell(r, c).value or "") for c in range(1, min(ws.max_column + 1, 20))]
            if any(v for v in row):
                rows.append(row)
        wb.close()
        return jsonify({"headers": hdrs, "rows": rows, "total": ws.max_row - 1})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def download_lead(leads_dir: Path, filename: str) -> ResponseReturnValue:
    safe = Path(filename).name
    path = leads_dir / safe
    if not path.exists():
        return jsonify({"error": "Nao encontrado"}), 404
    return send_file(str(path), as_attachment=True, download_name=safe)


def _format_size(b: int) -> str:
    if b < 1024:
        return f"{b} B"
    if b < 1048576:
        return f"{b / 1024:.1f} KB"
    return f"{b / 1048576:.1f} MB"
