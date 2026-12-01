import json
import logging

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.http import HttpResponse, JsonResponse
from django.utils.dateparse import parse_date
from django.utils.formats import date_format
from django.utils import timezone
from django.utils.html import format_html
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import Certificado

log = logging.getLogger(__name__)


def erro(mensagem, status=400):
    return JsonResponse({"erro": mensagem}, status=status)


@csrf_exempt
@require_POST
def emitir(request):
    # só o serviço de inscrição chama (nginx bloqueia POST de fora)
    try:
        dados = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return erro("Payload JSON inválido.")
    if not isinstance(dados, dict):
        return erro("Payload JSON inválido.")

    referencia = str(dados.get("referencia") or "").strip()
    if not referencia or len(referencia) > 64:
        return erro("referencia é obrigatória (até 64 caracteres).")

    existente = Certificado.objects.filter(referencia=referencia).first()
    if existente:
        return JsonResponse(existente.como_dict(), status=200)

    nome = str(dados.get("participante_nome") or "").strip()
    titulo = str(dados.get("evento_titulo") or "").strip()
    email = str(dados.get("participante_email") or "").strip()
    data_evento = parse_date(str(dados.get("data_evento") or ""))
    try:
        carga = int(dados.get("carga_horaria"))
    except (TypeError, ValueError):
        carga = 0

    if not nome or len(nome) > 200:
        return erro("Faltou o nome do participante.")
    if not titulo or len(titulo) > 200:
        return erro("Faltou o título do evento.")
    if carga <= 0:
        return erro("carga_horaria deve ser um inteiro maior que 0.")
    if data_evento is None:
        return erro("data_evento fora do formato AAAA-MM-DD.")
    if email:
        try:
            validate_email(email)
        except ValidationError:
            return erro("E-mail do participante inválido.")

    try:
        with transaction.atomic():
            certificado = Certificado.objects.create(
                referencia=referencia,
                participante_nome=nome,
                participante_email=email,
                evento_titulo=titulo,
                carga_horaria=carga,
                data_evento=data_evento,
            )
    except IntegrityError:
        return JsonResponse(Certificado.objects.get(referencia=referencia).como_dict(), status=200)

    log.info("Certificado %s emitido para referencia=%s", certificado.codigo, referencia)
    return JsonResponse(certificado.como_dict(), status=201)


@require_GET
def validar(request, codigo):
    certificado = Certificado.objects.filter(codigo=codigo.strip().upper()).first()
    if certificado is None:
        return JsonResponse({"valido": False, "erro": "Código não corresponde a nenhum certificado."}, status=404)
    return JsonResponse({"valido": True, **certificado.como_dict(publico=True)})


@require_GET
def imprimir(request, codigo):
    certificado = Certificado.objects.filter(codigo=codigo.strip().upper()).first()
    if certificado is None:
        return HttpResponse("Certificado não encontrado.", status=404, content_type="text/plain; charset=utf-8")

    corpo = format_html(
        "<p>Certificamos que <strong>{}</strong> participou do evento <strong>{}</strong>, "
        "realizado em {}, com carga horária de {} hora(s).</p>",
        certificado.participante_nome,
        certificado.evento_titulo,
        date_format(certificado.data_evento, "DATE_FORMAT"),
        certificado.carga_horaria,
    )
    html = format_html(
        """<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Certificado {codigo}</title>
<style>
  body {{ font-family: Georgia, serif; background: #f4f1ea; margin: 0; padding: 24px; color: #222; }}
  .folha {{ max-width: 820px; margin: 0 auto; background: #fff; border: 10px double #7a5c1e; padding: 48px; text-align: center; }}
  h1 {{ letter-spacing: 4px; text-transform: uppercase; color: #7a5c1e; }}
  p {{ font-size: 1.2rem; line-height: 1.7; }}
  .codigo {{ margin-top: 40px; font-family: monospace; font-size: .95rem; color: #555; }}
  @media print {{ body {{ background: #fff; padding: 0; }} }}
</style>
</head>
<body>
  <div class="folha">
    <h1>Certificado</h1>
    {corpo}
    <p class="codigo">Código de validação: {codigo}<br>Emitido em {emitido}</p>
  </div>
</body>
</html>""",
        codigo=certificado.codigo,
        corpo=corpo,
        emitido=date_format(timezone.localtime(certificado.emitido_em), "DATETIME_FORMAT"),
    )
    return HttpResponse(html)
