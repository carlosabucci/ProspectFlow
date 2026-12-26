#!/usr/bin/env python3
"""
Servidor Flask do painel de prospeccao.

Rode com:
    python server.py
"""

from flask import Flask, render_template, jsonify, request
import threading
import queue
import json
import sys
import re
import time
import os
import socket
import random
from pathlib import Path
from datetime import datetime, date
import importlib.util
import webbrowser

import importlib.util as ilu

from prospectflow.bootstrap.catalog import build_catalog
from prospectflow.bootstrap.crm import build_crm
from prospectflow.bootstrap.records import build_conversation_records, build_outreach_log
from prospectflow.bootstrap.workbooks import build_workbooks
from prospectflow.infrastructure.events.queues import QueueEventSource
from prospectflow.infrastructure.i18n.catalog import messages_for
from prospectflow.infrastructure.jobs.conversations import run_conversation
from prospectflow.infrastructure.jobs.outreach import run_outreach
from prospectflow.infrastructure.jobs.prospecting import run_prospecting
from prospectflow.paths import CODE_ROOT, PACKAGE_ROOT, workspace_root
from prospectflow.interfaces.http.locales import register_locales
from prospectflow.ui_kit.prospectflow_ui_kit import register_ui_kit
from prospectflow.interfaces.cli.options import RuntimeOptions, parse_runtime_options
from prospectflow.interfaces.http import catalog as catalog_views
from prospectflow.interfaces.http import crm as crm_views
from prospectflow.interfaces.http import conversations as conversation_views
from prospectflow.interfaces.http import outreach as outreach_views
from prospectflow.interfaces.http import workbooks as workbook_views
from prospectflow.interfaces.http.events import event_response

try:
    from core.enricher import (
        enriquecer_cnpj, buscar_dono_telefone, extrair_emails_do_site,
        buscar_redes_sociais, analisar_website, analisar_seo,
        calcular_score_oportunidade, classificar_telefone
    )
    ENRICHER_OK = True
except Exception as _e:
    ENRICHER_OK = False
    print(f"[warn] core/enricher nao carregado: {_e}")


def _get_local_ip() -> str:
    """Retorna o IP local da maquina na rede Wi-Fi/LAN."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

BASE_DIR  = workspace_root()
LEADS_DIR = BASE_DIR / "data" / "leads"
LOGS_DIR  = BASE_DIR / "data" / "logs"
TMPL_DIR  = PACKAGE_ROOT / "templates"
TMPL_DIR.mkdir(exist_ok=True)
LEADS_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

_CRM_FILE = LOGS_DIR / "crm_status.json"

app = Flask(__name__, template_folder=str(TMPL_DIR))
register_locales(app, messages_for)
register_ui_kit(app)
app.config["JSON_AS_ASCII"] = False

# Estado global
_state = {
    "running":      False,
    "should_stop":  False,
    "logs":         [],
    "stats": {"total":0,"sem_site":0,"social":0,"site":0,
              "wpp":0,"cnpj":0,"email":0,"insta":0},
    "progress": {"current":0,"total":1,"percent":0,"label":""},
    "captcha_pendente": False,
    "captcha_evento": threading.Event(),
    "captcha_msg": "",
}
_state["captcha_evento"].set()
_subscribers: list[queue.Queue] = []

# Estado de envio automatico
_send_state = {
    "running":     False,
    "should_stop": False,
    "logs":        [],
    "stats": {"total": 0, "emails": 0, "whatsapp": 0, "errors": 0},
    "progress": {"current": 0, "total": 1, "percent": 0, "label": ""},
    # Rate limiting — atualizado em tempo real pelo worker
    "rate": {
        "limite_diario":  50,
        "enviados_hoje":  0,
        "delay_min":      20,
        "delay_max":      45,
        "pausa_a_cada":   10,
        "pausa_duracao":  300,
        "pausando_ate":   "",
    },
}
_send_subscribers: list[queue.Queue] = []

# Estado Auto Conversa
_autoconv_state = {
    "running":  False,
    "should_stop": False,
    "logs":     [],
    "modelo":   "llama3",
    "intervalo": 30,
    "pausa":    5,
    "stats": {"respondidos": 0, "bots_ignorados": 0, "sem_interesse": 0, "erros": 0},
}
_autoconv_subscribers: list[queue.Queue] = []
_autoconv_agente = None   # referencia ao AutoConversador em execucao

# Estado CRM
_crm_state = {}  # numero/email -> {status, notas, ultima_atualizacao}

PROJECT_URLS  = {"xiiter": "https://xiiter.vercel.app/", "inserth": "https://www.inserth.com"}
PROJECT_NAMES = {"xiiter": "Xiiter", "inserth": "Inserth"}

# Carrega modulos do projeto
def _load_mod(name: str, path: Path):
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod  = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception as e:
        print(f"[warn] Nao carregou {path.name}: {e}")
        return None


try:
    from core.discovery import NICHOS_BRASIL as NICHOS_BR, CIDADES_BRASIL as CIDADES_BR
    from core.discovery import NICHOS_GRINGA as NICHOS_US, CIDADES_USA as CIDADES_US
except Exception as _e:
    print(f"[warn] core/discovery nao carregado: {_e}")
    NICHOS_BR  = {}
    CIDADES_BR = {}
    NICHOS_US  = {}
    CIDADES_US = {}

PRECOS_DEFAULT = {
    "dentista":2500,"clinica odontologica":3000,"ortodontista":2800,
    "fisioterapeuta":1800,"psicologo":2000,"nutricionista":1800,
    "medico":3000,"clinica medica":3000,"dermatologista":2800,
    "oftalmologista":2500,"pediatra":2800,"veterinario":2200,
    "clinica veterinaria":2500,"pet shop":1500,
    "barbearia":1200,"salao de beleza":1500,"cabeleireiro":1400,
    "manicure":900,"spa":2000,"estetica":1800,
    "academia":2000,"crossfit":2000,"pilates":1800,"yoga":1500,
    "restaurante":1800,"lanchonete":1200,"pizzaria":1500,
    "padaria":1300,"cafeteria":1200,"hamburgueria":1300,
    "advogado":3500,"contador":2800,"imobiliaria":3000,
    "arquiteto":3000,"escola":2500,"cursinho":2000,
    "construtora":3000,"eletricista":1500,"mecanica":1800,
    "dentist":800,"barbershop":500,"restaurant":600,
    "gym":600,"salon":500,"law":1200,"accountant":800,
    "default":2000,
}


def _notify(msg: dict):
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


def _log(msg: str, level: str = "info"):
    entry = {"type":"log","msg":msg,"level":level,"ts":datetime.now().strftime("%H:%M:%S")}
    _state["logs"].append(entry)
    if len(_state["logs"]) > 3000:
        _state["logs"] = _state["logs"][-1500:]
    _notify(entry)


def _push_stats():
    _notify({"type":"stats","data":dict(_state["stats"])})


def _push_progress():
    _notify({"type":"progress","data":dict(_state["progress"])})


def _send_notify(msg: dict):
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


def _send_log(msg: str, level: str = "info"):
    entry = {"type":"log","msg":msg,"level":level,"ts":datetime.now().strftime("%H:%M:%S")}
    _send_state["logs"].append(entry)
    if len(_send_state["logs"]) > 2000:
        _send_state["logs"] = _send_state["logs"][-1000:]
    _send_notify(entry)


def _autoconv_notify(msg: dict):
    dead = []
    for q in _autoconv_subscribers:
        try:
            q.put_nowait(msg)
        except Exception:
            dead.append(q)
    for q in dead:
        try: _autoconv_subscribers.remove(q)
        except ValueError: pass


def _autoconv_log(msg: str, level: str = "info"):
    entry = {"type":"log","msg":msg,"level":level,"ts":datetime.now().strftime("%H:%M:%S")}
    _autoconv_state["logs"].append(entry)
    if len(_autoconv_state["logs"]) > 1000:
        _autoconv_state["logs"] = _autoconv_state["logs"][-500:]
    _autoconv_notify(entry)


# Rotas
@app.route("/")
def index():
    return render_template("index.html", demo_mode=request.environ.get("prospectflow.demo", False))


@app.route("/api/data")
def get_data():
    return jsonify({
        "states_br": sorted(CIDADES_BR.keys()),
        "states_us": sorted(CIDADES_US.keys()),
        "nichos_br": NICHOS_BR,
        "nichos_us": NICHOS_US,
        "precos":    PRECOS_DEFAULT,
    })


@app.route("/api/cities")
def get_cities():
    modo   = request.args.get("modo", "brasil")
    estado = request.args.get("estado", "")
    db     = CIDADES_BR if modo == "brasil" else CIDADES_US
    return jsonify({"cities": sorted(db.get(estado, []))})


@app.route("/api/start", methods=["POST"])
def start():
    if _state["running"]:
        return jsonify({"error":"Ja esta rodando"}), 400

    data        = request.json or {}
    cidades     = data.get("cidades", [])
    nichos      = data.get("nichos",  [])
    max_leads   = int(data.get("max_leads",  30))
    auto_save   = int(data.get("auto_save",   5))
    buscar_cnpj       = bool(data.get("cnpj",     True))
    precos            = data.get("precos", {})
    gerar_email       = bool(data.get("gerar_email", False))
    moeda             = data.get("moeda", "BRL")
    retype             = bool(data.get("retype", False))
    retype_prioridades = data.get("retype_prioridades", ["Alta"])

    if not cidades or not nichos:
        return jsonify({"error":"Selecione cidades e nichos"}), 400

    try:
        with open(BASE_DIR / "config.json", "w", encoding="utf-8") as f:
            json.dump({"moeda":moeda,"precos":precos,"max_leads":max_leads,"auto_save":auto_save},
                      f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    _state["running"]     = True
    _state["should_stop"] = False
    _state["logs"]        = []
    for k in _state["stats"]:
        _state["stats"][k] = 0
    total = len(cidades) * len(nichos)
    _state["progress"] = {"current":0,"total":total,"percent":0,"label":""}

    params = {"cidades":cidades,"nichos":nichos,"max_leads":max_leads,
              "auto_save":auto_save,"cnpj":buscar_cnpj,"precos":precos,
              "gerar_email":gerar_email,"moeda":moeda,
              "retype":retype,"retype_prioridades":retype_prioridades}

    threading.Thread(target=_worker, args=(params,), daemon=True).start()
    return jsonify({"ok":True,"total":total})


@app.route("/api/stop", methods=["POST"])
def stop():
    _state["should_stop"] = True
    _notify({"type":"running","data":False})
    return jsonify({"ok":True})


@app.route("/api/stream")
def stream():
    return event_response(QueueEventSource(_subscribers), {
        "type": "init", "stats": dict(_state["stats"]), "running": _state["running"],
        "progress": dict(_state["progress"]),
    }, _state["logs"][-100:])


@app.route("/api/status")
def status():
    return jsonify({"running":_state["running"],"stats":dict(_state["stats"]),
                    "progress":dict(_state["progress"])})


@app.route("/api/leads")
def list_leads():
    return workbook_views.list_leads(build_workbooks(LEADS_DIR))


@app.route("/api/leads/preview/<path:filename>")
def preview_lead(filename):
    return workbook_views.preview_lead(build_workbooks(LEADS_DIR), filename)


@app.route("/api/leads/download/<path:filename>")
def download_lead(filename):
    return workbook_views.download_lead(build_workbooks(LEADS_DIR), filename)


# Rotas de Envio Automatico
@app.route("/api/send/files")
def send_files():
    files = []
    for f in sorted(LEADS_DIR.glob("*.xlsx"), key=lambda x: x.stat().st_mtime, reverse=True):
        files.append({"name": f.name, "path": str(f), "dir": "leads"})
    for f in sorted(BASE_DIR.glob("*.xlsx"), key=lambda x: x.stat().st_mtime, reverse=True):
        files.append({"name": f.name, "path": str(f), "dir": "raiz"})
    return jsonify({"files": files})


@app.route("/api/send/start", methods=["POST"])
def send_start():
    if _send_state["running"]:
        return jsonify({"error": "Ja esta rodando"}), 400
    data      = request.json or {}
    files     = data.get("files", [])
    channels  = data.get("channels", [])
    project   = data.get("project", "xiiter")
    priorities= data.get("priorities", ["Alta", "Media"])
    max_sends = int(data.get("max_sends", 20))
    templates = data.get("templates", {})
    limite_diario  = int(data.get("limite_diario",  50))
    delay_min      = int(data.get("delay_min",       20))
    delay_max      = int(data.get("delay_max",       45))
    pausa_a_cada   = int(data.get("pausa_a_cada",    10))
    pausa_duracao  = int(data.get("pausa_duracao",  300))
    nichos_filtro  = data.get("nichos_filtro",  [])
    cidades_filtro = data.get("cidades_filtro", [])
    if not files:    return jsonify({"error": "Selecione pelo menos uma planilha"}), 400
    if not channels: return jsonify({"error": "Selecione pelo menos um canal"}), 400
    _send_state["running"]     = True
    _send_state["should_stop"] = False
    _send_state["logs"]        = []
    for k in _send_state["stats"]: _send_state["stats"][k] = 0
    _send_state["progress"] = {"current":0,"total":max_sends,"percent":0,"label":""}
    _send_state["rate"].update({
        "limite_diario": limite_diario,
        "delay_min":     delay_min,
        "delay_max":     delay_max,
        "pausa_a_cada":  pausa_a_cada,
        "pausa_duracao": pausa_duracao,
        "pausando_ate":  "",
    })
    auto_conversa    = bool(data.get("auto_conversa", False))
    ac_modelo        = data.get("ac_modelo",     "llama3")
    ac_ollama_url    = data.get("ac_ollama_url", "http://localhost:11434")
    ac_intervalo     = int(data.get("ac_intervalo", 30))
    ac_pausa         = int(data.get("ac_pausa",     5))

    params = {"files":files,"channels":channels,"project":project,
              "priorities":priorities,"max_sends":max_sends,"templates":templates,
              "limite_diario":limite_diario,"delay_min":delay_min,"delay_max":delay_max,
              "pausa_a_cada":pausa_a_cada,"pausa_duracao":pausa_duracao,
              "nichos_filtro":nichos_filtro,"cidades_filtro":cidades_filtro,
              "auto_conversa":auto_conversa,"ac_modelo":ac_modelo,
              "ac_ollama_url":ac_ollama_url,"ac_intervalo":ac_intervalo,"ac_pausa":ac_pausa}
    threading.Thread(target=_send_worker, args=(params,), daemon=True).start()
    return jsonify({"ok": True})


@app.route("/api/send/stop", methods=["POST"])
def send_stop():
    _send_state["should_stop"] = True
    _send_notify({"type":"running","data":False})
    return jsonify({"ok": True})


@app.route("/api/send/stream")
def send_stream():
    return event_response(QueueEventSource(_send_subscribers), {
        "type": "init", "stats": dict(_send_state["stats"]), "running": _send_state["running"],
        "progress": dict(_send_state["progress"]),
    }, _send_state["logs"][-50:])


@app.route("/api/send/status")
def send_status():
    return jsonify({"running":_send_state["running"],"stats":dict(_send_state["stats"]),
                    "progress":dict(_send_state["progress"])})


@app.route("/api/send/relatorio")
def send_relatorio_json():
    """Endpoint JSON para o relatorio mobile."""
    ultimos_logs = _send_state["logs"][-30:]
    return jsonify({
        "running":       _send_state["running"],
        "stats":         dict(_send_state["stats"]),
        "progress":      dict(_send_state["progress"]),
        "rate":          dict(_send_state.get("rate", {})),
        "logs":          ultimos_logs,
        "ts":            datetime.now().strftime("%H:%M:%S"),
    })


@app.route("/api/autoconversa/start", methods=["POST"])
def autoconversa_start():
    """Inicia o Auto Conversa em background thread."""
    global _autoconv_agente
    if _autoconv_state["running"]:
        return jsonify({"error": "Auto Conversa ja esta rodando"}), 400
    if _send_state["running"]:
        return jsonify({"error": "Envio em andamento — aguarde terminar antes de iniciar o Auto Conversa"}), 400

    data = request.json or {}
    modelo    = data.get("modelo",    "llama3")
    ol_url    = data.get("ollama_url", "http://localhost:11434")
    intervalo = int(data.get("intervalo", 30))
    pausa     = int(data.get("pausa",    5))

    _autoconv_state["running"]     = True
    _autoconv_state["should_stop"] = False
    _autoconv_state["logs"]        = []
    _autoconv_state["modelo"]      = modelo
    _autoconv_state["intervalo"]   = intervalo
    _autoconv_state["pausa"]       = pausa
    for k in _autoconv_state["stats"]:
        _autoconv_state["stats"][k] = 0

    params = {"modelo": modelo, "ollama_url": ol_url, "intervalo": intervalo, "pausa": pausa}
    threading.Thread(target=_autoconv_worker, args=(params,), daemon=True).start()
    _autoconv_notify({"type": "running", "data": True})
    return jsonify({"ok": True, "modelo": modelo, "intervalo": intervalo})


@app.route("/api/autoconversa/stop", methods=["POST"])
def autoconversa_stop():
    """Para o Auto Conversa."""
    global _autoconv_agente
    _autoconv_state["should_stop"] = True
    if _autoconv_agente:
        _autoconv_agente._rodando = False
    _autoconv_notify({"type": "running", "data": False})
    return jsonify({"ok": True})


@app.route("/api/autoconversa/status")
def autoconversa_status():
    return jsonify({
        "running":   _autoconv_state["running"],
        "modelo":    _autoconv_state.get("modelo", "llama3"),
        "intervalo": _autoconv_state.get("intervalo", 30),
        "stats":     dict(_autoconv_state["stats"]),
    })


@app.route("/api/autoconversa/stream")
def autoconversa_stream():
    return event_response(QueueEventSource(_autoconv_subscribers), {
        "type": "init", "stats": dict(_autoconv_state["stats"]), "running": _autoconv_state["running"],
    }, _autoconv_state["logs"][-50:])


def _apply_conversation_config(config):
    if _autoconv_agente:
        try:
            _autoconv_agente.agente_cfg = config
        except Exception:
            pass


@app.route("/api/autoconversa/config", methods=["GET", "POST"])
def autoconversa_config():
    return conversation_views.configuration(build_conversation_records(LOGS_DIR), _apply_conversation_config)


@app.route("/api/autoconversa/historico")
def autoconversa_historico():
    return conversation_views.history(build_conversation_records(LOGS_DIR), _carregar_log_envios)


@app.route("/api/leads/historico")
def leads_historico():
    return outreach_views.history(build_outreach_log(_ENVIOS_LOG_FILE))


def _catalog():
    return build_catalog(LEADS_DIR, BASE_DIR, lambda: _carregar_log_envios().get("whatsapp", {}).keys())


@app.route("/api/leads/central")
def leads_central():
    return catalog_views.central(_catalog())


@app.route("/api/leads/filtros")
def leads_filtros():
    return catalog_views.facets(_catalog())


@app.route("/central")
def central_leads():
    return render_template("central.html")


@app.route("/relatorio")
def relatorio_mobile():
    return render_template("report.html")


# Log persistente de envios (anti-duplicata cross-session)
_ENVIOS_LOG_FILE = LOGS_DIR / "enviados_log.json"


def _carregar_log_envios() -> dict:
    return build_outreach_log(_ENVIOS_LOG_FILE).read()


def _salvar_log_envios(log: dict):
    build_outreach_log(_ENVIOS_LOG_FILE).write(log)


def _set_conversation_agent(agent):
    global _autoconv_agente
    _autoconv_agente = agent


def _autoconv_worker(params: dict):
    run_conversation(
        params, code_root=CODE_ROOT, state=_autoconv_state, log=_autoconv_log,
        notify=_autoconv_notify, load_module=_load_mod, set_agent=_set_conversation_agent,
    )


def _send_worker(params: dict):
    run_outreach(
        params, workspace=BASE_DIR, code_root=CODE_ROOT, leads_dir=LEADS_DIR,
        project_names=PROJECT_NAMES, project_urls=PROJECT_URLS, conversation_state=_autoconv_state,
        state=_send_state, log=_send_log, notify=_send_notify, load_sent=_carregar_log_envios,
        save_sent=_salvar_log_envios, run_conversation=_autoconv_worker, notify_conversation=_autoconv_notify,
    )


def _worker(params: dict):
    run_prospecting(
        params, code_root=CODE_ROOT, leads_dir=LEADS_DIR, prices=PRECOS_DEFAULT,
        state=_state, log=_log, notify=_notify, push_progress=_push_progress, push_stats=_push_stats,
    )



# CRM
@app.route("/api/crm", methods=["GET"])
def crm_get():
    return crm_views.get_board(build_crm(LEADS_DIR, _CRM_FILE, _carregar_log_envios))


@app.route("/api/crm/status", methods=["PATCH"])
def crm_update_status():
    return crm_views.update_status(build_crm(LEADS_DIR, _CRM_FILE, _carregar_log_envios))


# ENRIQUECIMENTO
@app.route("/api/enrich/site", methods=["POST"])
def enrich_site():
    """Analisa website: SSL, mobile, velocidade, CMS, problemas."""
    if not ENRICHER_OK:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    url = data.get("url", "")
    if not url:
        return jsonify({"erro": "URL nao informada"}), 400
    try:
        resultado = analisar_website(url)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@app.route("/api/enrich/seo", methods=["POST"])
def enrich_seo():
    """Analise SEO basica do site."""
    if not ENRICHER_OK:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    url   = data.get("url", "")
    nome  = data.get("nome", "")
    nicho = data.get("nicho", "")
    if not url:
        return jsonify({"erro": "URL nao informada"}), 400
    try:
        resultado = analisar_seo(url, nome, nicho)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@app.route("/api/enrich/redes", methods=["POST"])
def enrich_redes():
    """Busca redes sociais da empresa."""
    if not ENRICHER_OK:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data  = request.json or {}
    nome  = data.get("nome", "")
    site  = data.get("site", "")
    cidade= data.get("cidade", "")
    try:
        resultado = buscar_redes_sociais(nome, site, cidade)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@app.route("/api/enrich/emails", methods=["POST"])
def enrich_emails():
    """Extrai emails do site da empresa."""
    if not ENRICHER_OK:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    url  = data.get("url", "")
    if not url:
        return jsonify({"erro": "URL nao informada"}), 400
    try:
        emails = extrair_emails_do_site(url)
        return jsonify({"emails": emails, "total": len(emails)})
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@app.route("/api/enrich/telefone", methods=["POST"])
def enrich_telefone():
    """Busca informacoes de um numero de telefone."""
    if not ENRICHER_OK:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data   = request.json or {}
    numero = data.get("numero", "")
    if not numero:
        return jsonify({"erro": "Numero nao informado"}), 400
    try:
        resultado = buscar_dono_telefone(numero)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@app.route("/api/enrich/cnpj", methods=["POST"])
def enrich_cnpj_route():
    """Busca dados completos de um CNPJ (tenta 3 APIs)."""
    if not ENRICHER_OK:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    cnpj = re.sub(r"\D", "", data.get("cnpj", ""))
    if len(cnpj) != 14:
        return jsonify({"erro": "CNPJ invalido (precisa ter 14 digitos)"}), 400
    try:
        resultado = enriquecer_cnpj(cnpj)
        if not resultado:
            return jsonify({"erro": "CNPJ nao encontrado em nenhuma das APIs"}), 404
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@app.route("/api/enrich/score", methods=["POST"])
def enrich_score():
    """Calcula score de oportunidade de um lead."""
    if not ENRICHER_OK:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data = request.json or {}
    lead = data.get("lead", {})
    site = lead.get("website", lead.get("site", ""))
    if site:
        lead["_analise_site"] = analisar_website(site)
        lead["_seo"] = analisar_seo(site, lead.get("nome", ""), lead.get("nicho", ""))
    resultado = calcular_score_oportunidade(lead)
    return jsonify(resultado)


@app.route("/api/enrich/completo", methods=["POST"])
def enrich_completo():
    """Enriquecimento completo de um lead."""
    if not ENRICHER_OK:
        return jsonify({"erro": "Modulo enricher nao disponivel"}), 500
    data  = request.json or {}
    lead  = data.get("lead", {})
    opcoes = data.get("opcoes", {
        "site": True, "seo": True, "redes": True, "emails": True, "score": True
    })

    site  = lead.get("website", lead.get("site", ""))
    nome  = lead.get("nome", "")
    nicho = lead.get("nicho", "")
    resultado = dict(lead)

    if opcoes.get("site") and site:
        resultado["analise_site"] = analisar_website(site)

    if opcoes.get("seo") and site:
        resultado["seo"] = analisar_seo(site, nome, nicho)

    if opcoes.get("redes"):
        resultado["redes_sociais"] = buscar_redes_sociais(nome, site)

    if opcoes.get("emails") and site:
        resultado["emails_encontrados"] = extrair_emails_do_site(site)

    if opcoes.get("score"):
        lead_para_score = {**lead}
        if "analise_site" in resultado:
            lead_para_score["_analise_site"] = resultado["analise_site"]
        if "seo" in resultado:
            lead_para_score["_seo"] = resultado["seo"]
        if "redes_sociais" in resultado:
            lead_para_score["_redes"] = resultado["redes_sociais"]
        resultado["score"] = calcular_score_oportunidade(lead_para_score)

    return jsonify(resultado)


# CAPTCHA HANDLING
@app.route("/api/captcha/status", methods=["GET"])
def captcha_status():
    """Verifica se ha CAPTCHA aguardando resolucao."""
    return jsonify({
        "aguardando": _state.get("captcha_pendente", False),
        "msg": _state.get("captcha_msg", "")
    })


@app.route("/api/captcha/resolvido", methods=["POST"])
def captcha_resolvido():
    """Sinaliza que o usuario resolveu o CAPTCHA manualmente."""
    _state["captcha_pendente"] = False
    evt = _state.get("captcha_evento")
    if evt:
        evt.set()
    _log("CAPTCHA resolvido — continuando scraping...", "success")
    return jsonify({"ok": True})


def run(options: RuntimeOptions) -> None:
    local_url = f"http://127.0.0.1:{options.port}"
    print(f"ProspectFlow: {local_url}", flush=True)
    if options.host == "0.0.0.0":
        print("LAN mode: use only on a trusted network. This app has no built-in login.", flush=True)
        print(f"LAN: http://{_get_local_ip()}:{options.port}", flush=True)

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
