"""Compute the existing sales-opportunity score from supplied facts."""

from collections.abc import Mapping
from typing import Any, TypedDict


class Score(TypedDict):
    score: int
    prioridade: str
    motivos: list[str]


def calcular_score_oportunidade(lead: Mapping[str, Any]) -> Score:
    """
    Calcula pontuação de oportunidade de venda (0 a 100).
    Quanto MAIOR o score, MAIOR a oportunidade (lead mais quente).
    """
    score = 0
    motivos = []

    site = lead.get("website", "") or lead.get("site", "")

    if not site or str(site).strip() in ["", "N/A", "-"]:
        score += 35
        motivos.append("Sem website (+35)")
    else:
        analise = lead.get("_analise_site", {})
        if analise:
            if not analise.get("funciona", True):
                score += 25
                motivos.append("Site fora do ar (+25)")
            elif analise.get("velocidade") == "lento":
                score += 10
                motivos.append("Site lento (+10)")
            if not analise.get("mobile_friendly", True):
                score += 10
                motivos.append("Nao e responsivo/mobile (+10)")
            if analise.get("ano_copyright"):
                try:
                    if int(analise.get("ano_copyright", "2024")) < 2021:
                        score += 10
                        motivos.append("Site desatualizado (+10)")
                except Exception:
                    pass

        seo = lead.get("_seo", {})
        if seo and seo.get("score", 100) < 40:
            score += 15
            motivos.append(f"SEO fraco ({seo.get('score', 0)}/100) (+15)")

    # Redes sociais
    redes = lead.get("_redes", {})
    redes_ativas = sum(1 for v in (redes or {}).values() if v)
    if redes_ativas == 0:
        score += 10
        motivos.append("Sem redes sociais (+10)")

    # Reviews
    try:
        reviews = int(
            str(lead.get("reviews", lead.get("num_reviews", lead.get("avaliacoes", "0"))))
            .replace(",", "")
            .split()[0]
        )
        if reviews < 5:
            score += 10
            motivos.append(f"Poucos reviews ({reviews}) (+10)")
        elif reviews < 20:
            score += 5
    except Exception:
        pass

    # Rating
    try:
        rating_raw = str(lead.get("rating", lead.get("nota", "5"))).replace(",", ".")
        rating = float(rating_raw)
        if rating < 3.5:
            score += 5
            motivos.append(f"Rating baixo ({rating}) (+5)")
    except Exception:
        pass

    score = min(score, 100)

    if score >= 70:
        prioridade = "ALTA"
    elif score >= 40:
        prioridade = "MEDIA"
    else:
        prioridade = "BAIXA"

    return {
        "score": score,
        "prioridade": prioridade,
        "motivos": motivos,
    }
