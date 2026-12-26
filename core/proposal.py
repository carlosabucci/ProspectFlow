"""
Gerador de proposta comercial em HTML.
"""

import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from decimal import Decimal
from html import escape
from typing import Any, TypedDict


class ServicePrice(TypedDict):
    de: int
    por: int
    descricao: str


PRECOS_PADRAO: dict[str, ServicePrice] = {
    "site_institucional": {
        "de": 2500,
        "por": 1800,
        "descricao": "Site institucional profissional com até 5 páginas",
    },
    "landing_page": {"de": 1500, "por": 997, "descricao": "Landing page de alta conversão"},
    "loja_virtual": {
        "de": 5000,
        "por": 3500,
        "descricao": "Loja virtual completa com carrinho e pagamento",
    },
    "redesign": {"de": 2000, "por": 1400, "descricao": "Redesign completo do site atual"},
    "manutencao": {
        "de": 400,
        "por": 290,
        "descricao": "Manutenção mensal (suporte + atualizações)",
    },
    "seo": {"de": 1200, "por": 890, "descricao": "Pacote SEO mensal (3 meses mínimo)"},
    "google_ads": {"de": 800, "por": 600, "descricao": "Gestão Google Ads mensal"},
}


UI_SERVICES: dict[str, ServicePrice] = {
    "site": {"de": 1500, "por": 1500, "descricao": "Site profissional"},
    "social": {"de": 600, "por": 600, "descricao": "Gestão de redes sociais"},
    "ads": {"de": 1200, "por": 1200, "descricao": "Google / Meta Ads"},
    "email_mkt": {"de": 400, "por": 400, "descricao": "Email marketing"},
    "chatbot": {"de": 900, "por": 900, "descricao": "Chatbot / IA"},
    "logo": {"de": 700, "por": 700, "descricao": "Identidade visual"},
    "consultoria": {"de": 500, "por": 500, "descricao": "Consultoria digital"},
}
CATALOG = {**PRECOS_PADRAO, **UI_SERVICES}
PROPOSAL_CHOICES = (
    ("site", UI_SERVICES["site"]["descricao"], UI_SERVICES["site"]["por"]),
    ("seo", "SEO / Google", 800),  # Existing browser default; the unpriced API default stays 890.
    *((key, item["descricao"], item["por"]) for key, item in UI_SERVICES.items() if key != "site"),
)
PRICE_PATTERN = re.compile(r"[0-9]{1,12}(?:\.[0-9]{1,2})?")


def _text(value: object) -> str:
    return escape(str(value if value is not None else ""))


def _price(value: object) -> Decimal:
    if not isinstance(value, (int, float, str)) or not PRICE_PATTERN.fullmatch(str(value)):
        raise ValueError("Informe um preço não negativo com até duas casas decimais")
    return Decimal(str(value))


def _brl(value: Decimal) -> str:
    digits = 0 if value == value.to_integral_value() else 2
    return "R$ " + format(value, f",.{digits}f").translate(str.maketrans(".,", ",."))


def gerar_proposta_html(
    lead: Mapping[str, Any],
    autor: Mapping[str, Any],
    servicos_selecionados: Sequence[str] | None = None,
    precos: Mapping[str, object] | None = None,
) -> str:
    """Render a local proposal preview using the selected services and prices."""
    nome_empresa = _text(lead.get("empresa") or lead.get("nome") or "Empresa")
    nicho = _text(str(lead.get("nicho") or "").title())
    cidade = _text(lead.get("cidade"))

    if not servicos_selecionados:
        primary = "redesign" if lead.get("website") else "site_institucional"
        servicos_selecionados = [primary, "seo"]

    service_rows = []
    total_de = Decimal(0)
    total_por = Decimal(0)
    for key in dict.fromkeys(servicos_selecionados):
        if key not in CATALOG:
            raise ValueError("Selecione serviços disponíveis no catálogo")
        item = CATALOG[key]
        reference = Decimal(item["de"])
        offered = _price((precos or {}).get(key, item["por"]))
        total_de += reference
        total_por += offered
        comparison = _brl(reference) if reference > offered else ""
        service_rows.append(f"""<tr>
            <td>{_text(item["descricao"])}</td>
            <td class="reference-price">{comparison}</td>
            <td class="offered-price">{_brl(offered)}</td>
        </tr>""")
    servicos_html = "".join(service_rows)
    total_ref = f'<div class="de">De {_brl(total_de)}</div>' if total_de > total_por else ""

    data_hoje = datetime.now().strftime("%d/%m/%Y")
    context_line = " · ".join(part for part in (nicho, cidade, f"Emitida em {data_hoje}") if part)
    analysis = lead.get("_analise_site", {})
    analysis = analysis if isinstance(analysis, dict) else {}
    problems = analysis.get("problemas") or []
    opportunities = analysis.get("oportunidades") or []
    problems = problems if isinstance(problems, list) else []
    opportunities = opportunities if isinstance(opportunities, list) else []
    problems_html = "".join(f"<li>{_text(value)}</li>" for value in problems)
    opportunities_html = "".join(f"<li>{_text(value)}</li>" for value in opportunities)
    diagnostic = (
        f'<div class="card"><h2>Diagnóstico digital</h2><ul class="problem-list">{problems_html}</ul>'
        f'<ul class="opp-list">{opportunities_html}</ul></div>'
        if problems_html or opportunities_html
        else ""
    )
    contact_name = _text(autor.get("nome") or "Desenvolvedor Web")
    contact_details = " · ".join(
        _text(autor.get(key)) for key in ("email", "site") if autor.get(key)
    )
    contact_number = re.sub(r"[^0-9]", "", str(autor.get("whatsapp") or ""))
    contact_link = (
        f'<a href="https://wa.me/{contact_number}">Fale comigo no WhatsApp</a>'
        if contact_number
        else ""
    )

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Proposta Comercial — {nome_empresa}</title>
<style>
  body {{ font-family: 'Segoe UI', sans-serif; color: #333; max-width: 800px; margin: 0 auto; padding: 40px 20px; background: #f9f9f9; }}
  .header {{ background: #fff; border: 1px solid #e1e1e5; color: #1d1d1f; padding: 32px; border-radius: 16px; margin-bottom: 20px; }}
  .header h1 {{ margin: 0 0 8px; font-size: 28px; font-weight: 600; overflow-wrap: anywhere; }}
  .header p {{ margin: 0; color: #57575d; }}
  .card {{ background: white; border-radius: 12px; padding: 30px; margin-bottom: 20px; box-shadow: 0 2px 12px rgba(0,0,0,0.06); }}
  .price-box {{ background: linear-gradient(135deg, #2d6a4f, #40916c); color: white; border-radius: 12px; padding: 24px; text-align: center; }}
  .price-box .de {{ font-size: 18px; opacity: 0.7; text-decoration: line-through; }}
  .price-box .por {{ font-size: 36px; font-weight: 600; color: #005ea8; font-variant-numeric: tabular-nums; }}
  .footer {{ text-align: center; color: #999; font-size: 13px; margin-top: 30px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  td {{ padding: 12px; border-bottom: 1px solid #eee; }}
  .reference-price {{ text-align: right; color: #666; text-decoration: line-through; }}
  .offered-price {{ text-align: right; font-weight: 600; color: #2d6a4f; }}
  .problem-list li {{ margin-bottom: 8px; color: #c0392b; }}
  .opp-list li {{ margin-bottom: 8px; color: #27ae60; }}
  .cta {{ background: #1a1a2e; color: white; padding: 20px 30px; border-radius: 12px; text-align: center; }}
  .cta a {{ color: #c7e1fc; text-decoration: none; font-weight: bold; font-size: 18px; }}
</style>
</head>
<body>

<div class="header">
  <h1>Proposta para {nome_empresa}</h1>
  <p>{context_line}</p>
</div>

{diagnostic}

<div class="card">
  <h2 style="margin-top:0">Serviços propostos</h2>
  <table>
    <thead>
      <tr style="background:#f5f5f5">
        <th style="padding:12px;text-align:left">Serviço</th>
        <th style="padding:12px;text-align:right">De</th>
        <th style="padding:12px;text-align:right">Por</th>
      </tr>
    </thead>
    <tbody>
      {servicos_html}
    </tbody>
  </table>
</div>

<div class="price-box">
  {total_ref}
  <div class="por">{_brl(total_por)}</div>
  <div style="margin-top:8px;opacity:0.9">Investimento total</div>
  <div style="margin-top:16px;font-size:13px;opacity:0.7">Proposta válida por 7 dias · Parcelamento disponível</div>
</div>

<div class="card" style="margin-top:20px">
  <h2 style="margin-top:0">O que está incluído</h2>
  <ul>
    <li>Design profissional e moderno</li>
    <li>Totalmente responsivo (celular, tablet, desktop)</li>
    <li>Integração com WhatsApp e Google Maps</li>
    <li>Domínio e hospedagem no 1º ano</li>
    <li>30 dias de suporte pós-entrega</li>
    <li>Treinamento para editar conteúdo</li>
  </ul>
</div>

<div class="cta">
  <p style="margin:0 0 8px;font-size:15px">Pronto para transformar a presença digital de {nome_empresa}?</p>
  <p>{contact_name}</p>
  {contact_link}
  <p style="margin:8px 0 0;font-size:13px;opacity:0.6">{contact_details}</p>
</div>

<div class="footer">
  <p>Proposta elaborada exclusivamente para {nome_empresa} · {data_hoje}</p>
</div>

</body>
</html>"""

    return html
