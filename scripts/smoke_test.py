#!/usr/bin/env python3
"""Teste ponta a ponta contra o ambiente do Docker Compose (via gateway nginx).

Uso: python3 scripts/smoke_test.py [URL_BASE] (padrão http://localhost:8080)
Variável ADMIN_TOKEN (padrão "admin").
"""
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/")
TOKEN = os.environ.get("ADMIN_TOKEN", "admin")


def _json(corpo):
    try:
        return json.loads(corpo or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}


def chamar(metodo, caminho, corpo=None, admin=False):
    headers = {"Content-Type": "application/json"}
    if admin:
        headers["X-Admin-Token"] = TOKEN
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(BASE + caminho, data=dados, method=metodo, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, _json(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, _json(exc.read())


def verificar(condicao, mensagem):
    print(("OK   " if condicao else "FALHA") + " " + mensagem)
    if not condicao:
        sys.exit(1)


sufixo = uuid.uuid4().hex[:8]
status, evento = chamar(
    "POST",
    "/api/eventos/",
    {"titulo": f"Smoke {sufixo}", "data_inicio": "2030-05-10T09:00", "carga_horaria": 6, "preco": "25.00", "vagas": 5},
    admin=True,
)
verificar(status == 201, "coordenação cria evento pago")


def inscrever(email, cartao):
    return chamar(
        "POST",
        "/api/inscricoes/",
        {"evento_id": evento["id"], "nome": "Participante Teste", "email": email,
         "pagamento": {"metodo": "CARTAO", "cartao_numero": cartao}},
    )


_, ok = inscrever(f"ok-{sufixo}@example.com", "4111111111111111")
verificar(ok.get("status") == "CONFIRMADA", "inscrição com pagamento aprovado fica CONFIRMADA")

_, recusada = inscrever(f"recusa-{sufixo}@example.com", "4000000000000002")
verificar(recusada.get("status") == "PAGAMENTO_RECUSADO", "pagamento recusado aciona compensação")

_, presenca = chamar("POST", f"/api/inscricoes/{ok['id']}/presenca/", {}, admin=True)
verificar(presenca.get("status") == "CONCLUIDA", "presença confirmada emite certificado")
codigo = presenca["certificado_codigo"]

status, validacao = chamar("GET", f"/api/certificados/{codigo}/")
verificar(status == 200 and validacao.get("valido"), "certificado validado publicamente")

status, _ = chamar("POST", "/api/certificados/", {"referencia": "x"})
verificar(status == 403, "emissão de certificado não é exposta publicamente")

_, cancelada = inscrever(f"cancela-{sufixo}@example.com", "4111111111111111")
_, cancelada = chamar("POST", f"/api/inscricoes/{cancelada['id']}/cancelar/", {})
etapas = [h["etapa"] for h in cancelada.get("historico", [])]
verificar(cancelada.get("status") == "CANCELADA" and "ESTORNO" in etapas, "cancelamento estorna o pagamento")

_, relatorio = chamar("GET", "/api/relatorios/", admin=True)
linha = next(e for e in relatorio["eventos"] if e["evento_id"] == evento["id"])
verificar(linha["receita"] == "25.00" and linha["concluidas"] == 1, "relatório consolida receita e certificados")

print("Smoke test concluído com sucesso.")
