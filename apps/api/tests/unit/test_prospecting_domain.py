"""Characterize the pure scoring and phone-category contracts."""

from unittest import TestCase

from prospectflow.domain.prospecting.contact import classificar_telefone
from prospectflow.domain.prospecting.scoring import calcular_score_oportunidade


class ProspectingDomainTest(TestCase):
    def test_phones_keep_the_existing_fallback_categories(self) -> None:
        self.assertEqual(classificar_telefone("+55 (43) 90000-0000"), "celular")
        self.assertEqual(classificar_telefone("43 3000-0000"), "fixo")
        self.assertEqual(classificar_telefone(""), "desconhecido")

    def test_score_keeps_weights_precedence_cap_and_reason_order(self) -> None:
        result = calcular_score_oportunidade(
            {
                "site": "https://example.invalid",
                "_analise_site": {
                    "funciona": False,
                    "velocidade": "lento",
                    "mobile_friendly": False,
                    "ano_copyright": "2020",
                },
                "_seo": {"score": 20},
                "reviews": "4",
                "rating": "3,2",
            }
        )
        self.assertEqual(result["score"], 85)
        self.assertEqual(result["prioridade"], "ALTA")
        self.assertEqual(result["motivos"][0], "Site fora do ar (+25)")
        self.assertNotIn("Site lento (+10)", result["motivos"])
        self.assertEqual(result["motivos"][-1], "Rating baixo (3.2) (+5)")
