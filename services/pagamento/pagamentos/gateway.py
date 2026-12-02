# Gateway fake pra testes:
#   pix -> aprova sempre
#   cartão inválido (luhn) -> recusa
#   cartão terminado em 0002 -> recusa (ex: 4000 0000 0000 0002)
#   resto -> aprova (ex: 4111 1111 1111 1111)
from dataclasses import dataclass

from .models import Pagamento


@dataclass
class Resultado:
    status: str
    motivo: str = ""
    cartao_final: str = ""


def luhn_valido(numero: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(numero)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def normalizar_cartao(numero: str) -> str:
    return "".join(ch for ch in (numero or "") if ch.isdigit())


def processar(metodo: str, cartao_numero: str = "") -> Resultado:
    if metodo == Pagamento.Metodo.PIX:
        return Resultado(Pagamento.Status.APROVADO)

    numero = normalizar_cartao(cartao_numero)
    final = numero[-4:]
    if not 13 <= len(numero) <= 19 or not luhn_valido(numero):
        return Resultado(Pagamento.Status.RECUSADO, "Número de cartão inválido.", final)
    if numero.endswith("0002"):
        return Resultado(Pagamento.Status.RECUSADO, "Pagamento recusado pela operadora.", final)
    return Resultado(Pagamento.Status.APROVADO, "", final)
