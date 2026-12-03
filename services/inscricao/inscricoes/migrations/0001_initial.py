import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Evento",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("titulo", models.CharField(max_length=200)),
                ("descricao", models.TextField(blank=True)),
                ("local", models.CharField(blank=True, max_length=200)),
                ("data_inicio", models.DateTimeField()),
                ("carga_horaria", models.PositiveIntegerField(default=1)),
                ("preco", models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ("vagas", models.PositiveIntegerField(default=50)),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["data_inicio"],
            },
        ),
        migrations.CreateModel(
            name="Inscricao",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("nome", models.CharField(max_length=200)),
                ("email", models.EmailField(max_length=254)),
                ("documento", models.CharField(blank=True, max_length=20)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("PENDENTE", "Pendente"),
                            ("CONFIRMADA", "Confirmada"),
                            ("PAGAMENTO_RECUSADO", "Pagamento recusado"),
                            ("CANCELADA", "Cancelada"),
                            ("CONCLUIDA", "Concluída"),
                        ],
                        default="PENDENTE",
                        max_length=20,
                    ),
                ),
                ("motivo", models.CharField(blank=True, max_length=255)),
                ("pagamento_id", models.CharField(blank=True, max_length=64)),
                ("presenca_confirmada", models.BooleanField(default=False)),
                ("certificado_codigo", models.CharField(blank=True, max_length=32)),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
                ("atualizado_em", models.DateTimeField(auto_now=True)),
                (
                    "evento",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="inscricoes",
                        to="inscricoes.evento",
                    ),
                ),
            ],
            options={
                "ordering": ["-criado_em"],
            },
        ),
        migrations.CreateModel(
            name="RegistroSaga",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("etapa", models.CharField(max_length=40)),
                (
                    "resultado",
                    models.CharField(
                        choices=[("OK", "Sucesso"), ("FALHA", "Falha"), ("COMPENSACAO", "Compensação")],
                        max_length=20,
                    ),
                ),
                ("detalhe", models.TextField(blank=True)),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
                (
                    "inscricao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="historico",
                        to="inscricoes.inscricao",
                    ),
                ),
            ],
            options={
                "ordering": ["criado_em", "id"],
            },
        ),
    ]
