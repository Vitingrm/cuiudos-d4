from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from inscricoes.models import Evento

EVENTOS = [
    {
        "titulo": "Semana Acadêmica de Computação",
        "descricao": "Palestras e minicursos sobre engenharia de software, dados e infraestrutura.",
        "local": "Auditório principal",
        "dias": 15,
        "carga_horaria": 20,
        "preco": Decimal("50.00"),
        "vagas": 120,
    },
    {
        "titulo": "Workshop de Docker Compose",
        "descricao": "Mão na massa: orquestrando aplicações multi-serviço.",
        "local": "Laboratório 3",
        "dias": 30,
        "carga_horaria": 4,
        "preco": Decimal("0.00"),
        "vagas": 30,
    },
    {
        "titulo": "Simpósio de Iniciação Científica",
        "descricao": "Apresentação de trabalhos de iniciação científica.",
        "local": "Centro de convenções",
        "dias": 45,
        "carga_horaria": 12,
        "preco": Decimal("35.00"),
        "vagas": 200,
    },
]


class Command(BaseCommand):
    help = "Cria eventos de exemplo caso o banco ainda não tenha nenhum."

    def handle(self, *args, **options):
        if Evento.objects.exists():
            self.stdout.write("Eventos já existentes; nada a fazer.")
            return
        base = timezone.localtime().replace(hour=9, minute=0, second=0, microsecond=0)
        for dados in EVENTOS:
            dados = dict(dados)
            dias = dados.pop("dias")
            Evento.objects.create(data_inicio=base + timedelta(days=dias), **dados)
        self.stdout.write(self.style.SUCCESS(f"{len(EVENTOS)} eventos criados."))
