"""Lead identity and the existing CRM workflow."""

import re
from typing import TypedDict

CRM_STATUSES = (
    "prospectado",
    "contatado",
    "interessado",
    "proposta_enviada",
    "fechado",
    "perdido",
)
DEFAULT_STATUS = CRM_STATUSES[0]


class WorkbookLead(TypedDict):
    nome: str
    nicho: str
    cidade: str
    wpp: str
    email: str
    site: str
    prioridade: str
    arquivo: str


def lead_id(whatsapp: str, email: str) -> str:
    return re.sub(r"\D", "", whatsapp) if whatsapp else email.lower()
