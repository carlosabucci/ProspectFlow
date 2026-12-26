"""Run the existing conversation provider on the existing local thread."""

import sys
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
            f"Ollama nao disponivel em {ol_url}. "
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

    orig = sys.stdout

    class _ACWriter:
        def write(self_, t):
            if t and t.strip():
                s = t.strip()
                lvl = "info"
                if any(x in s for x in ("ERRO", "erro", "falhou", "Erro")): lvl = "error"
                elif any(x in s for x in ("Aviso", "aviso", "Bot")): lvl = "warn"
                elif any(x in s for x in ("enviada", "Resposta", "pronto")): lvl = "success"
                elif any(x in s for x in ("Aguard", "Ciclo", "===")): lvl = "dim"
                log(s, lvl)
                if "respondido" in s.lower():
                    state["stats"]["respondidos"] += 1
                elif "automatica" in s.lower() or "bot" in s.lower():
                    state["stats"]["bots_ignorados"] += 1
                elif "sem interesse" in s.lower():
                    state["stats"]["sem_interesse"] += 1
                notify({"type": "stats", "data": dict(state["stats"])})
        def flush(self_): pass

    sys.stdout = _ACWriter()

    try:
        log(
            f"Auto Conversa iniciando — {len(autorizados)} contatos autorizados | "
            f"modelo: {modelo} | intervalo: {intervalo}s", "success")
        agente._iniciar_whatsapp()
        agente.rodar()
    except Exception as e:
        log(f"Erro fatal: {e}", "error")
    finally:
        sys.stdout = orig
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
