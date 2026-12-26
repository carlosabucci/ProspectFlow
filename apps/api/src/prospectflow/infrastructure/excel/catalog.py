"""Read local workbook rows for the catalog without importing HTTP."""

from collections.abc import Iterator, Sequence
from pathlib import Path

import openpyxl

from prospectflow.domain.catalog import CatalogFacets, LeadRecord
from prospectflow.domain.prospecting.contact import classificar_telefone


class WorkbookCatalog:
    def __init__(self, leads_directory: Path, workspace: Path) -> None:
        self._directories = (leads_directory, workspace)

    def _paths(self) -> Iterator[Path]:
        for directory in self._directories:
            yield from sorted(
                directory.glob("*.xlsx"), key=lambda path: path.stat().st_mtime, reverse=True
            )

    def leads(self) -> Iterator[LeadRecord]:
        names: set[str] = set()
        for path in self._paths():
            if path.name in names:
                continue
            names.add(path.name)
            try:
                workbook = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
                try:
                    sheet = workbook["Leads"]
                    headers = {sheet.cell(1, c).value: c for c in range(1, sheet.max_column + 1)}
                    primary = {
                        key: headers.get(key, default)
                        for key, default in (
                            ("Nome", 1),
                            ("Nicho", 2),
                            ("Cidade", 3),
                            ("Prioridade", 7),
                            ("Email", 10),
                            ("WhatsApp", 11),
                        )
                    }
                    status = headers.get("Status Envio")
                    phone_type = headers.get("Tipo Tel")
                    whatsapp_status = headers.get("WA Status")
                    for row in range(2, sheet.max_row + 1):
                        name = sheet.cell(row, primary["Nome"]).value
                        if not name:
                            continue
                        whatsapp = str(sheet.cell(row, primary["WhatsApp"]).value or "").strip()
                        category = (
                            str(sheet.cell(row, phone_type).value or "")
                            if phone_type
                            else classificar_telefone(whatsapp)
                            if whatsapp
                            else ""
                        )
                        yield LeadRecord(
                            nome=str(name),
                            nicho=str(sheet.cell(row, primary["Nicho"]).value or ""),
                            cidade=str(sheet.cell(row, primary["Cidade"]).value or ""),
                            prio=str(sheet.cell(row, primary["Prioridade"]).value or ""),
                            email=str(sheet.cell(row, primary["Email"]).value or "").strip(),
                            wpp=whatsapp,
                            tipo_tel=category,
                            wa_stat=str(sheet.cell(row, whatsapp_status).value or "")
                            if whatsapp_status
                            else "",
                            status=str(sheet.cell(row, status).value or "") if status else "",
                            arquivo=path.name,
                        )
                finally:
                    workbook.close()
            except Exception:
                continue

    def facets(self, filenames: Sequence[str]) -> CatalogFacets:
        niches: set[str] = set()
        cities: set[str] = set()
        priorities: set[str] = set()
        for path in self._paths():
            if filenames and path.name not in filenames:
                continue
            try:
                workbook = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
                try:
                    sheet = workbook["Leads"]
                    headers = {sheet.cell(1, c).value: c for c in range(1, sheet.max_column + 1)}
                    for label, fallback, values in (
                        ("Nicho", 2, niches),
                        ("Cidade", 3, cities),
                        ("Prioridade", 7, priorities),
                    ):
                        column = headers.get(label, fallback)
                        for row in range(2, sheet.max_row + 1):
                            value = sheet.cell(row, column).value
                            if value:
                                values.add(str(value))
                finally:
                    workbook.close()
            except Exception:
                continue
        return {
            "nichos": sorted(niches),
            "cidades": sorted(cities),
            "prioridades": sorted(priorities),
        }
