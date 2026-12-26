"""Read the existing sent log and project it into the outreach history."""

from collections.abc import Mapping
from datetime import date
from typing import Any

from prospectflow.application.ports.records import Records


class OutreachLog:
    def __init__(self, records: Records) -> None:
        self._records = records

    def read(self) -> dict[str, Any]:
        try:
            return self._records.read()
        except Exception:
            return {"whatsapp": {}, "email": {}}

    def write(self, values: Mapping[str, Any]) -> None:
        try:
            self._records.write(values)
        except Exception:
            pass


def outreach_history(log: Mapping[str, Any], today: date) -> dict[str, Any]:
    today_label = today.strftime("%Y-%m-%d")
    history: list[dict[str, Any]] = []
    for channel in ("whatsapp", "email"):
        for key, value in log.get(channel, {}).items():
            entry = value if isinstance(value, dict) else {"ts": str(value)}
            timestamp = entry.get("ts", "")
            history.append(
                {
                    "numero": key,
                    "canal": channel,
                    "ts": timestamp,
                    "nome": entry.get("nome", ""),
                    "nicho": entry.get("nicho", ""),
                    "cidade": entry.get("cidade", ""),
                    "hoje": str(timestamp).startswith(today_label),
                }
            )
    history.sort(key=lambda entry: entry["ts"], reverse=True)
    today_total = sum(1 for entry in history if entry["hoje"] and entry["canal"] == "whatsapp")
    return {"historico": history, "total": len(history), "hoje": today_total}
