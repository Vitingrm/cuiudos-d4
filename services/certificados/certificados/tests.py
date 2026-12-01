import json
from datetime import datetime, timezone as dt_timezone

from django.test import TestCase

from .models import Certificado

DADOS = {
    "referencia": "insc-1",
    "participante_nome": "Ada <b>Lovelace</b>",
    "participante_email": "ada@example.com",
    "evento_titulo": "Semana de Computação",
    "carga_horaria": 8,
    "data_evento": "2026-10-10",
}


class CertificadoApiTests(TestCase):
    def emitir(self, **extra):
        dados = {**DADOS, **extra}
        return self.client.post("/api/certificados/", data=json.dumps(dados), content_type="application/json")

    def test_emissao_e_validacao(self):
        resp = self.emitir()
        self.assertEqual(resp.status_code, 201)
        codigo = resp.json()["codigo"]
        self.assertEqual(len(codigo), 12)

        validacao = self.client.get(f"/api/certificados/{codigo.lower()}/").json()
        self.assertTrue(validacao["valido"])
        self.assertNotIn("participante_email", validacao)

    def test_idempotente_por_referencia(self):
        a = self.emitir().json()
        b = self.emitir(participante_nome="Outro").json()
        self.assertEqual(a["codigo"], b["codigo"])
        self.assertEqual(Certificado.objects.count(), 1)

    def test_codigo_inexistente(self):
        resp = self.client.get("/api/certificados/NAOEXISTE/")
        self.assertEqual(resp.status_code, 404)
        self.assertFalse(resp.json()["valido"])

    def test_validacao_de_campos(self):
        self.assertEqual(self.emitir(referencia="r2", carga_horaria=0).status_code, 400)
        self.assertEqual(self.emitir(referencia="r3", data_evento="10/10/2026").status_code, 400)
        self.assertEqual(self.emitir(referencia="r4", participante_nome="").status_code, 400)

    def test_impressao_escapa_html(self):
        codigo = self.emitir().json()["codigo"]
        resp = self.client.get(f"/api/certificados/{codigo}/imprimir/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Ada &lt;b&gt;Lovelace&lt;/b&gt;")
        self.assertContains(resp, codigo)

    def test_impressao_usa_horario_local(self):
        codigo = self.emitir().json()["codigo"]
        # 22:58 UTC = 19:58 em SP
        Certificado.objects.filter(codigo=codigo).update(emitido_em=datetime(2026, 11, 30, 22, 58, tzinfo=dt_timezone.utc))
        resp = self.client.get(f"/api/certificados/{codigo}/imprimir/")
        self.assertContains(resp, "19:58")
        self.assertNotContains(resp, "22:58")
