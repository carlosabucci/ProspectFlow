"""Persist job lifecycle only, never job payloads or credentials."""

from pathlib import Path
from typing import Any

from prospectflow.infrastructure.storage.records import JsonRecords


class JobJournal:
    def __init__(self, file: Path) -> None:
        self._records = JsonRecords(file)

    def mark(self, name: str, phase: str) -> None:
        self._records.update(lambda jobs: {**jobs, name: phase})

    def recover(self) -> set[str]:
        try:
            known = self._records.read()
        except FileNotFoundError:
            return set()
        if "running" in known.values():
            known = self._records.update(self._interrupt)
        return {name for name, phase in known.items() if phase == "interrupted"}

    @staticmethod
    def _interrupt(jobs: dict[str, Any]) -> dict[str, Any]:
        return {
            name: "interrupted" if phase == "running" else phase for name, phase in jobs.items()
        }
