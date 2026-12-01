# Fluxo da inscrição: reserva da vaga -> pagamento -> presença -> certificado.
# Pagamento e certificados são idempotentes pela referencia (id da inscrição),
# então dá pra repetir chamada sem duplicar nada.
import logging

from django.db import transaction
from django.utils import timezone

from . import clientes
from .models import STATUS_ATIVOS, Evento, Inscricao, RegistroSaga

log = logging.getLogger(__name__)

R = RegistroSaga.Resultado
S = Inscricao.Status


class ErroNegocio(Exception):
    def __init__(self, mensagem, status=409):
        self.mensagem = mensagem
        self.status = status
        super().__init__(mensagem)


def registrar(inscricao, etapa, resultado, detalhe=""):
    RegistroSaga.objects.create(inscricao=inscricao, etapa=etapa, resultado=resultado, detalhe=detalhe)
    log.info("saga inscricao=%s etapa=%s resultado=%s %s", inscricao.id, etapa, resultado, detalhe)


def _atualizar(inscricao, **campos):
    for nome, valor in campos.items():
        setattr(inscricao, nome, valor)
    inscricao.save(update_fields=[*campos.keys(), "atualizado_em"])


def iniciar_inscricao(evento_id, nome, email, documento="", metodo="", cartao_numero=""):
    # lock no evento pra não estourar o limite de vagas
    with transaction.atomic():
        evento = Evento.objects.select_for_update().get(pk=evento_id)
        ativas = Inscricao.objects.filter(evento=evento, status__in=STATUS_ATIVOS)
        if ativas.filter(email__iexact=email).exists():
            raise ErroNegocio("Este e-mail já tem inscrição ativa nesse evento.")
        if ativas.count() >= evento.vagas:
            raise ErroNegocio("Evento lotado, não há mais vagas.")
        inscricao = Inscricao.objects.create(evento=evento, nome=nome, email=email, documento=documento)
        registrar(inscricao, "INSCRICAO", R.OK, "Vaga reservada.")

    if evento.preco <= 0:
        _atualizar(inscricao, status=S.CONFIRMADA)
        registrar(inscricao, "PAGAMENTO", R.OK, "Evento gratuito, pagamento dispensado.")
        return inscricao

    referencia = str(inscricao.id)
    try:
        pagamento = clientes.criar_pagamento(referencia, evento.preco, metodo, cartao_numero)
    except clientes.ErroRemoto as exc:
        pagamento = {"status": "RECUSADO", "motivo": str(exc)}
    except clientes.ServicoIndisponivel as exc:
        if isinstance(exc, clientes.ServicoInalcancavel):
            # nem chegou no serviço, não tem o que estornar
            registrar(inscricao, "PAGAMENTO", R.FALHA, f"{exc} (nenhuma cobrança realizada).")
        else:
            # timeout/5xx: pode ter cobrado, estorna por garantia
            registrar(inscricao, "PAGAMENTO", R.FALHA, str(exc))
            _compensar_pagamento(inscricao)
        _atualizar(inscricao, status=S.CANCELADA, motivo="Serviço de pagamento indisponível. Tente novamente.")
        registrar(inscricao, "INSCRICAO", R.COMPENSACAO, "Inscrição cancelada e vaga liberada.")
        return inscricao

    if pagamento.get("status") == "APROVADO":
        _atualizar(inscricao, status=S.CONFIRMADA, pagamento_id=str(pagamento.get("id", "")))
        registrar(inscricao, "PAGAMENTO", R.OK, f"Pagamento {pagamento.get('id')} aprovado.")
    else:
        motivo = pagamento.get("motivo") or "Pagamento recusado."
        _atualizar(inscricao, status=S.PAGAMENTO_RECUSADO, motivo=motivo[:255], pagamento_id=str(pagamento.get("id", "")))
        registrar(inscricao, "PAGAMENTO", R.FALHA, motivo)
        registrar(inscricao, "INSCRICAO", R.COMPENSACAO, "Vaga liberada.")
    return inscricao


def _compensar_pagamento(inscricao):
    # retorna False se não conseguiu estornar
    try:
        clientes.estornar_pagamento(str(inscricao.id))
    except clientes.ErroRemoto as exc:
        if exc.status == 404:
            registrar(inscricao, "ESTORNO", R.COMPENSACAO, "Nenhum pagamento a estornar.")
            return True
        registrar(inscricao, "ESTORNO", R.FALHA, str(exc))
        return False
    except clientes.ServicoIndisponivel as exc:
        registrar(inscricao, "ESTORNO", R.FALHA, str(exc))
        return False
    registrar(inscricao, "ESTORNO", R.COMPENSACAO, "Pagamento estornado.")
    return True


def cancelar(inscricao):
    if inscricao.status in (S.CANCELADA, S.PAGAMENTO_RECUSADO):
        return inscricao
    if inscricao.status == S.CONCLUIDA:
        raise ErroNegocio("O certificado já foi emitido, então a inscrição não pode mais ser cancelada.")
    if inscricao.pagamento_id and not _compensar_pagamento(inscricao):
        raise ErroNegocio("Falha ao estornar o pagamento. Tente de novo em alguns minutos.", status=503)
    _atualizar(inscricao, status=S.CANCELADA, motivo="Cancelada pelo participante.")
    registrar(inscricao, "INSCRICAO", R.COMPENSACAO, "Inscrição cancelada e vaga liberada.")
    return inscricao


def confirmar_presenca(inscricao):
    # chamar de novo reprocessa o certificado se a emissão tiver falhado
    if inscricao.status == S.CONCLUIDA:
        return inscricao
    if inscricao.status != S.CONFIRMADA:
        raise ErroNegocio("Presença só pode ser registrada em inscrição confirmada.")

    if not inscricao.presenca_confirmada:
        _atualizar(inscricao, presenca_confirmada=True)
        registrar(inscricao, "PRESENCA", R.OK, "Presença confirmada pela coordenação.")

    evento = inscricao.evento
    try:
        certificado = clientes.emitir_certificado(
            referencia=str(inscricao.id),
            participante_nome=inscricao.nome,
            participante_email=inscricao.email,
            evento_titulo=evento.titulo,
            carga_horaria=evento.carga_horaria,
            data_evento=timezone.localtime(evento.data_inicio).date().isoformat(),
        )
    except (clientes.ServicoIndisponivel, clientes.ErroRemoto) as exc:
        registrar(inscricao, "CERTIFICADO", R.FALHA, str(exc))
        _atualizar(inscricao, motivo="Certificado pendente: falha na emissão. Reprocesse a presença.")
        return inscricao

    _atualizar(inscricao, status=S.CONCLUIDA, certificado_codigo=certificado["codigo"], motivo="")
    registrar(inscricao, "CERTIFICADO", R.OK, f"Certificado {certificado['codigo']} emitido.")
    return inscricao
