"""Translate the existing catalog query strings and responses."""

from flask import Response, jsonify, request
from flask.typing import ResponseReturnValue

from prospectflow.application.use_cases.catalog import CatalogService
from prospectflow.domain.catalog import CatalogQuery


def central(service: CatalogService) -> ResponseReturnValue:
    try:
        page = int(request.args.get("page", "1"))
        per = int(request.args.get("per", "50"))
        if page < 1 or per < 1:
            raise ValueError("Pagination values must be positive")
    except ValueError:
        return jsonify({"error": "Página e tamanho da página devem ser inteiros positivos"}), 400
    return jsonify(
        service.page(
            CatalogQuery(
                nicho=request.args.get("nicho", "").lower(),
                cidade=request.args.get("cidade", "").lower(),
                prio=request.args.get("prio", ""),
                status=request.args.get("status", ""),
                tipo_tel=request.args.get("tipo_tel", ""),
                page=page,
                per=per,
            )
        )
    )


def facets(service: CatalogService) -> Response:
    return jsonify(service.facets(request.args.getlist("arquivo")))
