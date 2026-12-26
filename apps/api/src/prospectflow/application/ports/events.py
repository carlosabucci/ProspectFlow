"""Subscribe to events without requiring HTTP or a concrete queue."""

from contextlib import AbstractContextManager
from typing import Protocol

from prospectflow.domain.events import Event


class EventInbox(Protocol):
    def receive(self, timeout: float) -> Event | None: ...


class EventSource(Protocol):
    def subscribe(self) -> AbstractContextManager[EventInbox]: ...
