import uuid
from django.db import models


class ControleFluxoVeiculo(models.Model):
    versao = models.PositiveBigIntegerField(default=0)


class DocumentoVeiculo(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reserva = models.ForeignKey('ReservaVeiculo', on_delete=models.PROTECT, related_name='documentos_gerados')
    tipo = models.CharField(max_length=24)
    revisao = models.CharField(max_length=64)
    dados = models.JSONField()
    conteudo = models.BinaryField()
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['reserva', 'tipo', 'revisao'], name='documento_veiculo_revisao_unica')]
