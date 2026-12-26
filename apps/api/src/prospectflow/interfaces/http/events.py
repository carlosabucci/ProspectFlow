"""Encode a workspace event feed as Server-Sent Events."""

import json
from collections.abc import Generator, Iterable, Iterator
from contextlib import closing

from flask import Response

from prospectflow.application.ports.events import EventSource
from prospectflow.application.use_cases.events import event_feed
from prospectflow.domain.events import Event


def event_response(source: EventSource, initial: Event, history: Iterable[Event]) -> Response:
    def generate() -> Generator[str, None, None]:
        with closing(event_feed(source, initial, history)) as events:
            for event in events:
                if event is None:
                    yield 'data: {"type":"ping"}\n\n'
                else:
                    yield f"data: {json.dumps(dict(event))}\n\n"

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
