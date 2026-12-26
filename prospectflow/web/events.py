"""Manage the response lifecycle for local Server-Sent Events."""

import json
from collections.abc import Iterable, Iterator, Mapping
from queue import Empty, Queue
from typing import Any

from flask import Response


def _event(message: Mapping[str, Any]) -> str:
    return f"data: {json.dumps(dict(message))}\n\n"


def event_response(
    subscribers: list[Queue[Mapping[str, Any]]],
    init: Mapping[str, Any],
    history: Iterable[Mapping[str, Any]],
) -> Response:
    def generate() -> Iterator[str]:
        subscription: Queue[Mapping[str, Any]] = Queue()
        subscribers.append(subscription)
        try:
            yield _event(init)
            for item in history:
                yield _event(item)
            while True:
                try:
                    yield _event(subscription.get(timeout=25))
                except Empty:
                    yield 'data: {"type":"ping"}\n\n'
        finally:
            try:
                subscribers.remove(subscription)
            except ValueError:
                pass

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
