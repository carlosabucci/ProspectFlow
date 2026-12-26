"""Subscribe and take a replay snapshot inside a single publication boundary."""

from collections.abc import Callable, Generator, Iterable
from contextlib import AbstractContextManager, ExitStack

from prospectflow.application.ports.events import EventSource
from prospectflow.domain.events import Event


def event_feed(
    source: EventSource,
    publication_lock: AbstractContextManager[object],
    initial: Callable[[], Iterable[Event]],
) -> Generator[Event | None, None, None]:
    with ExitStack() as stack:
        with publication_lock:
            inbox = stack.enter_context(source.subscribe())
            snapshot = tuple(initial())
        if not snapshot:
            yield None
        yield from snapshot
        while True:
            yield inbox.receive(timeout=25)
