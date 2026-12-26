"""Encode a workspace event feed as Server-Sent Events."""

import json
from collections.abc import Callable, Generator, Iterable, Iterator
from contextlib import AbstractContextManager, closing

from flask import Response

from prospectflow.application.ports.events import EventSource
from prospectflow.application.use_cases.events import event_feed
from prospectflow.domain.events import Event


def event_response(
    source: EventSource,
    publication_lock: AbstractContextManager[object],
    initial: Callable[[], Iterable[Event]],
) -> Response:
    def generate() -> Generator[str, None, None]:
        with closing(event_feed(source, publication_lock, initial)) as events:
            for event in events:
                if event is None:
                    yield 'data: {"type":"ping"}\n\n'
                else:
                    data = dict(event)
                    sequence = data.pop("_sse_id", None)
                    identifier = f"id: {sequence}\n" if sequence is not None else ""
                    yield f"{identifier}data: {json.dumps(data)}\n\n"

    body: Iterator[str] = generate()
    return Response(
        body,
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
