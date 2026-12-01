import json

from django.test import TestCase

from .gateway import luhn_valido
from .models import Pagamento


class GatewayTests(TestCase):
    def test_luhn(self):
        self.assertTrue(luhn_valido("4111111111111111"))
        self.assertTrue(luhn_valido("4000000000000002"))
        self.assertFalse(luhn_valido("4111111111111112"))


class PagamentoApiTests(TestCase):
    def post(self, url, dados):
        return self.client.post(url, data=json.dumps(dados), content_type="application/json")

    def criar(self, **extra):
        dados = {"referencia": "insc-1", "valor": "50.00", "metodo": "CARTAO", "cartao_numero": "4111 1111 1111 1111"}
        dados.update(extra)
        return self.post("/api/pagamentos/", dados)

    def test_cartao_aprovado(self):
        resp = self.criar()
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()["status"], "APROVADO")
        self.assertEqual(resp.json()["cartao_final"], "1111")

    def test_cartao_recusado_pela_operadora(self):
        resp = self.criar(cartao_numero="4000000000000002")
        self.assertEqual(resp.json()["status"], "RECUSADO")

    def test_cartao_invalido(self):
        resp = self.criar(cartao_numero="1234")
        self.assertEqual(resp.json()["status"], "RECUSADO")
        self.assertIn("inválido", resp.json()["motivo"])

    def test_pix_aprovado(self):
        resp = self.criar(metodo="PIX", cartao_numero="")
        self.assertEqual(resp.json()["status"], "APROVADO")

    def test_idempotente_por_referencia(self):
        primeiro = self.criar()
        segundo = self.criar(cartao_numero="4000000000000002")
        self.assertEqual(segundo.status_code, 200)
        self.assertEqual(primeiro.json()["id"], segundo.json()["id"])
        self.assertEqual(Pagamento.objects.count(), 1)

    def test_validacao(self):
        self.assertEqual(self.criar(valor="0").status_code, 400)
        self.assertEqual(self.criar(valor="abc").status_code, 400)
        self.assertEqual(self.criar(metodo="BOLETO").status_code, 400)
        self.assertEqual(self.criar(referencia="").status_code, 400)

    def test_estorno_idempotente(self):
        self.criar()
        url = "/api/pagamentos/referencia/insc-1/estorno/"
        self.assertEqual(self.client.post(url).json()["status"], "ESTORNADO")
        self.assertEqual(self.client.post(url).json()["status"], "ESTORNADO")
        self.assertEqual(self.client.post("/api/pagamentos/referencia/outra/estorno/").status_code, 404)

    def test_listagem_com_resumo(self):
        self.criar()
        self.criar(referencia="insc-2", cartao_numero="4000000000000002")
        dados = self.client.get("/api/pagamentos/").json()
        self.assertEqual(len(dados["resultados"]), 2)
        self.assertEqual(dados["resumo"]["APROVADO"]["total"], "50.00")
