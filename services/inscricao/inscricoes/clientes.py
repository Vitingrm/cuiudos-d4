# chamadas HTTP pros outros serviços (só urllib, sem dependência extra)
import json
import logging
import socket
import urllib.error
import urllib.request
from urllib.parse import quote

from django.conf import settings

log = logging.getLogger(__name__)


class ServicoIndisponivel(Exception):
    pass


# conexão recusada / DNS: a requisição nem saiu
class ServicoInalcancavel(ServicoIndisponivel):
    pass


class ErroRemoto(Exception):  # 4xx
    def __init__(self, status, dados):
        self.status = status
        self.dados = dados or {}
        super().__init__(self.dados.get("erro") or f"Erro {status}")


def _post(url, payload=None):
    corpo = json.dumps(payload or {}).encode()
    req = urllib.request.Request(
        url, data=corpo, method="POST", headers={"Content-Type": "application/json", "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=settings.HTTP_TIMEOUT) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        try:
            dados = json.loads(exc.read() or b"{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            dados = {}
        if exc.code >= 500:
            raise ServicoIndisponivel(f"{url} respondeu {exc.code}") from exc
        raise ErroRemoto(exc.code, dados) from exc
    except urllib.error.URLError as exc:
        log.warning("Falha ao chamar %s: %s", url, exc.reason)
        if isinstance(exc.reason, (ConnectionRefusedError, socket.gaierror)):
            raise ServicoInalcancavel(f"Não foi possível conectar a {url}") from exc
        raise ServicoIndisponivel(f"Não foi possível contatar {url}") from exc
    except (TimeoutError, OSError, json.JSONDecodeError) as exc:
        # timeout / conexão caiu no meio: pode ter processado
        log.warning("Falha ao chamar %s: %s", url, exc)
        raise ServicoIndisponivel(f"Não foi possível contatar {url}") from exc


def criar_pagamento(referencia, valor, metodo, cartao_numero=""):
    return _post(
        f"{settings.PAGAMENTO_URL}/api/pagamentos/",
        {"referencia": referencia, "valor": str(valor), "metodo": metodo, "cartao_numero": cartao_numero},
    )


def estornar_pagamento(referencia):
    return _post(f"{settings.PAGAMENTO_URL}/api/pagamentos/referencia/{quote(referencia, safe='')}/estorno/")


def emitir_certificado(referencia, participante_nome, participante_email, evento_titulo, carga_horaria, data_evento):
    return _post(
        f"{settings.CERTIFICADOS_URL}/api/certificados/",
        {
            "referencia": referencia,
            "participante_nome": participante_nome,
            "participante_email": participante_email,
            "evento_titulo": evento_titulo,
            "carga_horaria": carga_horaria,
            "data_evento": data_evento,
        },
    )
