"""Classify a Brazilian phone number without looking it up."""

import re


def classificar_telefone(numero: str) -> str:
    """Classifica número como celular, fixo ou desconhecido."""
    num = re.sub(r"\D", "", numero)
    if num.startswith("55"):
        num = num[2:]
    if len(num) == 11 and num[2] == "9":
        return "celular"
    if len(num) == 10 and num[2] in "2345":
        return "fixo"
    if len(num) == 11 and num[2] in "2345":
        return "fixo"
    if len(num) in (10, 11):
        return "celular"
    return "desconhecido"
