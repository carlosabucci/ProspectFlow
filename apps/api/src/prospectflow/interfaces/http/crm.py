"""Translate the existing CRM HTTP payloads into application calls."""

from flask import current_app, jsonify, request
from flask.typing import ResponseReturnValue

from prospectflow.application.ports.crm import CRMStorageError
from prospectflow.application.use_cases.crm import CRMService
from prospectflow.domain.crm import CRM_STATUSES, DEFAULT_STATUS


def get_board(service: CRMService) -> ResponseReturnValue:
    try:
        return jsonify(service.board())
    except CRMStorageError:
        current_app.logger.warning("CRM state could not be loaded")
        return jsonify({"error": "Não foi possível ler o estado do CRM"}), 503


def update_status(service: CRMService) -> ResponseReturnValue:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Dados do CRM inválidos"}), 400
    key = data.get("id", "")
    status = data.get("status", DEFAULT_STATUS)
    notes = data.get("notas", "")
    if not isinstance(key, str) or not key.strip() or not isinstance(notes, str):
        return jsonify({"error": "Lead ou nota inválida"}), 400
    if status not in CRM_STATUSES:
        return jsonify({"error": "Status invalido"}), 400
    try:
        service.update(key, status, notes)
    except CRMStorageError:
        current_app.logger.warning("CRM state could not be updated")
        return jsonify({"error": "Não foi possível salvar o estado do CRM"}), 503
    return jsonify({"ok": True})
