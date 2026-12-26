"""Run the existing conversation provider on the existing local thread."""

from collections.abc import Callable
from pathlib import Path


def run_conversation(
    params: dict,
    *,
    code_root: Path,
    state: dict,
    log: Callable,
    notify: Callable,
    load_module: Callable,
    set_agent: Callable,
):

    mod = load_module("autoconversa", code_root / "core" / "whatsapp.py")
    if not mod:
        log("Nao carregou core/whatsapp.py", "error")
        state["running"] = False
        notify({"type": "running", "data": False})
        return

    modelo   = params.get("modelo",   "llama3")
    ol_url   = params.get("ollama_url", "http://localhost:11434")
    intervalo = params.get("intervalo", 30)
    pausa     = params.get("pausa",    5)

    if not mod.verificar_ollama(ol_url, modelo):
        log(
            "Ollama nao disponivel. "
            f"Instale em https://ollama.ai/ e execute: ollama pull {modelo}", "error")
        state["running"] = False
        notify({"type": "running", "data": False})
        return

    autorizados = mod.carregar_autorizados()
    historico   = mod.carregar_historico()

    if not autorizados:
        log("Nenhum numero autorizado em enviados_log.json.", "error")
        state["running"] = False
        notify({"type": "running", "data": False})
        return

    agente = mod.AutoConversador(
        modelo=modelo,
        ollama_url=ol_url,
        intervalo=intervalo,
        pausa_resposta=pausa,
    )
    agente.autorizados = autorizados
    agente.historico   = historico
    set_agent(agente)

    def report(*parts: object, **_format: object) -> None:
        message = " ".join(str(part) for part in parts).strip()
        if not message:
            return
        normalized = message.lower()
        if "erro" in normalized or "falhou" in normalized:
            level = "error"
        elif "aviso" in normalized or "bot" in normalized:
            level = "warn"
        elif "enviada" in normalized or "resposta" in normalized or "pronto" in normalized:
            level = "success"
        elif "aguard" in normalized or "ciclo" in normalized or "===" in normalized:
            level = "dim"
        else:
            level = "info"
        log(message, level)
        if "respondido" in normalized:
            state["stats"]["respondidos"] += 1
        elif "automatica" in normalized or "bot" in normalized:
            state["stats"]["bots_ignorados"] += 1
        elif "sem interesse" in normalized:
            state["stats"]["sem_interesse"] += 1
        notify({"type": "stats", "data": dict(state["stats"])})

    agente.report = report

    try:
        log(
            f"Auto Conversa iniciando — {len(autorizados)} contatos autorizados | "
            f"modelo: {modelo} | intervalo: {intervalo}s", "success")
        agente._iniciar_whatsapp()
        agente.rodar()
    except Exception:
        log("Falha no provedor de conversas", "error")
    finally:
        try:
            agente.fechar()
        except Exception:
            pass
        mod.salvar_historico(agente.historico)
        state["running"]      = False
        state["should_stop"]  = False
        set_agent(None)
        notify({"type": "running", "data": False})
        log("Auto Conversa encerrada.", "warn")
