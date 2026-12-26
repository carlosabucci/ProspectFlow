"""Serve conversation configuration and history."""

from collections.abc import Callable, Mapping
from typing import Any

from flask import Response, jsonify, request

from prospectflow.application.use_cases.conversations import ConversationRecords


def configuration(
    service: ConversationRecords, apply_configuration: Callable[[dict[str, Any]], None]
) -> Response:
    if request.method == "GET":
        return jsonify(service.configuration())
    config = service.update_configuration(request.json or {})
    apply_configuration(config)
    return jsonify({"ok": True})


def history(service: ConversationRecords, sent_log: Callable[[], Mapping[str, Any]]) -> Response:
    return jsonify(service.history(sent_log))
