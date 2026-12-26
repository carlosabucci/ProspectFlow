"""Replay the initial snapshot and recent history before listening live."""

from collections.abc import Generator, Iterable

from prospectflow.application.ports.events import EventSource
from prospectflow.domain.events import Event


def event_feed(
    source: EventSource, initial: Event, history: Iterable[Event]
) -> Generator[Event | None, None, None]:
    with source.subscribe() as inbox:
        yield initial
        yield from history
        while True:
            yield inbox.receive(timeout=25)
