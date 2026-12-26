"""Wire the optional installed enrichment provider."""

from typing import cast

from prospectflow.application.ports.enrichment import EnrichmentProvider
from prospectflow.application.use_cases.enrichment import EnrichmentService


def build_enrichment() -> EnrichmentService | None:
    try:
        from prospectflow.infrastructure.providers import enrichment
    except Exception as error:
        print(f"[warn] core/enricher nao carregado: {error}")
        return None
    return EnrichmentService(cast(EnrichmentProvider, enrichment))
