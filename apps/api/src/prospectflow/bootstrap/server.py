#!/usr/bin/env python3
"""
Servidor Flask do painel de prospeccao.

Rode com:
    python server.py
"""

import importlib.util
import queue
import secrets
import socket
import threading
import time
import webbrowser
from collections.abc import Callable
from contextlib import nullcontext
from datetime import datetime
from functools import wraps
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import Any, cast

from flask import Flask, jsonify, request
from flask.typing import ResponseReturnValue

from prospectflow.application.use_cases.catalog import CatalogService
from prospectflow.bootstrap.catalog import build_catalog
from prospectflow.bootstrap.crm import build_crm
from prospectflow.bootstrap.enrichment import build_enrichment
from prospectflow.bootstrap.records import build_conversation_records, build_outreach_log
from prospectflow.bootstrap.workbooks import build_workbooks
from prospectflow.domain.events import Event
from prospectflow.infrastructure.events.queues import QueueEventSource
from prospectflow.infrastructure.excel.workbooks import existing_workbook, outreach_workbook
from prospectflow.infrastructure.jobs.conversations import run_conversation
from prospectflow.infrastructure.jobs.outreach import run_outreach
from prospectflow.infrastructure.jobs.prospecting import run_prospecting
from prospectflow.infrastructure.storage.atomic import file_lock, save_json_locked
from prospectflow.infrastructure.storage.jobs import JobJournal
from prospectflow.interfaces.cli.options import RuntimeOptions, parse_runtime_options
from prospectflow.interfaces.http import catalog as catalog_views
from prospectflow.interfaces.http import conversations as conversation_views
from prospectflow.interfaces.http import crm as crm_views
from prospectflow.interfaces.http import enrichment as enrichment_views
from prospectflow.interfaces.http import outreach as outreach_views
from prospectflow.interfaces.http import workbooks as workbook_views
from prospectflow.interfaces.http.events import event_response
from prospectflow.interfaces.http.local_access import LOOPBACK_HOSTS, register_local_access
from prospectflow.interfaces.http.locales import register_locales
from prospectflow.interfaces.http.workspace import render_workspace
from prospectflow.paths import CODE_ROOT, PACKAGE_ROOT, workspace_root

_enrichment = build_enrichment()


def _get_local_ip() -> str:
    """Retorna o IP local da maquina na rede Wi-Fi/LAN."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return cast(str, ip)
    except Exception:
        return "127.0.0.1"


BASE_DIR = workspace_root()
LEADS_DIR = BASE_DIR / "data" / "leads"
LOGS_DIR = BASE_DIR / "data" / "logs"
LEADS_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

_CRM_FILE = LOGS_DIR / "crm_status.json"

app = Flask(
    "prospectflow.app",
    root_path=str(PACKAGE_ROOT),
    template_folder=None,
)
register_locales(app)
register_local_access(app)
app.config["JSON_AS_ASCII"] = False

# Estado global
_state: dict[str, Any] = {
    "running": False,
    "should_stop": False,
    "logs": [],
    "stats": {
        "total": 0,
        "sem_site": 0,
        "social": 0,
        "site": 0,
        "wpp": 0,
        "cnpj": 0,
        "email": 0,
        "insta": 0,
    },
    "progress": {"current": 0, "total": 1, "percent": 0, "label": ""},
    "captcha_pendente": False,
    "captcha_evento": threading.Event(),
    "captcha_msg": "",
}
_state["captcha_evento"].set()
_subscribers: list[queue.Queue[Event]] = []

# Estado de envio automatico
_send_state: dict[str, Any] = {
    "running": False,
    "should_stop": False,
    "logs": [],
    "stats": {"total": 0, "emails": 0, "whatsapp": 0, "errors": 0},
    "progress": {"current": 0, "total": 1, "percent": 0, "label": ""},
    # Rate limiting — atualizado em tempo real pelo worker
    "rate": {
        "limite_diario": 50,
        "enviados_hoje": 0,
        "delay_min": 20,
        "delay_max": 45,
        "pausa_a_cada": 10,
        "pausa_duracao": 300,
        "pausando_ate": "",
    },
}
_send_subscribers: list[queue.Queue[Event]] = []

# Estado Auto Conversa
_autoconv_state: dict[str, Any] = {
    "running": False,
    "should_stop": False,
    "logs": [],
    "modelo": "llama3",
    "intervalo": 30,
    "pausa": 5,
    "stats": {"respondidos": 0, "bots_ignorados": 0, "sem_interesse": 0, "erros": 0},
}
_autoconv_subscribers: list[queue.Queue[Event]] = []
_autoconv_agente: Any = None  # referencia ao AutoConversador em execucao

PROJECT_URLS = {"xiiter": "https://xiiter.vercel.app/", "inserth": "https://www.inserth.com"}
PROJECT_NAMES = {"xiiter": "Xiiter", "inserth": "Inserth"}


# Carrega modulos do projeto
def _load_mod(name: str, path: Path) -> ModuleType | None:
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"No provider loader for {path.name}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        print(f"[warn] Nao carregou {path.name}")
        return None


try:
    from core.discovery import CIDADES_BRASIL as CIDADES_BR
    from core.discovery import CIDADES_USA as CIDADES_US
    from core.discovery import NICHOS_BRASIL as NICHOS_BR
    from core.discovery import NICHOS_GRINGA as NICHOS_US
except Exception:
    print("[warn] core/discovery nao carregado")
    NICHOS_BR = {}
    CIDADES_BR = {}
    NICHOS_US = {}
    CIDADES_US = {}

PRECOS_DEFAULT = {
    "dentista": 2500,
    "clinica odontologica": 3000,
    "ortodontista": 2800,
    "fisioterapeuta": 1800,
    "psicologo": 2000,
    "nutricionista": 1800,
    "medico": 3000,
    "clinica medica": 3000,
    "dermatologista": 2800,
    "oftalmologista": 2500,
    "pediatra": 2800,
    "veterinario": 2200,
    "clinica veterinaria": 2500,
    "pet shop": 1500,
    "barbearia": 1200,
    "salao de beleza": 1500,
    "cabeleireiro": 1400,
    "manicure": 900,
    "spa": 2000,
    "estetica": 1800,
    "academia": 2000,
    "crossfit": 2000,
    "pilates": 1800,
    "yoga": 1500,
    "restaurante": 1800,
    "lanchonete": 1200,
    "pizzaria": 1500,
    "padaria": 1300,
    "cafeteria": 1200,
    "hamburgueria": 1300,
    "advogado": 3500,
    "contador": 2800,
    "imobiliaria": 3000,
    "arquiteto": 3000,
    "escola": 2500,
    "cursinho": 2000,
    "construtora": 3000,
    "eletricista": 1500,
    "mecanica": 1800,
    "dentist": 800,
    "barbershop": 500,
    "restaurant": 600,
    "gym": 600,
    "salon": 500,
    "law": 1200,
    "accountant": 800,
    "default": 2000,
}


def _notify(msg: Event) -> None:
    dead = []
    for q in _subscribers:
        try:
            q.put_nowait(msg)
        except Exception:
            dead.append(q)
    for q in dead:
        try:
            _subscribers.remove(q)
        except ValueError:
            pass


def _log(msg: str, level: str = "info") -> None:
    entry = {"type": "log", "msg": msg, "level": level, "ts": datetime.now().strftime("%H:%M:%S")}
    _state["logs"].append(entry)
    if len(_state["logs"]) > 3000:
        _state["logs"] = _state["logs"][-1500:]
    _notify(entry)


def _push_stats() -> None:
    _notify({"type": "stats", "data": dict(_state["stats"])})


def _push_progress() -> None:
    _notify({"type": "progress", "data": dict(_state["progress"])})


def _send_notify(msg: Event) -> None:
    dead = []
    for q in _send_subscribers:
        try:
            q.put_nowait(msg)
        except Exception:
            dead.append(q)
    for q in dead:
        try:
            _send_subscribers.remove(q)
        except ValueError:
            pass


def _send_log(msg: str, level: str = "info") -> None:
    entry = {"type": "log", "msg": msg, "level": level, "ts": datetime.now().strftime("%H:%M:%S")}
    _send_state["logs"].append(entry)
    if len(_send_state["logs"]) > 2000:
        _send_state["logs"] = _send_state["logs"][-1000:]
    _send_notify(entry)


def _autoconv_notify(msg: Event) -> None:
    dead = []
    for q in _autoconv_subscribers:
        try:
            q.put_nowait(msg)
        except Exception:
            dead.append(q)
    for q in dead:
        try:
            _autoconv_subscribers.remove(q)
        except ValueError:
            pass


def _autoconv_log(msg: str, level: str = "info") -> None:
    entry = {"type": "log", "msg": msg, "level": level, "ts": datetime.now().strftime("%H:%M:%S")}
    _autoconv_state["logs"].append(entry)
    if len(_autoconv_state["logs"]) > 1000:
        _autoconv_state["logs"] = _autoconv_state["logs"][-500:]
    _autoconv_notify(entry)


_job_start_lock = threading.Lock()
_JOURNAL_FILENAME = "jobs.json"


def _journal() -> JobJournal:
    return JobJournal(BASE_DIR / "data" / "logs" / _JOURNAL_FILENAME)


def _serialize_start(view: Callable[[], ResponseReturnValue]) -> Callable[[], ResponseReturnValue]:
    @wraps(view)
    def guarded() -> ResponseReturnValue:
        with _job_start_lock:
            return view()

    return guarded


def _begin_job(name: str, state: dict[str, Any]) -> bool:
    try:
        _journal().mark(name, "running")
    except (OSError, ValueError):
        return False
    state["interrupted"] = False
    state["running"] = True
    state["worker_active"] = True
    return True


def _recover_job_states() -> None:
    try:
        interrupted = _journal().recover()
    except (OSError, ValueError):
        print("Job journal unavailable; repair workspace storage before starting jobs.", flush=True)
        return
    for name, state, log in (
        ("prospecting", _state, _log),
        ("outreach", _send_state, _send_log),
        ("conversations", _autoconv_state, _autoconv_log),
    ):
        state["running"] = False
        state["worker_active"] = False
        state["interrupted"] = name in interrupted
        if state["interrupted"]:
            log("Job interrompido no encerramento anterior. Nenhum reenvio automatico.", "warn")


def _finish_job(
    name: str,
    state: dict[str, Any],
    log: Callable[[str, str], None],
    notify: Callable[[Event], None],
    run_job: Callable[[], None],
) -> None:
    interrupted = False
    try:
        run_job()
    except Exception:
        interrupted = True
        log("Job interrompido por falha. Nenhum reenvio automatico.", "error")
    finally:
        state["running"] = False
        state["should_stop"] = False
        try:
            _journal().mark(name, "interrupted" if interrupted else "idle")
        except (OSError, ValueError):
            interrupted = True
            log("Nao foi possivel salvar o estado do job.", "error")
        state["interrupted"] = interrupted
        state["worker_active"] = False
        notify({"type": "running", "data": False})


# Rotas
@app.route("/")
def index() -> ResponseReturnValue:
    return render_workspace(PACKAGE_ROOT / "static")


@app.route("/api/data")
def get_data() -> ResponseReturnValue:
    return jsonify(
        {
            "states_br": sorted(CIDADES_BR.keys()),
            "states_us": sorted(CIDADES_US.keys()),
            "nichos_br": NICHOS_BR,
            "nichos_us": NICHOS_US,
            "precos": PRECOS_DEFAULT,
        }
    )


@app.route("/api/cities")
def get_cities() -> ResponseReturnValue:
    modo = request.args.get("modo", "brasil")
    estado = request.args.get("estado", "")
    db = CIDADES_BR if modo == "brasil" else CIDADES_US
    return jsonify({"cities": sorted(db.get(estado, []))})


@app.route("/api/start", methods=["POST"])
@_serialize_start
def start() -> ResponseReturnValue:
    if _state["running"] or _state.get("worker_active"):
        return jsonify({"error": "Ja esta rodando"}), 400

    data = request.json or {}
    cidades = data.get("cidades", [])
    nichos = data.get("nichos", [])
    max_leads = int(data.get("max_leads", 30))
    auto_save = int(data.get("auto_save", 5))
    buscar_cnpj = bool(data.get("cnpj", True))
    precos = data.get("precos", {})
    gerar_email = bool(data.get("gerar_email", False))
    moeda = data.get("moeda", "BRL")
    retype = bool(data.get("retype", False))
    retype_prioridades = data.get("retype_prioridades", ["Alta"])

    if not cidades or not nichos:
        return jsonify({"error": "Selecione cidades e nichos"}), 400

    try:
        save_json_locked(
            BASE_DIR / "config.json",
            {"moeda": moeda, "precos": precos, "max_leads": max_leads, "auto_save": auto_save},
        )
    except Exception:
        pass

    if not _begin_job("prospecting", _state):
        return jsonify({"error": "Registro de jobs indisponivel"}), 503
    _state["should_stop"] = False
    _state["logs"] = []
    for k in _state["stats"]:
        _state["stats"][k] = 0
    total = len(cidades) * len(nichos)
    _state["progress"] = {"current": 0, "total": total, "percent": 0, "label": ""}

    params = {
        "cidades": cidades,
        "nichos": nichos,
        "max_leads": max_leads,
        "auto_save": auto_save,
        "cnpj": buscar_cnpj,
        "precos": precos,
        "gerar_email": gerar_email,
        "moeda": moeda,
        "retype": retype,
        "retype_prioridades": retype_prioridades,
    }

    threading.Thread(target=_worker, args=(params,), daemon=True).start()
    return jsonify({"ok": True, "total": total})


@app.route("/api/stop", methods=["POST"])
def stop() -> ResponseReturnValue:
    _state["should_stop"] = True
    _notify({"type": "running", "data": False})
    return jsonify({"ok": True})


@app.route("/api/stream")
def stream() -> ResponseReturnValue:
    return event_response(
        QueueEventSource(_subscribers),
        {
            "type": "init",
            "stats": dict(_state["stats"]),
            "running": _state["running"],
            "progress": dict(_state["progress"]),
        },
        _state["logs"][-100:],
    )


@app.route("/api/status")
def status() -> ResponseReturnValue:
    return jsonify(
        {
            **({"interrupted": True} if _state.get("interrupted") else {}),
            "running": _state["running"],
            "stats": dict(_state["stats"]),
            "progress": dict(_state["progress"]),
        }
    )


@app.route("/api/leads")
def list_leads() -> ResponseReturnValue:
    return workbook_views.list_leads(build_workbooks(LEADS_DIR))


@app.route("/api/leads/preview/<path:filename>")
def preview_lead(filename: str) -> ResponseReturnValue:
    return workbook_views.preview_lead(build_workbooks(LEADS_DIR), filename)


@app.route("/api/leads/download/<path:filename>")
def download_lead(filename: str) -> ResponseReturnValue:
    return workbook_views.download_lead(build_workbooks(LEADS_DIR), filename)


# Rotas de Envio Automatico
@app.route("/api/send/files")
def send_files() -> ResponseReturnValue:
    files = []
    for directory, label in ((LEADS_DIR, "leads"), (BASE_DIR, "raiz")):
        entries = []
        for item in directory.glob("*.xlsx"):
            workbook = existing_workbook(directory, item.name)
            if workbook is not None:
                try:
                    entries.append((workbook.stat().st_mtime, workbook))
                except OSError:
                    continue
        for _, workbook in sorted(entries, reverse=True):
            files.append({"name": workbook.name, "path": str(workbook), "dir": label})
    return jsonify({"files": files})


@app.route("/api/send/start", methods=["POST"])
@_serialize_start
def send_start() -> ResponseReturnValue:
    if _send_state["running"] or _send_state.get("worker_active"):
        return jsonify({"error": "Ja esta rodando"}), 400
    data = request.json or {}
    files = data.get("files", [])
    channels = data.get("channels", [])
    project = data.get("project", "xiiter")
    priorities = data.get("priorities", ["Alta", "Media"])
    max_sends = int(data.get("max_sends", 20))
    templates = data.get("templates", {})
    limite_diario = int(data.get("limite_diario", 50))
    delay_min = int(data.get("delay_min", 20))
    delay_max = int(data.get("delay_max", 45))
    pausa_a_cada = int(data.get("pausa_a_cada", 10))
    pausa_duracao = int(data.get("pausa_duracao", 300))
    nichos_filtro = data.get("nichos_filtro", [])
    cidades_filtro = data.get("cidades_filtro", [])
    if not files:
        return jsonify({"error": "Selecione pelo menos uma planilha"}), 400
    if not channels:
        return jsonify({"error": "Selecione pelo menos um canal"}), 400
    if not isinstance(files, list) or not all(isinstance(file, str) for file in files):
        return jsonify({"error": "Selecione planilhas validas"}), 400
    selected = [outreach_workbook(file, LEADS_DIR, BASE_DIR) for file in files]
    if any(file is None for file in selected):
        return jsonify({"error": "Planilha nao encontrada no workspace"}), 400
    try:
        _carregar_log_envios()
    except (OSError, ValueError):
        return jsonify({"error": "Registro de envios indisponivel; nenhum envio iniciado"}), 409
    auto_conversa = bool(data.get("auto_conversa", False))
    ac_modelo = data.get("ac_modelo", "llama3")
    ac_ollama_url = data.get("ac_ollama_url", "http://localhost:11434")
    ac_intervalo = int(data.get("ac_intervalo", 30))
    ac_pausa = int(data.get("ac_pausa", 5))

    if not _begin_job("outreach", _send_state):
        return jsonify({"error": "Registro de jobs indisponivel"}), 503
    _send_state["should_stop"] = False
    _send_state["logs"] = []
    for k in _send_state["stats"]:
        _send_state["stats"][k] = 0
    _send_state["progress"] = {"current": 0, "total": max_sends, "percent": 0, "label": ""}
    _send_state["rate"].update(
        {
            "limite_diario": limite_diario,
            "delay_min": delay_min,
            "delay_max": delay_max,
            "pausa_a_cada": pausa_a_cada,
            "pausa_duracao": pausa_duracao,
            "pausando_ate": "",
        }
    )

    params = {
        "files": [str(file) for file in selected],
        "channels": channels,
        "project": project,
        "priorities": priorities,
        "max_sends": max_sends,
        "templates": templates,
        "limite_diario": limite_diario,
        "delay_min": delay_min,
        "delay_max": delay_max,
        "pausa_a_cada": pausa_a_cada,
        "pausa_duracao": pausa_duracao,
        "nichos_filtro": nichos_filtro,
        "cidades_filtro": cidades_filtro,
        "auto_conversa": auto_conversa,
        "ac_modelo": ac_modelo,
        "ac_ollama_url": ac_ollama_url,
        "ac_intervalo": ac_intervalo,
        "ac_pausa": ac_pausa,
    }
    threading.Thread(target=_send_worker, args=(params,), daemon=True).start()
    return jsonify({"ok": True})


@app.route("/api/send/stop", methods=["POST"])
def send_stop() -> ResponseReturnValue:
    _send_state["should_stop"] = True
    _send_notify({"type": "running", "data": False})
    return jsonify({"ok": True})


@app.route("/api/send/stream")
def send_stream() -> ResponseReturnValue:
    return event_response(
        QueueEventSource(_send_subscribers),
        {
            "type": "init",
            "stats": dict(_send_state["stats"]),
            "running": _send_state["running"],
            "progress": dict(_send_state["progress"]),
        },
        _send_state["logs"][-50:],
    )


@app.route("/api/send/status")
def send_status() -> ResponseReturnValue:
    return jsonify(
        {
            **({"interrupted": True} if _send_state.get("interrupted") else {}),
            "running": _send_state["running"],
            "stats": dict(_send_state["stats"]),
            "progress": dict(_send_state["progress"]),
        }
    )


@app.route("/api/send/relatorio")
def send_relatorio_json() -> ResponseReturnValue:
    """Endpoint JSON para o relatorio mobile."""
    ultimos_logs = _send_state["logs"][-30:]
    return jsonify(
        {
            "running": _send_state["running"],
            "stats": dict(_send_state["stats"]),
            "progress": dict(_send_state["progress"]),
            "rate": dict(_send_state.get("rate", {})),
            "logs": ultimos_logs,
            "ts": datetime.now().strftime("%H:%M:%S"),
        }
    )


@app.route("/api/autoconversa/start", methods=["POST"])
@_serialize_start
def autoconversa_start() -> ResponseReturnValue:
    """Inicia o Auto Conversa em background thread."""
    global _autoconv_agente
    if _autoconv_state["running"] or _autoconv_state.get("worker_active"):
        return jsonify({"error": "Auto Conversa ja esta rodando"}), 400
    if _send_state["running"] or _send_state.get("worker_active"):
        return jsonify(
            {"error": "Envio em andamento — aguarde terminar antes de iniciar o Auto Conversa"}
        ), 400

    data = request.json or {}
    modelo = data.get("modelo", "llama3")
    ol_url = data.get("ollama_url", "http://localhost:11434")
    intervalo = int(data.get("intervalo", 30))
    pausa = int(data.get("pausa", 5))

    if not _begin_job("conversations", _autoconv_state):
        return jsonify({"error": "Registro de jobs indisponivel"}), 503
    _autoconv_state["should_stop"] = False
    _autoconv_state["logs"] = []
    _autoconv_state["modelo"] = modelo
    _autoconv_state["intervalo"] = intervalo
    _autoconv_state["pausa"] = pausa
    for k in _autoconv_state["stats"]:
        _autoconv_state["stats"][k] = 0

    params = {"modelo": modelo, "ollama_url": ol_url, "intervalo": intervalo, "pausa": pausa}
    threading.Thread(target=_autoconv_worker, args=(params,), daemon=True).start()
    _autoconv_notify({"type": "running", "data": True})
    return jsonify({"ok": True, "modelo": modelo, "intervalo": intervalo})


@app.route("/api/autoconversa/stop", methods=["POST"])
def autoconversa_stop() -> ResponseReturnValue:
    """Para o Auto Conversa."""
    global _autoconv_agente
    _autoconv_state["should_stop"] = True
    if _autoconv_agente:
        _autoconv_agente._rodando = False
    _autoconv_notify({"type": "running", "data": False})
    return jsonify({"ok": True})


@app.route("/api/autoconversa/status")
def autoconversa_status() -> ResponseReturnValue:
    return jsonify(
        {
            **({"interrupted": True} if _autoconv_state.get("interrupted") else {}),
            "running": _autoconv_state["running"],
            "modelo": _autoconv_state.get("modelo", "llama3"),
            "intervalo": _autoconv_state.get("intervalo", 30),
            "stats": dict(_autoconv_state["stats"]),
        }
    )


@app.route("/api/autoconversa/stream")
def autoconversa_stream() -> ResponseReturnValue:
    return event_response(
        QueueEventSource(_autoconv_subscribers),
        {
            "type": "init",
            "stats": dict(_autoconv_state["stats"]),
            "running": _autoconv_state["running"],
        },
        _autoconv_state["logs"][-50:],
    )


def _apply_conversation_config(config: dict[str, Any]) -> None:
    if _autoconv_agente:
        try:
            _autoconv_agente.agente_cfg = config
        except Exception:
            pass


@app.route("/api/autoconversa/config", methods=["GET", "POST"])
def autoconversa_config() -> ResponseReturnValue:
    return conversation_views.configuration(
        build_conversation_records(LOGS_DIR), _apply_conversation_config
    )


@app.route("/api/autoconversa/historico")
def autoconversa_historico() -> ResponseReturnValue:
    return conversation_views.history(build_conversation_records(LOGS_DIR), _carregar_log_envios)


@app.route("/api/leads/historico")
def leads_historico() -> ResponseReturnValue:
    return outreach_views.history(build_outreach_log(_ENVIOS_LOG_FILE))


def _catalog() -> CatalogService:
    return build_catalog(
        LEADS_DIR, BASE_DIR, lambda: _carregar_log_envios().get("whatsapp", {}).keys()
    )


@app.route("/api/leads/central")
def leads_central() -> ResponseReturnValue:
    return catalog_views.central(_catalog())


@app.route("/api/leads/filtros")
def leads_filtros() -> ResponseReturnValue:
    return catalog_views.facets(_catalog())


@app.route("/central")
def central_leads() -> ResponseReturnValue:
    return render_workspace(PACKAGE_ROOT / "static")


@app.route("/relatorio")
def relatorio_mobile() -> ResponseReturnValue:
    return render_workspace(PACKAGE_ROOT / "static")


# Log persistente de envios (anti-duplicata cross-session)
_ENVIOS_LOG_FILE = LOGS_DIR / "enviados_log.json"


def _carregar_log_envios() -> dict[str, Any]:
    return build_outreach_log(_ENVIOS_LOG_FILE).read()


def _salvar_log_envios(log: dict[str, Any]) -> None:
    build_outreach_log(_ENVIOS_LOG_FILE).write(log)


def _set_conversation_agent(agent: Any) -> None:
    global _autoconv_agente
    _autoconv_agente = agent


def _autoconv_worker(params: dict[str, Any]) -> None:
    if not _begin_job("conversations", _autoconv_state):
        _autoconv_state["running"] = False
        _autoconv_state["worker_active"] = False
        _autoconv_log("Registro de jobs indisponivel", "error")
        _autoconv_notify({"type": "running", "data": False})
        return
    _finish_job(
        "conversations",
        _autoconv_state,
        _autoconv_log,
        _autoconv_notify,
        lambda: run_conversation(
            params,
            code_root=CODE_ROOT,
            state=_autoconv_state,
            log=_autoconv_log,
            notify=_autoconv_notify,
            load_module=_load_mod,
            set_agent=_set_conversation_agent,
        ),
    )


def _send_worker(params: dict[str, Any]) -> None:
    _finish_job(
        "outreach",
        _send_state,
        _send_log,
        _send_notify,
        lambda: run_outreach(
            params,
            workspace=BASE_DIR,
            code_root=CODE_ROOT,
            leads_dir=LEADS_DIR,
            project_names=PROJECT_NAMES,
            project_urls=PROJECT_URLS,
            conversation_state=_autoconv_state,
            state=_send_state,
            log=_send_log,
            notify=_send_notify,
            load_sent=_carregar_log_envios,
            save_sent=_salvar_log_envios,
            run_conversation=_autoconv_worker,
            notify_conversation=_autoconv_notify,
        ),
    )


def _worker(params: dict[str, Any]) -> None:
    _finish_job(
        "prospecting",
        _state,
        _log,
        _notify,
        lambda: run_prospecting(
            params,
            code_root=CODE_ROOT,
            leads_dir=LEADS_DIR,
            prices=PRECOS_DEFAULT,
            state=_state,
            log=_log,
            notify=_notify,
            push_progress=_push_progress,
            push_stats=_push_stats,
        ),
    )


# CRM
@app.route("/api/crm", methods=["GET"])
def crm_get() -> ResponseReturnValue:
    return crm_views.get_board(build_crm(LEADS_DIR, _CRM_FILE, _carregar_log_envios))


@app.route("/api/crm/status", methods=["PATCH"])
def crm_update_status() -> ResponseReturnValue:
    return crm_views.update_status(build_crm(LEADS_DIR, _CRM_FILE, _carregar_log_envios))


# ENRIQUECIMENTO
@app.route("/api/enrich/site", methods=["POST"])
def enrich_site() -> ResponseReturnValue:
    return enrichment_views.enrich_site(_enrichment)


@app.route("/api/enrich/seo", methods=["POST"])
def enrich_seo() -> ResponseReturnValue:
    return enrichment_views.enrich_seo(_enrichment)


@app.route("/api/enrich/redes", methods=["POST"])
def enrich_redes() -> ResponseReturnValue:
    return enrichment_views.enrich_redes(_enrichment)


@app.route("/api/enrich/emails", methods=["POST"])
def enrich_emails() -> ResponseReturnValue:
    return enrichment_views.enrich_emails(_enrichment)


@app.route("/api/enrich/telefone", methods=["POST"])
def enrich_telefone() -> ResponseReturnValue:
    return enrichment_views.enrich_telefone(_enrichment)


@app.route("/api/enrich/cnpj", methods=["POST"])
def enrich_cnpj_route() -> ResponseReturnValue:
    return enrichment_views.enrich_cnpj_route(_enrichment)


@app.route("/api/enrich/score", methods=["POST"])
def enrich_score() -> ResponseReturnValue:
    return enrichment_views.enrich_score(_enrichment)


@app.route("/api/enrich/completo", methods=["POST"])
def enrich_completo() -> ResponseReturnValue:
    return enrichment_views.enrich_completo(_enrichment)


# CAPTCHA HANDLING
@app.route("/api/captcha/status", methods=["GET"])
def captcha_status() -> ResponseReturnValue:
    """Verifica se ha CAPTCHA aguardando resolucao."""
    return jsonify(
        {"aguardando": _state.get("captcha_pendente", False), "msg": _state.get("captcha_msg", "")}
    )


@app.route("/api/captcha/resolvido", methods=["POST"])
def captcha_resolvido() -> ResponseReturnValue:
    """Sinaliza que o usuario resolveu o CAPTCHA manualmente."""
    _state["captcha_pendente"] = False
    evt = _state.get("captcha_evento")
    if evt:
        evt.set()
    _log("CAPTCHA resolvido — continuando scraping...", "success")
    return jsonify({"ok": True})


def run(options: RuntimeOptions) -> None:
    lease = BASE_DIR / "data" / "logs" / "runtime"
    with file_lock(lease, wait=False):
        _recover_job_states()
        _run_server(options)


def _run_server(options: RuntimeOptions) -> None:
    local_url = f"http://127.0.0.1:{options.port}"
    print(f"ProspectFlow: {local_url}", flush=True)
    lan = options.host == "0.0.0.0"
    token_directory = TemporaryDirectory(prefix="prospectflow-lan-") if lan else nullcontext()
    with token_directory as folder:
        app.config["LOCAL_BIND_PORT"] = options.port
        app.config["LOCAL_ALLOWED_HOSTS"] = LOOPBACK_HOSTS
        app.config["LOCAL_LAN_TOKEN"] = None
        if folder is not None:
            lan_ip = _get_local_ip()
            token = secrets.token_urlsafe(32)
            token_path = Path(folder) / "access-token.txt"
            token_path.touch(mode=0o600, exist_ok=False)
            token_path.write_text(token, encoding="utf-8")
            app.config["LOCAL_ALLOWED_HOSTS"] = LOOPBACK_HOSTS | {lan_ip}
            app.config["LOCAL_LAN_TOKEN"] = token
            print(
                f"LAN: http://{lan_ip}:{options.port}. Use only on a trusted private network.",
                flush=True,
            )
            print(f"Sign in as prospectflow. Startup token file: {token_path}", flush=True)

        if options.open_browser:

            def open_browser() -> None:
                time.sleep(1.5)
                webbrowser.open(local_url)

            threading.Thread(target=open_browser, daemon=True).start()
        app.run(debug=False, host=options.host, port=options.port, threaded=True)


def main() -> None:
    run(parse_runtime_options())


if __name__ == "__main__":
    main()
