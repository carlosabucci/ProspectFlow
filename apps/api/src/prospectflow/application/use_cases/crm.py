"""Read the local board and update a lead through persistence ports."""

from collections.abc import Callable, Iterable
from datetime import datetime
from typing import Any

from prospectflow.application.ports.crm import CRMStatusStore
from prospectflow.domain.crm import CRM_STATUSES, DEFAULT_STATUS, WorkbookLead, lead_id


class CRMService:
    def __init__(
        self,
        store: CRMStatusStore,
        read_leads: Callable[[], Iterable[WorkbookLead]],
        read_legacy_send_log: Callable[[], object],
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._store = store
        self._read_leads = read_leads
        self._read_legacy_send_log = read_legacy_send_log
        self._clock = clock

    def board(self) -> dict[str, Any]:
        metadata = self._store.load()
        try:
            self._read_legacy_send_log()
        except (OSError, ValueError):
            # The board does not use send history; outreach still fails closed.
            pass
        leads: list[dict[str, Any]] = []
        kanban: dict[str, list[dict[str, Any]]] = {status: [] for status in CRM_STATUSES}
        for row in self._read_leads():
            key = lead_id(row["wpp"], row["email"])
            entry = metadata.get(key, {})
            lead = {
                "id": key,
                **row,
                "status": entry.get("status", DEFAULT_STATUS),
                "notas": entry.get("notas", ""),
                "ultima_atualizacao": entry.get("ultima_atualizacao", ""),
            }
            leads.append(lead)
            kanban.setdefault(lead["status"], []).append(lead)
        return {"leads": leads, "kanban": kanban, "total": len(leads)}

    def update(self, key: str, status: str, notes: str) -> None:
        self._store.save(
            key,
            {
                "status": status,
                "notas": notes,
                "ultima_atualizacao": self._clock().strftime("%d/%m/%Y %H:%M"),
            },
        )
