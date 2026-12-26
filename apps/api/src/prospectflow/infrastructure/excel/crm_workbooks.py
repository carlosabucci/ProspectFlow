"""Read up to twenty of the most recently modified lead workbooks."""

from collections.abc import Iterator
from pathlib import Path

from prospectflow.domain.crm import WorkbookLead
from prospectflow.infrastructure.excel.workbooks import workspace_workbooks


def read_crm_leads(leads_dir: Path) -> Iterator[WorkbookLead]:
    import openpyxl

    files = workspace_workbooks(leads_dir)
    for path in files[:20]:
        try:
            workbook = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
            try:
                sheet = workbook["Leads"]
                headers = {
                    sheet.cell(1, column).value: column for column in range(1, sheet.max_column + 1)
                }
                name = headers.get("Nome", 1)
                niche = headers.get("Nicho", 2)
                city = headers.get("Cidade", 3)
                whatsapp = headers.get("WhatsApp", 11)
                email = headers.get("Email", 10)
                site = headers.get("Site", 5)
                priority = headers.get("Prioridade", 7)
                for row in range(2, min(sheet.max_row + 1, 100)):
                    value = sheet.cell(row, name).value
                    if value:
                        yield {
                            "nome": str(value),
                            "nicho": str(sheet.cell(row, niche).value or ""),
                            "cidade": str(sheet.cell(row, city).value or ""),
                            "wpp": str(sheet.cell(row, whatsapp).value or ""),
                            "email": str(sheet.cell(row, email).value or ""),
                            "site": str(sheet.cell(row, site).value or "") if site else "",
                            "prioridade": str(sheet.cell(row, priority).value or ""),
                            "arquivo": path.name,
                        }
            finally:
                workbook.close()
        except Exception:
            # Keep scanning if a single local workbook is unreadable.
            continue
