"""Run the existing discovery worker and relay its local progress events."""

import re
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path


def run_prospecting(
    params: dict,
    *,
    code_root: Path,
    leads_dir: Path,
    prices: dict,
    state: dict,
    log: Callable,
    notify: Callable,
    push_progress: Callable,
    push_stats: Callable,
):
    import importlib.util as ilu
    import subprocess

    spec    = ilu.spec_from_file_location("scraper", code_root / "core" / "scraper.py")
    scraper = ilu.module_from_spec(spec)
    scraper._GUI_MODE = True
    spec.loader.exec_module(scraper)

    orig = sys.stdout

    class _Writer:
        def write(self_, t):
            if t.strip():
                s = t.strip()
                if any(x in s for x in ("leads salvos","salvo")):
                    lvl = "success"
                elif "ERRO" in s or "erro" in s or "Erro" in s:
                    lvl = "error"
                elif any(x in s for x in ("Aviso","Duplicado","pulando","interrompido")):
                    lvl = "warn"
                elif any(x in s for x in ("---","===","Buscando","Max:")):
                    lvl = "dim"
                else:
                    lvl = "info"
                log(s, lvl)
        def flush(self_): pass

    sys.stdout = _Writer()

    cidades           = params["cidades"];   nichos      = params["nichos"]
    max_leads         = params["max_leads"]; auto_save   = params["auto_save"]
    buscar_cnpj       = params["cnpj"];      precos      = params["precos"]
    gerar_email       = params["gerar_email"]; moeda     = params["moeda"]
    retype             = params.get("retype", False)
    retype_prioridades = params.get("retype_prioridades", ["Alta"])
    total  = len(cidades) * len(nichos)
    feitos = 0

    def _on_lead(lead):
        if retype and retype_prioridades:
            if not any(p in lead.get("prioridade", "") for p in retype_prioridades):
                try:
                    scraper._g["leads"].remove(lead)
                except (ValueError, AttributeError):
                    pass
                return

        retype_count[0] += 1
        if retype_count[0] >= max_leads:
            scraper._g["interrompido"] = True

        p = int(precos.get(nicho_atual[0], prices.get(nicho_atual[0], 2000)))
        lead["preco"] = f"R$ {p:,.0f}".replace(",",".") if moeda == "BRL" else f"${p}"
        st = lead.get("site_tipo","")
        state["stats"]["total"]   += 1
        if st == "sem_site":       state["stats"]["sem_site"] += 1
        elif st == "apenas_social":state["stats"]["social"]   += 1
        else:                      state["stats"]["site"]     += 1
        if lead.get("whatsapp"):   state["stats"]["wpp"]      += 1
        if lead.get("cnpj"):       state["stats"]["cnpj"]     += 1
        if lead.get("email"):      state["stats"]["email"]    += 1
        if lead.get("instagram"):  state["stats"]["insta"]    += 1
        push_stats()

    nicho_atual  = [""]
    retype_count = [0]

    try:
        for nicho in nichos:
            nicho_atual[0] = nicho
            for cidade in cidades:
                if state["should_stop"]:
                    log("Scraping interrompido pelo usuario.", "warn")
                    break

                log(f"[{feitos+1}/{total}]  {nicho}  ->  {cidade}", "info")
                state["progress"]["label"] = f"{nicho} em {cidade}"
                push_progress()

                safe = lambda s: re.sub(r"[^\w]", "_", s)
                ts   = datetime.now().strftime("%Y%m%d_%H%M")
                out  = str(leads_dir / f"{safe(nicho)}_{safe(cidade)}_{ts}.xlsx")

                EXPANSOES_RETYPE = [
                    "",
                    " Zona Norte",
                    " Zona Sul",
                    " Zona Leste",
                    " Zona Oeste",
                    " Centro",
                    " regiao metropolitana",
                ]
                scraper_max = min(max_leads * 4, 200) if (retype and retype_prioridades) else max_leads

                if retype and retype_prioridades:
                    collected_leads = []
                    seen_keys       = set()

                    for exp_idx, expansao in enumerate(EXPANSOES_RETYPE):
                        if state["should_stop"]:
                            break
                        if len(collected_leads) >= max_leads:
                            break

                        cidade_busca = cidade + expansao

                        if exp_idx > 0:
                            log(
                                f"Expandindo busca -> '{cidade_busca}' "
                                f"({len(collected_leads)}/{max_leads} coletados)",
                                "info",
                            )
                            state["progress"]["label"] = f"{nicho} em {cidade_busca}"
                            push_progress()

                        retype_count[0]            = len(collected_leads)
                        scraper._g["interrompido"] = False
                        scraper._g["leads"]        = []
                        scraper._g["arquivo"]      = ""

                        try:
                            batch = scraper.scrape_google_maps(
                                nicho=nicho, cidade=cidade_busca,
                                max_leads=scraper_max,
                                buscar_cnpj_flag=buscar_cnpj,
                                salvar_a_cada=auto_save,
                                on_lead=_on_lead,
                            )
                        except Exception as e:
                            log(f"Erro na expansao '{cidade_busca}': {e}", "error")
                            continue

                        if state["should_stop"]:
                            collected_leads += [
                                l for l in batch
                                if (l["nome"].lower().strip(),
                                    l.get("endereco","")[:25].lower())
                                not in seen_keys
                            ]
                            break

                        novos = 0
                        for lead in batch:
                            key = (lead["nome"].lower().strip(),
                                   lead.get("endereco", "")[:25].lower())
                            if key not in seen_keys:
                                seen_keys.add(key)
                                collected_leads.append(lead)
                                novos += 1
                                if len(collected_leads) >= max_leads:
                                    break

                        log(
                            f"+{novos} novos nesta busca | "
                            f"acumulado: {len(collected_leads)}/{max_leads}",
                            "info",
                        )

                    leads = collected_leads[:max_leads]

                else:
                    scraper._g["interrompido"] = False
                    scraper._g["leads"]        = []
                    scraper._g["arquivo"]      = out
                    retype_count[0]            = 0

                    try:
                        leads = scraper.scrape_google_maps(
                            nicho=nicho, cidade=cidade, max_leads=max_leads,
                            buscar_cnpj_flag=buscar_cnpj, salvar_a_cada=auto_save,
                            on_lead=_on_lead,
                        )
                    except Exception as e:
                        log(f"Erro: {e}", "error")
                        feitos += 1
                        continue

                if state["should_stop"]:
                    if leads:
                        scraper.salvar_xlsx(leads, out)
                    break

                if leads:
                    if retype and retype_prioridades:
                        label = " + ".join(retype_prioridades)
                        log(f"Retype ({label}): {len(leads)} leads coletados no total", "info")

                    scraper.salvar_xlsx(leads, out)
                    log(f"{len(leads)} leads salvos: {Path(out).name}", "success")
                    notify({"type":"file_added"})

                    if gerar_email:
                        log(f"Gerando emails para {Path(out).name}...", "info")
                        try:
                            r = subprocess.run(
                                [sys.executable, "-m", "core.email_generator",
                                 "--leads", out, "--fallback"],
                                capture_output=True, text=True, encoding="utf-8", timeout=300
                            )
                            if r.stdout:
                                for line in r.stdout.split("\n"):
                                    if line.strip():
                                        log(line.strip(), "info")
                        except Exception as e:
                            log(f"Erro gerador email: {e}", "error")
                else:
                    try:
                        Path(out).unlink(missing_ok=True)
                    except Exception:
                        pass
                    log(f"Nenhum lead para {nicho} em {cidade}.", "warn")

                feitos += 1
                state["progress"] = {"current":feitos,"total":total,
                                      "percent":int(feitos/total*100),"label":""}
                push_progress()

            else:
                continue
            break

    finally:
        sys.stdout = orig
        state["running"]     = False
        state["should_stop"] = False
        push_stats()
        push_progress()
        notify({"type":"running","data":False})
        log(f"Concluido. {feitos}/{total} buscas  |  {state['stats']['total']} leads totais.", "success")
