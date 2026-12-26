"""Run the legacy outreach loop using the same providers and workspace files."""

import importlib.util
import random
import re
import threading
import time
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

from prospectflow.domain.prospecting.contact import classificar_telefone
from prospectflow.infrastructure.excel.workbooks import outreach_workbook
from prospectflow.infrastructure.providers.whatsapp_sender import PlaywrightWASender
from prospectflow.infrastructure.storage.atomic import save_workbook


def run_outreach(
    params: dict,
    *,
    workspace: Path,
    code_root: Path,
    leads_dir: Path,
    project_names: dict,
    project_urls: dict,
    conversation_state: dict,
    state: dict,
    log: Callable,
    notify: Callable,
    load_sent: Callable,
    save_sent: Callable,
    run_conversation: Callable,
    notify_conversation: Callable,
):
    import base64
    from email.mime.text import MIMEText

    files          = params["files"]
    channels       = params["channels"]
    project        = params["project"]
    priorities     = params["priorities"]
    max_sends      = params["max_sends"]
    templates      = params["templates"]
    limite_diario  = params.get("limite_diario",  50)
    delay_min      = params.get("delay_min",       20)
    delay_max      = params.get("delay_max",       45)
    pausa_a_cada   = params.get("pausa_a_cada",    10)
    pausa_duracao  = params.get("pausa_duracao",  300)
    nichos_filtro  = [n.lower() for n in params.get("nichos_filtro",  [])]
    cidades_filtro = [c.lower() for c in params.get("cidades_filtro", [])]

    envios_log = load_sent()
    ja_enviados_wa    = set(envios_log.get("whatsapp", {}).keys())
    ja_enviados_email = set(envios_log.get("email",    {}).keys())

    hoje_str = date.today().strftime("%Y-%m-%d")

    def _ts_de_entrada(v) -> str:
        if isinstance(v, dict):
            return str(v.get("ts", ""))
        return str(v)

    enviados_hoje = sum(
        1 for v in envios_log.get("whatsapp", {}).values()
        if _ts_de_entrada(v).startswith(hoje_str)
    )
    state["rate"]["enviados_hoje"] = enviados_hoje
    notify({"type": "rate", "data": dict(state["rate"])})

    if enviados_hoje >= limite_diario:
        log(
            f"Limite diario atingido ({enviados_hoje}/{limite_diario} msgs). "
            f"Aguarde ate amanha para continuar.", "error")
        state["running"] = False
        notify({"type": "running", "data": False})
        return

    log(
        f"Anti-ban: {enviados_hoje}/{limite_diario} msgs hoje | "
        f"delay {delay_min}-{delay_max}s | pausa {pausa_duracao//60}min a cada {pausa_a_cada} msgs",
        "info")

    envios_sessao_wa = 0

    def _registrar_envio(canal: str, chave: str, nome: str = "", nicho: str = "", cidade: str = ""):
        nonlocal enviados_hoje, envios_sessao_wa
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        entrada = {"ts": ts, "nome": nome, "nicho": nicho, "cidade": cidade}
        envios_log.setdefault(canal, {})[chave] = entrada
        if canal == "whatsapp":
            ja_enviados_wa.add(chave)
            enviados_hoje     += 1
            envios_sessao_wa  += 1
            state["rate"]["enviados_hoje"] = enviados_hoje
            notify({"type": "rate", "data": dict(state["rate"])})
        else:
            ja_enviados_email.add(chave)
        try:
            save_sent(envios_log)
        except (OSError, ValueError):
            state["should_stop"] = True
            state["persistence_failed"] = True
            log("Nao foi possivel registrar o envio. O job foi interrompido.", "error")
            return False
        return True

    def _aplicar_rate_limit_pos_wa():
        nonlocal envios_sessao_wa

        if enviados_hoje >= limite_diario:
            log(
                f"Limite diario atingido ({enviados_hoje}/{limite_diario}). "
                f"Parando para proteger seu numero.", "error")
            state["should_stop"] = True
            return

        if pausa_a_cada > 0 and envios_sessao_wa > 0 and envios_sessao_wa % pausa_a_cada == 0:
            fim = time.time() + pausa_duracao
            fim_str = datetime.fromtimestamp(fim).strftime("%H:%M:%S")
            state["rate"]["pausando_ate"] = fim_str
            notify({"type": "rate", "data": dict(state["rate"])})
            log(
                f"Pausa de {pausa_duracao//60}min apos {envios_sessao_wa} msgs "
                f"(anti-ban) — retorna as {fim_str}", "warn")
            while time.time() < fim:
                if state["should_stop"]:
                    break
                time.sleep(5)
            state["rate"]["pausando_ate"] = ""
            notify({"type": "rate", "data": dict(state["rate"])})
            if not state["should_stop"]:
                log("Pausa terminada — retomando envios.", "info")
            return

        delay = random.uniform(delay_min, delay_max)
        log(f"Aguardando {delay:.0f}s (anti-ban)...", "dim")
        time.sleep(delay)

    if project == "both":
        proj_url  = f"{project_urls['xiiter']} | {project_urls['inserth']}"
        proj_name = "Xiiter / Inserth"
    else:
        proj_url  = project_urls.get(project, project_urls["xiiter"])
        proj_name = project_names.get(project, "Xiiter")

    do_email    = "email"    in channels
    do_whatsapp = "whatsapp" in channels

    wa_sender = None
    pywhatkit = None

    if do_whatsapp:
        try:
            import playwright  # noqa: F401
            wa_sender = PlaywrightWASender(workspace, log_fn=log)
            if not wa_sender.iniciar():
                wa_sender = None
        except ImportError:
            pass

        if wa_sender is None:
            try:
                import pywhatkit as pwk
                pywhatkit = pwk
                log("pywhatkit carregado (fallback — sem verificacao real).", "warn")
            except ImportError:
                log("Nenhum cliente WA disponivel.", "warn")
                do_whatsapp = False
        else:
            log("Playwright WA pronto.", "success")

    gmail_service    = None
    gmail_remetente  = ""
    if do_email:
        try:
            spec = importlib.util.spec_from_file_location("enviar", code_root / "core" / "email_sender.py")
            mod  = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            gmail_service, gmail_remetente = mod.autenticar_gmail()
            log(f"Gmail: {gmail_remetente}", "success")
        except Exception:
            log(f"Erro Gmail", "error")
            do_email = False

    if not do_email and not do_whatsapp:
        log("Nenhum canal disponivel. Abortando.", "error")
        state["running"] = False
        notify({"type":"running","data":False})
        return

    total_enviados = 0

    def _fmt_msg(template: str, nome: str, nicho: str, cidade: str) -> str:
        return (template
                .replace("{nome}",    nome)
                .replace("{nicho}",   nicho)
                .replace("{cidade}",  cidade)
                .replace("{projeto}", proj_name)
                .replace("{url}",     proj_url))

    for filepath_str in files:
        if state["should_stop"]: break

        path = outreach_workbook(filepath_str, leads_dir, workspace)
        if path is None:
            log("Planilha indisponivel no workspace", "warn"); continue

        log(f"{path.name}", "info")
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill
            wb = openpyxl.load_workbook(str(path))
            ws = wb["Leads"]
        except Exception:
            log(f"Erro abrindo {path.name}", "error"); continue

        hdrs = {ws.cell(1, c).value: c for c in range(1, ws.max_column + 1)}
        col_nome      = hdrs.get("Nome",       1)
        col_nicho     = hdrs.get("Nicho",      2)
        col_cidade    = hdrs.get("Cidade",     3)
        col_email     = hdrs.get("Email",      10)
        col_wpp       = hdrs.get("WhatsApp",   11)
        col_prio      = hdrs.get("Prioridade", 7)
        col_senvio    = hdrs.get("Status Envio", None)
        col_tipo_tel  = hdrs.get("Tipo Tel",   None)
        col_wa_status = hdrs.get("WA Status",  None)

        if not col_senvio:
            col_senvio = ws.max_column + 1
            cell = ws.cell(1, col_senvio, value="Status Envio")
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", start_color="1F4E79")

        for row in range(2, ws.max_row + 1):
            if state["should_stop"] or total_enviados >= max_sends: break
            nome = ws.cell(row, col_nome).value
            if not nome: continue
            prio = ws.cell(row, col_prio).value or ""
            if not any(p in prio for p in priorities): continue

            nicho_row  = str(ws.cell(row, col_nicho ).value or "").lower()
            cidade_row = str(ws.cell(row, col_cidade).value or "").lower()
            if nichos_filtro  and not any(n in nicho_row  for n in nichos_filtro):  continue
            if cidades_filtro and not any(c in cidade_row for c in cidades_filtro): continue

            status_env = str(ws.cell(row, col_senvio).value or "").lower()
            if "enviado" in status_env:
                continue

            email_dest = str(ws.cell(row, col_email).value or "").strip()
            wpp_raw    = str(ws.cell(row, col_wpp).value   or "").strip()
            nicho      = str(ws.cell(row, col_nicho).value  or "")
            cidade     = str(ws.cell(row, col_cidade).value or "")
            nome_str   = str(nome)

            num_digits = re.sub(r"\D", "", wpp_raw)
            if num_digits and not num_digits.startswith("55"):
                num_digits = "55" + num_digits
            num_intl = ("+" + num_digits) if num_digits else ""

            if col_tipo_tel:
                tipo_tel = str(ws.cell(row, col_tipo_tel).value or "").lower()
            else:
                tipo_tel = classificar_telefone(wpp_raw) if wpp_raw else "desconhecido"
            wa_status = str(ws.cell(row, col_wa_status).value or "").lower() if col_wa_status else ""

            state["stats"]["total"] += 1
            notify({"type":"stats","data":dict(state["stats"])})

            sent_ch = []

            if do_email and email_dest and "@" in email_dest:
                email_key = email_dest.lower()
                if email_key in ja_enviados_email:
                    log(f"Email ja enviado anteriormente: {nome_str}", "dim")
                else:
                    try:
                        subj = _fmt_msg(
                            templates.get("email_subject") or f"Proposta digital para {nome_str}",
                            nome_str, nicho, cidade)
                        body = _fmt_msg(
                            templates.get("email_body") or
                            f"Ola,\n\nVi {nome_str} no Google Maps e quero apresentar o {proj_name}.\n\nAcesse: {proj_url}\n\nPode ser exatamente o que precisam para crescer digitalmente em {cidade}.\n\nQualquer duvida, estou a disposicao.",
                            nome_str, nicho, cidade)
                        msg_mime = MIMEText(body, "plain", "utf-8")
                        msg_mime["to"] = email_dest
                        msg_mime["from"] = gmail_remetente
                        msg_mime["subject"] = subj
                        raw = base64.urlsafe_b64encode(msg_mime.as_bytes()).decode()
                        gmail_service.users().messages().send(userId="me", body={"raw": raw}).execute()
                        sent_ch.append("email")
                        state["stats"]["emails"] += 1
                        log(f"Email {nome_str} -> {email_dest}", "success")
                        if not _registrar_envio("email", email_key, nome=nome_str, nicho=nicho, cidade=cidade):
                            break
                        time.sleep(3 + random.uniform(0, 2))
                    except Exception:
                        log(f"Erro Email ({nome_str})", "error")
                        state["stats"]["errors"] += 1

            if do_whatsapp and num_intl:
                wa_key = num_digits

                if wa_key in ja_enviados_wa:
                    log(f"WA ja enviado anteriormente: {nome_str} ({num_intl})", "dim")
                elif tipo_tel == "fixo":
                    log(f"Pulando WA — telefone fixo: {nome_str}", "dim")
                elif wa_status in ("sem_whatsapp", "bot_ignorado", "inacessivel"):
                    log(f"Pulando WA ({wa_status}): {nome_str}", "dim")
                else:
                    wpp_msg = _fmt_msg(
                        templates.get("wpp_body") or
                        f"Ola! Vi o {nome_str} no Google Maps e queria apresentar o {proj_name}. Pode ser muito util para voces: {proj_url}",
                        nome_str, nicho, cidade)

                    if wa_sender:
                        try:
                            res = wa_sender.enviar(num_intl, wpp_msg)

                            if res["ok"]:
                                sent_ch.append("whatsapp")
                                state["stats"]["whatsapp"] += 1
                                aviso = " sem confirmacao visual" if res["motivo"] == "sem_confirmacao_visual" else ""
                                log(f"WA {nome_str} -> {num_intl}{aviso}", "success")
                                if not _registrar_envio("whatsapp", wa_key, nome=nome_str, nicho=nicho, cidade=cidade):
                                    break
                                _aplicar_rate_limit_pos_wa()
                                if state["should_stop"]:
                                    break
                            elif res["motivo"] == "sem_whatsapp":
                                log(f"{nome_str}: numero nao esta no WhatsApp — pulando", "warn")
                                state["stats"]["errors"] += 1
                                if col_wa_status:
                                    ws.cell(row, col_wa_status).value = "sem_whatsapp"
                                    from openpyxl.styles import PatternFill as _PF
                                    ws.cell(row, col_wa_status).fill = _PF("solid", start_color="F8D7DA")
                                try:
                                    save_workbook(path, wb.save)
                                except Exception:
                                    pass
                            else:
                                log(f"WA falhou ({nome_str}): {res['motivo']}", "error")
                                state["stats"]["errors"] += 1
                        except Exception:
                            log(f"WhatsApp Playwright ({nome_str})", "error")
                            state["stats"]["errors"] += 1

                    elif pywhatkit:
                        try:
                            pywhatkit.sendwhatmsg_instantly(
                                phone_no=num_intl, message=wpp_msg,
                                wait_time=15, tab_close=True, close_time=4)
                            sent_ch.append("whatsapp")
                            state["stats"]["whatsapp"] += 1
                            log(f"WA {nome_str} -> {num_intl} (sem verificacao)", "warn")
                            if not _registrar_envio("whatsapp", wa_key, nome=nome_str, nicho=nicho, cidade=cidade):
                                break
                            _aplicar_rate_limit_pos_wa()
                            if state["should_stop"]:
                                break
                        except Exception:
                            log(f"WhatsApp pywhatkit ({nome_str})", "error")
                            state["stats"]["errors"] += 1

            if sent_ch:
                total_enviados += 1
                ts_str = datetime.now().strftime("%d/%m/%Y %H:%M")
                ws.cell(row, col_senvio).value = f"enviado ({', '.join(sent_ch)}) {ts_str}"
                ws.cell(row, col_senvio).fill  = PatternFill("solid", start_color="D4EDDA")

                try:
                    save_workbook(path, wb.save)
                except Exception:
                    log(f"Erro ao salvar {path.name}", "warn")

                pct = int(total_enviados / max(max_sends, 1) * 100)
                state["progress"] = {
                    "current": total_enviados, "total": max_sends,
                    "percent": pct, "label": nome_str}
                notify({"type":"progress","data":dict(state["progress"])})
                notify({"type":"stats","data":dict(state["stats"])})

        try: wb.close()
        except Exception: pass

    if wa_sender:
        try:
            wa_sender.fechar()
        except Exception:
            pass

    state["running"]     = False
    state["should_stop"] = False
    notify({"type":"running","data":False})
    log(
        f"Concluido — {total_enviados} enviados | "
        f"{state['stats']['emails']} emails | "
        f"{state['stats']['whatsapp']} WhatsApp | "
        f"{state['stats']['errors']} erros.",
        "success")

    if params.get("auto_conversa") and not state.get("persistence_failed") and not conversation_state["running"] and not conversation_state.get("worker_active"):
        log("Iniciando Auto Conversa automaticamente...", "info")
        conversation_state["running"]     = True
        conversation_state["should_stop"] = False
        conversation_state["logs"]        = []
        for k in conversation_state["stats"]: conversation_state["stats"][k] = 0
        ac_params = {
            "modelo":     params.get("ac_modelo",   "llama3"),
            "ollama_url": params.get("ac_ollama_url", "http://localhost:11434"),
            "intervalo":  params.get("ac_intervalo", 30),
            "pausa":      params.get("ac_pausa",     5),
        }
        threading.Thread(target=run_conversation, args=(ac_params,), daemon=True).start()
        notify_conversation({"type": "running", "data": True})
