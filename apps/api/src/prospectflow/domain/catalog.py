"""Lead catalog records, query filters and pagination."""

from dataclasses import dataclass
from typing import TypedDict


@dataclass(frozen=True)
class LeadRecord:
    nome: str
    nicho: str
    cidade: str
    prio: str
    email: str
    wpp: str
    tipo_tel: str
    wa_stat: str
    status: str
    arquivo: str


class CatalogLead(TypedDict):
    nome: str
    nicho: str
    cidade: str
    prio: str
    email: str
    wpp: str
    tipo_tel: str
    wa_stat: str
    status: str
    enviado: bool
    arquivo: str


@dataclass(frozen=True)
class CatalogQuery:
    nicho: str = ""
    cidade: str = ""
    prio: str = ""
    status: str = ""
    tipo_tel: str = ""
    page: int = 1
    per: int = 50

    def matches(self, lead: CatalogLead) -> bool:
        return (
            self.nicho in lead["nicho"].lower()
            and self.cidade in lead["cidade"].lower()
            and self.prio in lead["prio"]
            and (not self.tipo_tel or self.tipo_tel == lead["tipo_tel"].lower())
            and (self.status != "enviado" or lead["enviado"])
            and (self.status != "nao_enviado" or not lead["enviado"])
        )


class CatalogPage(TypedDict):
    leads: list[CatalogLead]
    total: int
    page: int
    per: int
    pages: int


class CatalogFacets(TypedDict):
    nichos: list[str]
    cidades: list[str]
    prioridades: list[str]
