"""Present existing conversation history and manage local agent settings."""

import re
from collections.abc import Callable, Mapping
from typing import Any

from prospectflow.application.ports.records import Records

DEFAULTS = {
    "nome_agente": "Consultor Digital",
    "empresa": "Agencia de Sites",
    "objetivo": "Agendar uma conversa rapida de 15-20 minutos",
    "servicos": (
        "Sites profissionais personalizados e rapidos\n"
        "Aparecer no Google (SEO local)\n"
        "Funil de captacao de clientes online\n"
        "Landing pages para campanhas\n"
        "Gestao de presenca digital"
    ),
    "regras_extras": "",
    "system_prompt_custom": "",
}


class ConversationRecords:
    def __init__(self, settings: Records, history: Records) -> None:
        self._settings = settings
        self._history = history

    def configuration(self) -> dict[str, Any]:
        config: dict[str, Any] = dict(DEFAULTS)
        try:
            config.update(self._settings.read())
        except Exception:
            pass
        return config

    def update_configuration(self, changes: Mapping[str, Any]) -> dict[str, Any]:
        def apply(stored: dict[str, Any]) -> dict[str, Any]:
            config: dict[str, Any] = dict(DEFAULTS)
            config.update(stored)
            for key in DEFAULTS:
                if key in changes:
                    config[key] = str(changes[key])
            return config

        return self._settings.update(apply)

    def history(self, sent_log: Callable[[], Mapping[str, Any]]) -> dict[str, Any]:
        try:
            records = self._history.read()
        except Exception:
            return {"conversas": [], "total": 0}
        contacts = {}
        for number, entry in sent_log().get("whatsapp", {}).items():
            digits = re.sub(r"\D", "", number)
            if not digits.startswith("55"):
                digits = "55" + digits
            contacts[digits] = entry if isinstance(entry, dict) else {}

        conversations = []
        for number, record in records.items():
            contact = contacts.get(number, {})
            messages = record.get("mensagens", [])
            conversations.append(
                {
                    "numero": number,
                    "nome": contact.get("nome") or number,
                    "nicho": contact.get("nicho", ""),
                    "cidade": contact.get("cidade", ""),
                    "status": record.get("status", "ativo"),
                    "total_nos": sum(1 for message in messages if message["de"] == "nos"),
                    "total_eles": sum(1 for message in messages if message["de"] == "eles"),
                    "ultima_ts": record.get("ultima_resposta_ts", ""),
                    "ultima_msg": messages[-1]["texto"][:120] if messages else "",
                    "ultima_de": messages[-1]["de"] if messages else "",
                }
            )
        conversations.sort(key=lambda entry: entry["ultima_ts"], reverse=True)
        return {"conversas": conversations, "total": len(conversations)}
