"""Serve conversation configuration and history."""

from collections.abc import Callable, Mapping
from typing import Any

from flask import jsonify, request
from flask.typing import ResponseReturnValue

from prospectflow.application.use_cases.conversations import ConversationRecords


def configuration(
    service: ConversationRecords, apply_configuration: Callable[[dict[str, Any]], None]
) -> ResponseReturnValue:
    if request.method == "GET":
        return jsonify(service.configuration())
    try:
        config = service.update_configuration(request.json or {})
    except (OSError, ValueError):
        return jsonify({"error": "Configuracao indisponivel"}), 503
    apply_configuration(config)
    return jsonify({"ok": True})


def history(
    service: ConversationRecords, sent_log: Callable[[], Mapping[str, Any]]
) -> ResponseReturnValue:
    try:
        return jsonify(service.history(sent_log))
    except (OSError, ValueError):
        return jsonify({"error": "Historico indisponivel"}), 503
