import uuid

from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Pagamento",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("referencia", models.CharField(max_length=64, unique=True)),
                ("valor", models.DecimalField(decimal_places=2, max_digits=10)),
                (
                    "metodo",
                    models.CharField(choices=[("CARTAO", "Cartão de crédito"), ("PIX", "Pix")], max_length=10),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[("APROVADO", "Aprovado"), ("RECUSADO", "Recusado"), ("ESTORNADO", "Estornado")],
                        max_length=10,
                    ),
                ),
                ("motivo", models.CharField(blank=True, max_length=255)),
                ("cartao_final", models.CharField(blank=True, max_length=4)),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
                ("atualizado_em", models.DateTimeField(auto_now=True)),
            ],
            options={
                "ordering": ["-criado_em"],
            },
        ),
    ]
