"""Serve workbook metadata, previews, and download responses over Flask."""

from flask import Response, jsonify, send_file
from flask.typing import ResponseReturnValue

from prospectflow.application.use_cases.workbooks import WorkbookService


def list_leads(service: WorkbookService) -> Response:
    return jsonify({"files": service.list()})


def preview_lead(service: WorkbookService, filename: str) -> ResponseReturnValue:
    try:
        preview = service.preview(filename)
    except Exception:
        return jsonify({"error": "Nao foi possivel abrir a planilha"}), 500
    if preview is None:
        return jsonify({"error": "Nao encontrado"}), 404
    return jsonify(preview)


def download_lead(service: WorkbookService, filename: str) -> ResponseReturnValue:
    download = service.download(filename)
    if download is None:
        return jsonify({"error": "Nao encontrado"}), 404
    path, name = download
    return send_file(str(path), as_attachment=True, download_name=name)
