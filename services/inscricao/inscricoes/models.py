import uuid

from django.db import models


class Evento(models.Model):
    titulo = models.CharField(max_length=200)
    descricao = models.TextField(blank=True)
    local = models.CharField(max_length=200, blank=True)
    data_inicio = models.DateTimeField()
    carga_horaria = models.PositiveIntegerField(default=1)
    preco = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    vagas = models.PositiveIntegerField(default=50)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["data_inicio"]

    def __str__(self):
        return self.titulo


class Inscricao(models.Model):
    class Status(models.TextChoices):
        PENDENTE = "PENDENTE", "Pendente"
        CONFIRMADA = "CONFIRMADA", "Confirmada"
        PAGAMENTO_RECUSADO = "PAGAMENTO_RECUSADO", "Pagamento recusado"
        CANCELADA = "CANCELADA", "Cancelada"
        CONCLUIDA = "CONCLUIDA", "Concluída"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evento = models.ForeignKey(Evento, on_delete=models.PROTECT, related_name="inscricoes")
    nome = models.CharField(max_length=200)
    email = models.EmailField()
    documento = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDENTE)
    motivo = models.CharField(max_length=255, blank=True)
    pagamento_id = models.CharField(max_length=64, blank=True)
    presenca_confirmada = models.BooleanField(default=False)
    certificado_codigo = models.CharField(max_length=32, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.nome} - {self.evento_id} ({self.status})"


# status que ocupam vaga
STATUS_ATIVOS = [Inscricao.Status.PENDENTE, Inscricao.Status.CONFIRMADA, Inscricao.Status.CONCLUIDA]


class RegistroSaga(models.Model):
    class Resultado(models.TextChoices):
        OK = "OK", "Sucesso"
        FALHA = "FALHA", "Falha"
        COMPENSACAO = "COMPENSACAO", "Compensação"

    inscricao = models.ForeignKey(Inscricao, on_delete=models.CASCADE, related_name="historico")
    etapa = models.CharField(max_length=40)
    resultado = models.CharField(max_length=20, choices=Resultado.choices)
    detalhe = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["criado_em", "id"]
