"""Filter the lead catalog and preserve the existing pagination model."""

import re
from collections.abc import Callable, Iterable, Sequence

from prospectflow.application.ports.catalog import CatalogSource
from prospectflow.domain.catalog import CatalogFacets, CatalogLead, CatalogPage, CatalogQuery


class CatalogService:
    def __init__(self, source: CatalogSource, sent_numbers: Callable[[], Iterable[str]]) -> None:
        self._source = source
        self._sent_numbers = sent_numbers

    def page(self, query: CatalogQuery) -> CatalogPage:
        sent = set(self._sent_numbers())
        leads: list[CatalogLead] = []
        for row in self._source.leads():
            number = re.sub(r"\D", "", row.wpp)
            if number and not number.startswith("55"):
                number = "55" + number
            sent_before = (bool(number) and number in sent) or "enviado" in row.status.lower()
            lead: CatalogLead = {
                "nome": row.nome,
                "nicho": row.nicho,
                "cidade": row.cidade,
                "prio": row.prio,
                "email": row.email,
                "wpp": row.wpp,
                "tipo_tel": row.tipo_tel,
                "wa_stat": row.wa_stat,
                "status": row.status,
                "enviado": sent_before,
                "arquivo": row.arquivo,
            }
            if query.matches(lead):
                leads.append(lead)
        start = (query.page - 1) * query.per
        return {
            "leads": leads[start : start + query.per],
            "total": len(leads),
            "page": query.page,
            "per": query.per,
            "pages": max(1, (len(leads) + query.per - 1) // query.per),
        }

    def facets(self, filenames: Sequence[str]) -> CatalogFacets:
        return self._source.facets(filenames)
