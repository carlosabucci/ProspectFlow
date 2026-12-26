"""Exercise CRM use cases with in-memory ports and a fixed clock."""

from datetime import datetime
from typing import Any
from unittest import TestCase

from prospectflow.application.use_cases.crm import CRMService
from prospectflow.domain.crm import WorkbookLead


class MemoryStore:
    def __init__(self) -> None:
        self.entries: dict[str, dict[str, Any]] = {}

    def load(self) -> dict[str, dict[str, Any]]:
        return self.entries

    def save(self, key: str, entry: dict[str, Any]) -> None:
        self.entries[key] = entry


class CRMApplicationTest(TestCase):
    def test_application_composes_the_board_without_a_web_app_or_files(self) -> None:
        store = MemoryStore()
        calls: list[str] = []
        lead: WorkbookLead = {
            "nome": "Empresa Teste",
            "nicho": "Oficina",
            "cidade": "Londrina",
            "wpp": "(43) 0000-0000",
            "email": "TESTE@example.invalid",
            "site": "",
            "prioridade": "",
            "arquivo": "teste.xlsx",
        }
        service = CRMService(
            store,
            lambda: [lead, {**lead, "wpp": ""}],
            lambda: calls.append("legacy-log"),
            lambda: datetime(2026, 12, 26, 17, 0),
        )
        service.update("4300000000", "interessado", "Aguardando")
        board = service.board()
        self.assertEqual(calls, ["legacy-log"])
        self.assertEqual(board["total"], 2)
        interested, prospect = board["leads"]
        self.assertEqual(interested["ultima_atualizacao"], "26/12/2026 17:00")
        self.assertEqual(interested["notas"], "Aguardando")
        self.assertEqual(prospect["id"], "teste@example.invalid")
        self.assertEqual(board["kanban"]["interessado"], [interested])
        self.assertEqual(board["kanban"]["prospectado"], [prospect])
