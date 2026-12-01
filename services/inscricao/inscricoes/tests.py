import json
import socket
import urllib.error
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from . import clientes
from .models import Evento, Inscricao

ADMIN = {"HTTP_X_ADMIN_TOKEN": "segredo"}
APROVADO = {"id": "pag-1", "status": "APROVADO", "motivo": ""}
RECUSADO = {"id": "pag-2", "status": "RECUSADO", "motivo": "Pagamento recusado pela operadora."}

criar_pagamento = mock.patch("inscricoes.clientes.criar_pagamento")
estornar_pagamento = mock.patch("inscricoes.clientes.estornar_pagamento")
emitir_certificado = mock.patch("inscricoes.clientes.emitir_certificado")


@override_settings(ADMIN_TOKEN="segredo")
class Base(TestCase):
    def setUp(self):
        self.evento = Evento.objects.create(
            titulo="Semana de Computação",
            data_inicio=timezone.now() + timedelta(days=10),
            carga_horaria=8,
            preco=Decimal("50.00"),
            vagas=2,
        )

    def post(self, url, dados=None, **extra):
        return self.client.post(url, data=json.dumps(dados or {}), content_type="application/json", **extra)

    def inscrever(self, email="ada@example.com", evento=None, **extra):
        dados = {
            "evento_id": (evento or self.evento).id,
            "nome": "Ada Lovelace",
            "email": email,
            "pagamento": {"metodo": "CARTAO", "cartao_numero": "4111111111111111"},
        }
        dados.update(extra)
        return self.post("/api/inscricoes/", dados)


class EventoTests(Base):
    def test_listagem_publica_com_vagas(self):
        dados = self.client.get("/api/eventos/").json()
        self.assertEqual(dados["resultados"][0]["vagas_disponiveis"], 2)

    def test_criacao_exige_token(self):
        corpo = {"titulo": "Novo", "data_inicio": "2030-01-01T09:00", "vagas": 10}
        self.assertEqual(self.post("/api/eventos/", corpo).status_code, 401)
        resp = self.post("/api/eventos/", corpo, **ADMIN)
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()["preco"], "0.00")

    def test_criacao_valida_campos(self):
        self.assertEqual(self.post("/api/eventos/", {"titulo": "X", "data_inicio": "ontem"}, **ADMIN).status_code, 400)
        corpo = {"titulo": "X", "data_inicio": "2030-01-01T09:00", "vagas": 0}
        self.assertEqual(self.post("/api/eventos/", corpo, **ADMIN).status_code, 400)


class SagaInscricaoTests(Base):
    @criar_pagamento
    def test_fluxo_feliz(self, pagar):
        pagar.return_value = APROVADO
        resp = self.inscrever()
        self.assertEqual(resp.status_code, 201)
        dados = resp.json()
        self.assertEqual(dados["status"], "CONFIRMADA")
        self.assertEqual(dados["pagamento_id"], "pag-1")
        self.assertEqual([h["etapa"] for h in dados["historico"]], ["INSCRICAO", "PAGAMENTO"])
        pagar.assert_called_once_with(dados["id"], Decimal("50.00"), "CARTAO", "4111111111111111")

    @criar_pagamento
    def test_pagamento_recusado_libera_vaga(self, pagar):
        pagar.return_value = RECUSADO
        dados = self.inscrever().json()
        self.assertEqual(dados["status"], "PAGAMENTO_RECUSADO")
        self.assertIn("operadora", dados["motivo"])
        self.assertEqual(dados["historico"][-1]["resultado"], "COMPENSACAO")
        evento = self.client.get(f"/api/eventos/{self.evento.id}/").json()
        self.assertEqual(evento["vagas_disponiveis"], 2)

    @estornar_pagamento
    @criar_pagamento
    def test_pagamento_indisponivel_compensa(self, pagar, estornar):
        pagar.side_effect = clientes.ServicoIndisponivel("fora do ar")
        estornar.side_effect = clientes.ErroRemoto(404, {"erro": "Pagamento não encontrado."})
        dados = self.inscrever().json()
        self.assertEqual(dados["status"], "CANCELADA")
        etapas = [(h["etapa"], h["resultado"]) for h in dados["historico"]]
        self.assertIn(("PAGAMENTO", "FALHA"), etapas)
        self.assertIn(("INSCRICAO", "COMPENSACAO"), etapas)
        estornar.assert_called_once_with(dados["id"])

    @estornar_pagamento
    @criar_pagamento
    def test_pagamento_inalcancavel_nao_tenta_estorno(self, pagar, estornar):
        pagar.side_effect = clientes.ServicoInalcancavel("conexão recusada")
        dados = self.inscrever().json()
        self.assertEqual(dados["status"], "CANCELADA")
        etapas = [(h["etapa"], h["resultado"]) for h in dados["historico"]]
        self.assertEqual(etapas, [("INSCRICAO", "OK"), ("PAGAMENTO", "FALHA"), ("INSCRICAO", "COMPENSACAO")])
        estornar.assert_not_called()

    @criar_pagamento
    def test_evento_gratuito_nao_chama_pagamento(self, pagar):
        gratuito = Evento.objects.create(titulo="Grátis", data_inicio=timezone.now(), preco=0, vagas=5)
        dados = self.inscrever(evento=gratuito, pagamento=None).json()
        self.assertEqual(dados["status"], "CONFIRMADA")
        pagar.assert_not_called()

    @criar_pagamento
    def test_sem_vagas_e_email_duplicado(self, pagar):
        pagar.return_value = APROVADO
        self.assertEqual(self.inscrever("a@example.com").status_code, 201)
        self.assertEqual(self.inscrever("A@example.com").status_code, 409)
        self.assertEqual(self.inscrever("b@example.com").status_code, 201)
        resp = self.inscrever("c@example.com")
        self.assertEqual(resp.status_code, 409)
        self.assertIn("vagas", resp.json()["erro"])

    def test_validacao_de_entrada(self):
        self.assertEqual(self.inscrever(email="invalido").status_code, 400)
        self.assertEqual(self.inscrever(nome="").status_code, 400)
        self.assertEqual(self.inscrever(pagamento={"metodo": "BOLETO"}).status_code, 400)
        self.assertEqual(self.inscrever(evento_id=999).status_code, 404)
        self.assertEqual(Inscricao.objects.count(), 0)


class CancelamentoTests(Base):
    @estornar_pagamento
    @criar_pagamento
    def test_cancelamento_estorna_pagamento(self, pagar, estornar):
        pagar.return_value = APROVADO
        estornar.return_value = {"status": "ESTORNADO"}
        inscricao_id = self.inscrever().json()["id"]
        dados = self.post(f"/api/inscricoes/{inscricao_id}/cancelar/").json()
        self.assertEqual(dados["status"], "CANCELADA")
        estornar.assert_called_once_with(inscricao_id)

    @estornar_pagamento
    @criar_pagamento
    def test_cancelamento_falha_se_estorno_indisponivel(self, pagar, estornar):
        pagar.return_value = APROVADO
        estornar.side_effect = clientes.ServicoIndisponivel("fora")
        inscricao_id = self.inscrever().json()["id"]
        resp = self.post(f"/api/inscricoes/{inscricao_id}/cancelar/")
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(Inscricao.objects.get(pk=inscricao_id).status, "CONFIRMADA")


class PresencaECertificadoTests(Base):
    def setUp(self):
        super().setUp()
        with mock.patch("inscricoes.clientes.criar_pagamento", return_value=APROVADO):
            self.inscricao_id = self.inscrever().json()["id"]
        self.url = f"/api/inscricoes/{self.inscricao_id}/presenca/"

    def test_presenca_exige_token(self):
        self.assertEqual(self.post(self.url).status_code, 401)

    @emitir_certificado
    def test_presenca_emite_certificado(self, emitir):
        emitir.return_value = {"codigo": "ABC123DEF456"}
        dados = self.post(self.url, **ADMIN).json()
        self.assertEqual(dados["status"], "CONCLUIDA")
        self.assertEqual(dados["certificado_codigo"], "ABC123DEF456")
        self.assertTrue(dados["presenca_confirmada"])
        self.assertEqual(emitir.call_args.kwargs["carga_horaria"], 8)
        self.assertEqual(self.post(f"/api/inscricoes/{self.inscricao_id}/cancelar/").status_code, 409)

    @emitir_certificado
    def test_falha_no_certificado_pode_ser_reprocessada(self, emitir):
        emitir.side_effect = clientes.ServicoIndisponivel("fora")
        dados = self.post(self.url, **ADMIN).json()
        self.assertEqual(dados["status"], "CONFIRMADA")
        self.assertTrue(dados["presenca_confirmada"])

        emitir.side_effect = None
        emitir.return_value = {"codigo": "XYZ"}
        dados = self.post(self.url, **ADMIN).json()
        self.assertEqual(dados["status"], "CONCLUIDA")
        self.assertEqual(dados["motivo"], "")

    @emitir_certificado
    @criar_pagamento
    def test_relatorio(self, pagar, emitir):
        emitir.return_value = {"codigo": "C1"}
        self.post(self.url, **ADMIN)
        pagar.return_value = RECUSADO
        self.inscrever("b@example.com")
        dados = self.client.get("/api/relatorios/", **ADMIN).json()
        linha = dados["eventos"][0]
        self.assertEqual(linha["concluidas"], 1)
        self.assertEqual(linha["pagamentos_recusados"], 1)
        self.assertEqual(linha["receita"], "50.00")
        self.assertEqual(dados["totais"]["certificados"], 1)


class ClassificacaoFalhasTests(TestCase):
    def chamar_com(self, erro):
        with mock.patch("urllib.request.urlopen", side_effect=erro):
            clientes.criar_pagamento("ref", "10.00", "PIX")

    def test_conexao_recusada_e_inalcancavel(self):
        with self.assertRaises(clientes.ServicoInalcancavel):
            self.chamar_com(urllib.error.URLError(ConnectionRefusedError(111, "Connection refused")))

    def test_nome_nao_resolvido_e_inalcancavel(self):
        with self.assertRaises(clientes.ServicoInalcancavel):
            self.chamar_com(urllib.error.URLError(socket.gaierror(-2, "Name or service not known")))

    def test_timeout_nao_e_inalcancavel(self):
        for erro in (TimeoutError("timed out"), urllib.error.URLError(socket.timeout("timed out")), ConnectionResetError()):
            with self.subTest(erro=erro):
                with self.assertRaises(clientes.ServicoIndisponivel) as ctx:
                    self.chamar_com(erro)
                self.assertNotIsInstance(ctx.exception, clientes.ServicoInalcancavel)
