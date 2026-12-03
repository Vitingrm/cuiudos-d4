import uuid

from django.db import migrations, models

import certificados.models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Certificado",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    "codigo",
                    models.CharField(
                        default=certificados.models.gerar_codigo, editable=False, max_length=32, unique=True
                    ),
                ),
                ("referencia", models.CharField(max_length=64, unique=True)),
                ("participante_nome", models.CharField(max_length=200)),
                ("participante_email", models.EmailField(blank=True, max_length=254)),
                ("evento_titulo", models.CharField(max_length=200)),
                ("carga_horaria", models.PositiveIntegerField()),
                ("data_evento", models.DateField()),
                ("emitido_em", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["-emitido_em"],
            },
        ),
    ]
