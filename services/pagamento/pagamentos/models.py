import uuid

from django.db import models


class Pagamento(models.Model):
    class Metodo(models.TextChoices):
        CARTAO = "CARTAO", "Cartão de crédito"
        PIX = "PIX", "Pix"

    class Status(models.TextChoices):
        APROVADO = "APROVADO", "Aprovado"
        RECUSADO = "RECUSADO", "Recusado"
        ESTORNADO = "ESTORNADO", "Estornado"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # id da inscrição
    referencia = models.CharField(max_length=64, unique=True)
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    metodo = models.CharField(max_length=10, choices=Metodo.choices)
    status = models.CharField(max_length=10, choices=Status.choices)
    motivo = models.CharField(max_length=255, blank=True)
    cartao_final = models.CharField(max_length=4, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-criado_em"]

    def como_dict(self):
        return {
            "id": str(self.id),
            "referencia": self.referencia,
            "valor": str(self.valor),
            "metodo": self.metodo,
            "status": self.status,
            "motivo": self.motivo,
            "cartao_final": self.cartao_final,
            "criado_em": self.criado_em.isoformat(),
            "atualizado_em": self.atualizado_em.isoformat(),
        }
