from decimal import Decimal

from django.db.models import Count, Q
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .models import STATUS_ATIVOS, Evento, Inscricao
from .views import somente_admin


@require_GET
@somente_admin
def relatorios(request):
    def contar(*status, **extra):
        return Count("inscricoes", filter=Q(inscricoes__status__in=status, **extra))

    S = Inscricao.Status
    qs = Evento.objects.annotate(
        ativas=contar(*STATUS_ATIVOS),
        confirmadas=contar(S.CONFIRMADA),
        concluidas=contar(S.CONCLUIDA),
        canceladas=contar(S.CANCELADA),
        recusadas=contar(S.PAGAMENTO_RECUSADO),
        presentes=contar(S.CONFIRMADA, S.CONCLUIDA, inscricoes__presenca_confirmada=True),
        pagantes=contar(S.CONFIRMADA, S.CONCLUIDA),
    ).order_by("data_inicio")
    linhas = []
    totais = {"inscricoes_ativas": 0, "certificados": 0, "receita": Decimal("0")}
    for e in qs:
        receita = e.preco * e.pagantes
        ocupacao = round(100 * e.ativas / e.vagas, 1) if e.vagas else 0
        linhas.append(
            {
                "evento_id": e.id,
                "titulo": e.titulo,
                "data_inicio": e.data_inicio.isoformat(),
                "vagas": e.vagas,
                "ocupacao_percentual": ocupacao,
                "inscricoes_ativas": e.ativas,
                "confirmadas": e.confirmadas,
                "concluidas": e.concluidas,
                "canceladas": e.canceladas,
                "pagamentos_recusados": e.recusadas,
                "presentes": e.presentes,
                "receita": str(receita),
            }
        )
        totais["inscricoes_ativas"] += e.ativas
        totais["certificados"] += e.concluidas
        totais["receita"] += receita
    totais["receita"] = str(totais["receita"].quantize(Decimal("0.01")))
    return JsonResponse({"totais": totais, "eventos": linhas})
