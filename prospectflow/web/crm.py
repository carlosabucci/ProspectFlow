"""HTTP adapter for the existing local lead board and status API."""

import re
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import current_app, jsonify, request
from flask.typing import ResponseReturnValue

from prospectflow.storage import crm_state


def get_board(
    leads_dir: Path, crm_path: Path, read_legacy_send_log: Callable[[], object]
) -> ResponseReturnValue:
    """Retorna todos os leads com status CRM."""
    import openpyxl as _opx

    try:
        crm_data = crm_state.load_status(crm_path)
    except crm_state.CRMStorageError:
        current_app.logger.warning("CRM state could not be loaded")
        return jsonify({"error": "Não foi possível ler o estado do CRM"}), 503
    read_legacy_send_log()

    leads = []
    arquivos = list(sorted(leads_dir.glob("*.xlsx"), key=lambda x: x.stat().st_mtime, reverse=True))

    for path in arquivos[:20]:
        try:
            wb = _opx.load_workbook(str(path), read_only=True, data_only=True)
            ws = wb["Leads"]
            hdrs = {ws.cell(1, c).value: c for c in range(1, ws.max_column + 1)}
            col_nome = hdrs.get("Nome", 1)
            col_nicho = hdrs.get("Nicho", 2)
            col_cidade = hdrs.get("Cidade", 3)
            col_wpp = hdrs.get("WhatsApp", 11)
            col_email = hdrs.get("Email", 10)
            col_site = hdrs.get("Site", 5)
            col_prio = hdrs.get("Prioridade", 7)

            for row in range(2, min(ws.max_row + 1, 100)):
                nome = ws.cell(row, col_nome).value
                if not nome:
                    continue
                wpp = str(ws.cell(row, col_wpp).value or "")
                email = str(ws.cell(row, col_email).value or "")
                chave = re.sub(r"\D", "", wpp) if wpp else email.lower()
                crm_entry = crm_data.get(chave, {})

                leads.append(
                    {
                        "id": chave,
                        "nome": str(nome),
                        "nicho": str(ws.cell(row, col_nicho).value or ""),
                        "cidade": str(ws.cell(row, col_cidade).value or ""),
                        "wpp": wpp,
                        "email": email,
                        "site": str(ws.cell(row, col_site).value or "") if col_site else "",
                        "prioridade": str(ws.cell(row, col_prio).value or ""),
                        "arquivo": path.name,
                        "status": crm_entry.get("status", "prospectado"),
                        "notas": crm_entry.get("notas", ""),
                        "ultima_atualizacao": crm_entry.get("ultima_atualizacao", ""),
                    }
                )
            wb.close()
        except Exception:
            pass

    kanban: dict[str, list[dict[str, Any]]] = {
        "prospectado": [],
        "contatado": [],
        "interessado": [],
        "proposta_enviada": [],
        "fechado": [],
        "perdido": [],
    }
    for lead in leads:
        kanban.setdefault(lead["status"], []).append(lead)

    return jsonify({"leads": leads, "kanban": kanban, "total": len(leads)})


def update_status(crm_path: Path) -> ResponseReturnValue:
    """Atualiza status de um lead no CRM."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Dados do CRM inválidos"}), 400
    lead_id = data.get("id", "")
    status = data.get("status", "prospectado")
    notas = data.get("notas", "")
    if not isinstance(lead_id, str) or not lead_id.strip() or not isinstance(notas, str):
        return jsonify({"error": "Lead ou nota inválida"}), 400

    valid_statuses = [
        "prospectado",
        "contatado",
        "interessado",
        "proposta_enviada",
        "fechado",
        "perdido",
    ]
    if status not in valid_statuses:
        return jsonify({"error": "Status invalido"}), 400

    try:
        crm_state.update_status(
            crm_path,
            lead_id,
            {
                "status": status,
                "notas": notas,
                "ultima_atualizacao": datetime.now().strftime("%d/%m/%Y %H:%M"),
            },
        )
    except crm_state.CRMStorageError:
        current_app.logger.warning("CRM state could not be updated")
        return jsonify({"error": "Não foi possível salvar o estado do CRM"}), 503
    return jsonify({"ok": True})
