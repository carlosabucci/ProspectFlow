"""Wire existing workspace data to outreach and conversation use cases."""

from pathlib import Path

from prospectflow.application.use_cases.conversations import ConversationRecords
from prospectflow.application.use_cases.outreach import OutreachLog
from prospectflow.infrastructure.storage.records import JsonRecords


def build_conversation_records(directory: Path) -> ConversationRecords:
    return ConversationRecords(
        JsonRecords(directory / "agente_config.json"),
        JsonRecords(directory / "conversa_historico.json"),
    )


def build_outreach_log(path: Path) -> OutreachLog:
    return OutreachLog(JsonRecords(path))
