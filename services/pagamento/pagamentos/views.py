import json
import logging
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.db.models import Count, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from . import gateway
from .models import Pagamento

log = logging.getLogger(__name__)


def erro(mensagem, status=400):
    return JsonResponse({"erro": mensagem}, status=status)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def pagamentos(request):
    if request.method == "GET":
        return listar(request)
    return criar(request)


def listar(request):
    qs = Pagamento.objects.all()
    if referencia := request.GET.get("referencia"):
        qs = qs.filter(referencia=referencia)
    if status := request.GET.get("status"):
        qs = qs.filter(status=status)
    resumo = {
        row["status"]: {"quantidade": row["quantidade"], "total": str(Decimal(row["total"] or 0).quantize(Decimal("0.01")))}
        for row in qs.order_by().values("status").annotate(quantidade=Count("id"), total=Sum("valor"))
    }
    return JsonResponse({"resumo": resumo, "resultados": [p.como_dict() for p in qs[:200]]})


def criar(request):
    try:
        dados = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return erro("json inválido")
    if not isinstance(dados, dict):
        return erro("json inválido")

    referencia = str(dados.get("referencia") or "").strip()
    if not referencia or len(referencia) > 64:
        return erro("referencia obrigatória (máx. 64 caracteres)")

    # mesma referencia -> mesmo pagamento
    existente = Pagamento.objects.filter(referencia=referencia).first()
    if existente:
        return JsonResponse(existente.como_dict(), status=200)

    try:
        valor = Decimal(str(dados.get("valor")))
    except (InvalidOperation, ValueError):
        return erro("valor não é um número válido")
    if not valor.is_finite() or valor <= 0:
        return erro("valor precisa ser maior que 0")

    metodo = str(dados.get("metodo") or "").upper()
    if metodo not in Pagamento.Metodo.values:
        return erro(f"metodo não suportado, use {' ou '.join(Pagamento.Metodo.values)}")

    resultado = gateway.processar(metodo, str(dados.get("cartao_numero") or ""))
    try:
        with transaction.atomic():
            pagamento = Pagamento.objects.create(
                referencia=referencia,
                valor=valor.quantize(Decimal("0.01")),
                metodo=metodo,
                status=resultado.status,
                motivo=resultado.motivo,
                cartao_final=resultado.cartao_final,
            )
    except IntegrityError:
        # outra requisição com a mesma referencia gravou antes
        return JsonResponse(Pagamento.objects.get(referencia=referencia).como_dict(), status=200)

    log.info("Pagamento %s referencia=%s status=%s", pagamento.id, referencia, pagamento.status)
    return JsonResponse(pagamento.como_dict(), status=201)


@require_GET
def detalhe(request, pk):
    return JsonResponse(get_object_or_404(Pagamento, pk=pk).como_dict())


@csrf_exempt
@require_POST
def estornar(request, referencia):
    # usado como compensação pela inscrição
    with transaction.atomic():
        pagamento = Pagamento.objects.select_for_update().filter(referencia=referencia).first()
        if pagamento is None:
            return erro("nenhum pagamento com essa referencia", status=404)
        if pagamento.status == Pagamento.Status.APROVADO:
            pagamento.status = Pagamento.Status.ESTORNADO
            pagamento.motivo = "Estornado por compensação da inscrição."
            pagamento.save(update_fields=["status", "motivo", "atualizado_em"])
            log.info("Pagamento %s estornado", pagamento.id)
    return JsonResponse(pagamento.como_dict())
