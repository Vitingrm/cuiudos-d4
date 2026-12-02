import hmac
import json
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from . import saga
from .models import STATUS_ATIVOS, Evento, Inscricao

METODOS = ("CARTAO", "PIX")


class EntradaInvalida(Exception):
    pass


def erro(mensagem, status=400):
    return JsonResponse({"erro": mensagem}, status=status)


def ler_json(request):
    try:
        dados = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise EntradaInvalida("Corpo da requisição não é um JSON válido.")
    if not isinstance(dados, dict):
        raise EntradaInvalida("Era esperado um objeto JSON no corpo.")
    return dados


def eh_admin(request):
    token = request.headers.get("X-Admin-Token", "")
    return bool(token) and hmac.compare_digest(token.encode(), settings.ADMIN_TOKEN.encode())


def tratar_erros(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        try:
            return view(request, *args, **kwargs)
        except EntradaInvalida as exc:
            return erro(str(exc), 400)
        except saga.ErroNegocio as exc:
            return erro(exc.mensagem, exc.status)

    return wrapper


def somente_admin(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not eh_admin(request):
            return erro("Acesso restrito à coordenação. Envie um X-Admin-Token válido.", 401)
        return view(request, *args, **kwargs)

    return wrapper




def evento_dict(evento, ocupadas=None):
    if ocupadas is None:
        ocupadas = evento.inscricoes.filter(status__in=STATUS_ATIVOS).count()
    return {
        "id": evento.id,
        "titulo": evento.titulo,
        "descricao": evento.descricao,
        "local": evento.local,
        "data_inicio": evento.data_inicio.isoformat(),
        "carga_horaria": evento.carga_horaria,
        "preco": str(evento.preco),
        "vagas": evento.vagas,
        "vagas_disponiveis": max(evento.vagas - ocupadas, 0),
    }


def inscricao_dict(inscricao, historico=False):
    dados = {
        "id": str(inscricao.id),
        "evento": {"id": inscricao.evento_id, "titulo": inscricao.evento.titulo},
        "nome": inscricao.nome,
        "email": inscricao.email,
        "status": inscricao.status,
        "motivo": inscricao.motivo,
        "pagamento_id": inscricao.pagamento_id,
        "presenca_confirmada": inscricao.presenca_confirmada,
        "certificado_codigo": inscricao.certificado_codigo,
        "criado_em": inscricao.criado_em.isoformat(),
        "atualizado_em": inscricao.atualizado_em.isoformat(),
    }
    if historico:
        dados["historico"] = [
            {"etapa": r.etapa, "resultado": r.resultado, "detalhe": r.detalhe, "criado_em": r.criado_em.isoformat()}
            for r in inscricao.historico.all()
        ]
    return dados




@csrf_exempt
@require_http_methods(["GET", "POST"])
@tratar_erros
def eventos(request):
    if request.method == "POST":
        return criar_evento(request)
    qs = Evento.objects.annotate(
        ocupadas=Count("inscricoes", filter=Q(inscricoes__status__in=STATUS_ATIVOS))
    ).order_by("data_inicio")
    if request.GET.get("todos") != "1":
        qs = qs.filter(data_inicio__gte=timezone.now() - timedelta(days=1))
    return JsonResponse({"resultados": [evento_dict(e, e.ocupadas) for e in qs]})


def _inteiro_positivo(valor, campo):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise EntradaInvalida(f"{campo} precisa ser um número inteiro.")
    if numero <= 0:
        raise EntradaInvalida(f"{campo} tem que ser maior que zero.")
    return numero


@somente_admin
def criar_evento(request):
    dados = ler_json(request)
    titulo = str(dados.get("titulo") or "").strip()
    if not titulo or len(titulo) > 200:
        raise EntradaInvalida("Informe o título do evento (máx. 200 caracteres).")

    data_inicio = parse_datetime(str(dados.get("data_inicio") or ""))
    if data_inicio is None:
        raise EntradaInvalida("Data de início inválida. Use o formato 2026-10-10T09:00.")
    if timezone.is_naive(data_inicio):
        data_inicio = timezone.make_aware(data_inicio)

    try:
        preco = Decimal(str(dados.get("preco", "0") or "0"))
    except InvalidOperation:
        raise EntradaInvalida("Preço inválido.")
    if not preco.is_finite() or preco < 0 or preco >= Decimal("100000000"):
        raise EntradaInvalida("O preço não pode ser negativo.")

    evento = Evento.objects.create(
        titulo=titulo,
        descricao=str(dados.get("descricao") or ""),
        local=str(dados.get("local") or "")[:200],
        data_inicio=data_inicio,
        carga_horaria=_inteiro_positivo(dados.get("carga_horaria", 1), "carga_horaria"),
        preco=preco.quantize(Decimal("0.01")),
        vagas=_inteiro_positivo(dados.get("vagas", 50), "vagas"),
    )
    return JsonResponse(evento_dict(evento, 0), status=201)


@require_GET
def evento_detalhe(request, pk):
    return JsonResponse(evento_dict(get_object_or_404(Evento, pk=pk)))


@require_GET
@somente_admin
def evento_inscricoes(request, pk):
    evento = get_object_or_404(Evento, pk=pk)
    qs = evento.inscricoes.select_related("evento")
    if status := request.GET.get("status"):
        qs = qs.filter(status=status)
    return JsonResponse({"evento": evento_dict(evento), "resultados": [inscricao_dict(i) for i in qs]})




@csrf_exempt
@require_POST
@tratar_erros
def inscricoes(request):
    dados = ler_json(request)
    try:
        evento = Evento.objects.get(pk=int(dados.get("evento_id")))
    except (TypeError, ValueError, Evento.DoesNotExist):
        return erro("Evento não encontrado.", 404)

    nome = str(dados.get("nome") or "").strip()
    email = str(dados.get("email") or "").strip().lower()
    documento = str(dados.get("documento") or "").strip()
    if not nome or len(nome) > 200:
        raise EntradaInvalida("Informe o nome (máx. 200 caracteres).")
    try:
        validate_email(email)
    except ValidationError:
        raise EntradaInvalida("E-mail inválido.")
    if len(documento) > 20:
        raise EntradaInvalida("Documento muito longo, use até 20 caracteres.")

    pagamento = dados.get("pagamento") or {}
    if not isinstance(pagamento, dict):
        raise EntradaInvalida("Dados de pagamento em formato inválido.")
    metodo = str(pagamento.get("metodo") or "").upper()
    cartao = str(pagamento.get("cartao_numero") or "")
    if evento.preco > 0:
        if metodo not in METODOS:
            raise EntradaInvalida(f"Escolha a forma de pagamento: {' ou '.join(METODOS)}.")
        if metodo == "CARTAO" and not cartao:
            raise EntradaInvalida("Número do cartão não informado.")

    inscricao = saga.iniciar_inscricao(evento.id, nome, email, documento, metodo, cartao)
    return JsonResponse(inscricao_dict(inscricao, historico=True), status=201)


@require_GET
def inscricao_detalhe(request, pk):
    inscricao = get_object_or_404(Inscricao.objects.select_related("evento"), pk=pk)
    return JsonResponse(inscricao_dict(inscricao, historico=True))


@csrf_exempt
@require_POST
@tratar_erros
def inscricao_cancelar(request, pk):
    inscricao = get_object_or_404(Inscricao.objects.select_related("evento"), pk=pk)
    return JsonResponse(inscricao_dict(saga.cancelar(inscricao), historico=True))


@csrf_exempt
@require_POST
@somente_admin
@tratar_erros
def inscricao_presenca(request, pk):
    inscricao = get_object_or_404(Inscricao.objects.select_related("evento"), pk=pk)
    return JsonResponse(inscricao_dict(saga.confirmar_presenca(inscricao), historico=True))
