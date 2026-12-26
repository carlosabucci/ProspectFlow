"""Compose enrichment results while keeping the existing response keys."""

from collections.abc import Mapping
from typing import Any

from prospectflow.application.ports.enrichment import EnrichmentProvider
from prospectflow.domain.prospecting.scoring import Score, calcular_score_oportunidade


class EnrichmentService:
    def __init__(self, provider: EnrichmentProvider) -> None:
        self.provider = provider

    def score(self, lead: dict[str, Any]) -> Score:
        site = lead.get("website", lead.get("site", ""))
        if site:
            lead["_analise_site"] = self.provider.analisar_website(site)
            lead["_seo"] = self.provider.analisar_seo(
                site, lead.get("nome", ""), lead.get("nicho", "")
            )
        return calcular_score_oportunidade(lead)

    def complete(self, lead: Mapping[str, Any], options: Mapping[str, Any]) -> dict[str, Any]:
        site = lead.get("website", lead.get("site", ""))
        name = lead.get("nome", "")
        niche = lead.get("nicho", "")
        result = dict(lead)
        if options.get("site") and site:
            result["analise_site"] = self.provider.analisar_website(site)
        if options.get("seo") and site:
            result["seo"] = self.provider.analisar_seo(site, name, niche)
        if options.get("redes"):
            result["redes_sociais"] = self.provider.buscar_redes_sociais(name, site)
        if options.get("emails") and site:
            result["emails_encontrados"] = self.provider.extrair_emails_do_site(site)
        if options.get("score"):
            score_input = dict(lead)
            for public, internal in (
                ("analise_site", "_analise_site"),
                ("seo", "_seo"),
                ("redes_sociais", "_redes"),
            ):
                if public in result:
                    score_input[internal] = result[public]
            result["score"] = calcular_score_oportunidade(score_input)
        return result
