"""Adapt the existing enrichment requests and errors to HTTP."""

import re

from flask import jsonify, request
from flask.typing import ResponseReturnValue

from prospectflow.application.use_cases.enrichment import EnrichmentService


def enrich_site(service: EnrichmentService | None) -> ResponseReturnValue:
    """Analisa website: SSL, mobile, velocidade, CMS, problemas."""
    if service is None:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    url = data.get("url", "")
    if not url:
        return jsonify({"erro": "URL nao informada"}), 400
    try:
        resultado = service.provider.analisar_website(url)
        return jsonify(resultado)
    except Exception:
        return jsonify({"erro": "Falha no provedor de enriquecimento"}), 500


def enrich_seo(service: EnrichmentService | None) -> ResponseReturnValue:
    """Analise SEO basica do site."""
    if service is None:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    url = data.get("url", "")
    nome = data.get("nome", "")
    nicho = data.get("nicho", "")
    if not url:
        return jsonify({"erro": "URL nao informada"}), 400
    try:
        resultado = service.provider.analisar_seo(url, nome, nicho)
        return jsonify(resultado)
    except Exception:
        return jsonify({"erro": "Falha no provedor de enriquecimento"}), 500


def enrich_redes(service: EnrichmentService | None) -> ResponseReturnValue:
    """Busca redes sociais da empresa."""
    if service is None:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    nome = data.get("nome", "")
    site = data.get("site", "")
    cidade = data.get("cidade", "")
    try:
        resultado = service.provider.buscar_redes_sociais(nome, site, cidade)
        return jsonify(resultado)
    except Exception:
        return jsonify({"erro": "Falha no provedor de enriquecimento"}), 500


def enrich_emails(service: EnrichmentService | None) -> ResponseReturnValue:
    """Extrai emails do site da empresa."""
    if service is None:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    url = data.get("url", "")
    if not url:
        return jsonify({"erro": "URL nao informada"}), 400
    try:
        emails = service.provider.extrair_emails_do_site(url)
        return jsonify({"emails": emails, "total": len(emails)})
    except Exception:
        return jsonify({"erro": "Falha no provedor de enriquecimento"}), 500


def enrich_telefone(service: EnrichmentService | None) -> ResponseReturnValue:
    """Busca informacoes de um numero de telefone."""
    if service is None:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    numero = data.get("numero", "")
    if not numero:
        return jsonify({"erro": "Numero nao informado"}), 400
    try:
        resultado = service.provider.buscar_dono_telefone(numero)
        return jsonify(resultado)
    except Exception:
        return jsonify({"erro": "Falha no provedor de enriquecimento"}), 500


def enrich_cnpj_route(service: EnrichmentService | None) -> ResponseReturnValue:
    """Busca dados completos de um CNPJ (tenta 3 APIs)."""
    if service is None:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    cnpj = re.sub(r"\D", "", data.get("cnpj", ""))
    if len(cnpj) != 14:
        return jsonify({"erro": "CNPJ invalido (precisa ter 14 digitos)"}), 400
    try:
        resultado = service.provider.enriquecer_cnpj(cnpj)
        if not resultado:
            return jsonify({"erro": "CNPJ nao encontrado em nenhuma das APIs"}), 404
        return jsonify(resultado)
    except Exception:
        return jsonify({"erro": "Falha no provedor de enriquecimento"}), 500


def enrich_score(service: EnrichmentService | None) -> ResponseReturnValue:
    """Calcula score de oportunidade de um lead."""
    if service is None:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    lead = data.get("lead", {})
    try:
        return jsonify(service.score(lead))
    except Exception:
        return jsonify({"erro": "Falha no provedor de enriquecimento"}), 500


def enrich_completo(service: EnrichmentService | None) -> ResponseReturnValue:
    """Enriquecimento completo de um lead."""
    if service is None:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    lead = data.get("lead", {})
    opcoes = data.get(
        "opcoes", {"site": True, "seo": True, "redes": True, "emails": True, "score": True}
    )

    try:
        return jsonify(service.complete(lead, opcoes))
    except Exception:
        return jsonify({"erro": "Falha no provedor de enriquecimento"}), 500
