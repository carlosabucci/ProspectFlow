"""Use the existing process-local subscriber queues."""

from collections import deque
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from queue import Empty, Queue
from uuid import uuid4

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


class ReplayWindow:
    """A bounded journal for one live stream, with a new epoch on process restart."""

    def __init__(self, *, capacity: int = 1000) -> None:
        self._epoch = uuid4().hex
        self._serial = 0
        self._events: deque[tuple[int, Event]] = deque(maxlen=capacity)

    def _cursor(self) -> str:
        return f"{self._epoch}:{self._serial}"

    def append(self, event: Event) -> Event:
        self._serial += 1
        framed = {**event, "_sse_id": self._cursor()}
        self._events.append((self._serial, framed))
        return framed

    def initial(self, cursor: str, snapshot: Event, history: Sequence[Event]) -> list[Event]:
        epoch, _, raw_serial = cursor.partition(":")
        if (
            epoch == self._epoch
            and raw_serial.isascii()
            and raw_serial.isdecimal()
            and len(raw_serial) <= 20
        ):
            serial = int(raw_serial)
            lower = self._events[0][0] - 1 if self._events else self._serial
            if lower <= serial <= self._serial:
                return [event for index, event in self._events if index > serial]
        frames = [snapshot, *history]
        frames[-1] = {**frames[-1], "_sse_id": self._cursor()}
        return frames
