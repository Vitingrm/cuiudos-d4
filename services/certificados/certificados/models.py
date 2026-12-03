import secrets
import uuid

from django.db import models


def gerar_codigo():
    return secrets.token_hex(6).upper()


class Certificado(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # código público pra validação
    codigo = models.CharField(max_length=32, unique=True, default=gerar_codigo, editable=False)
    # id da inscrição
    referencia = models.CharField(max_length=64, unique=True)
    participante_nome = models.CharField(max_length=200)
    participante_email = models.EmailField(blank=True)
    evento_titulo = models.CharField(max_length=200)
    carga_horaria = models.PositiveIntegerField()
    data_evento = models.DateField()
    emitido_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-emitido_em"]

    def como_dict(self, publico=False):
        dados = {
            "codigo": self.codigo,
            "participante_nome": self.participante_nome,
            "evento_titulo": self.evento_titulo,
            "carga_horaria": self.carga_horaria,
            "data_evento": self.data_evento.isoformat(),
            "emitido_em": self.emitido_em.isoformat(),
        }
        if not publico:
            dados.update({"id": str(self.id), "referencia": self.referencia, "participante_email": self.participante_email})
        return dados
