"""Use the existing process-local subscriber queues."""

from collections.abc import Iterator
from contextlib import contextmanager
from queue import Empty, Queue

from prospectflow.application.ports.events import EventInbox
from prospectflow.domain.events import Event


class QueueInbox:
    def __init__(self, queue: Queue[Event]) -> None:
        self._queue = queue

    def receive(self, timeout: float) -> Event | None:
        try:
            return self._queue.get(timeout=timeout)
        except Empty:
            return None


class QueueEventSource:
    def __init__(self, subscribers: list[Queue[Event]]) -> None:
        self._subscribers = subscribers

    @contextmanager
    def subscribe(self) -> Iterator[EventInbox]:
        subscription: Queue[Event] = Queue()
        self._subscribers.append(subscription)
        try:
            yield QueueInbox(subscription)
        finally:
            try:
                self._subscribers.remove(subscription)
            except ValueError:
                pass
