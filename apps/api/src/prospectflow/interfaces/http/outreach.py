"""Serve the existing outreach history payload."""

from datetime import date

from flask import Response, jsonify

from prospectflow.application.use_cases.outreach import OutreachLog, outreach_history


def history(service: OutreachLog) -> Response:
    return jsonify(outreach_history(service.read(), date.today()))
