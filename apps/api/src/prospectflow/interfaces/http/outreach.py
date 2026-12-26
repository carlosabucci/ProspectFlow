"""Serve the existing outreach history payload."""

from datetime import date

from flask import jsonify
from flask.typing import ResponseReturnValue

from prospectflow.application.use_cases.outreach import OutreachLog, outreach_history


def history(service: OutreachLog) -> ResponseReturnValue:
    try:
        return jsonify(outreach_history(service.read(), date.today()))
    except (OSError, ValueError):
        return jsonify({"error": "Registro de envios indisponivel"}), 503
