from django.conf import settings
from django.db import models


class ConfiguracaoTimetable(models.Model):
    """Registro único: agenda persistente e mutex de escrita das reservas de área."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    ativo = models.BooleanField(default=False)
    proxima_execucao = models.DateTimeField(null=True, blank=True)
    tentar_apos = models.DateTimeField(null=True, blank=True)
    token = models.UUIDField(null=True, blank=True)
    bloqueado_ate = models.DateTimeField(null=True, blank=True)
    versao = models.PositiveBigIntegerField(default=0)
    verificado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name='timetable_config_unica')]


class ExecucaoTimetable(models.Model):
    origem = models.CharField(max_length=12, choices=[('MANUAL', 'Manual'), ('AUTOMATICA', 'Automática')])
    status = models.CharField(max_length=12, default='EXECUTANDO', choices=[
        ('EXECUTANDO', 'Executando'), ('SUCESSO', 'Sucesso'), ('ERRO', 'Erro'), ('INTERROMPIDA', 'Interrompida'),
    ])
    solicitada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    prevista_para = models.DateTimeField(null=True)
    iniciada_em = models.DateTimeField()
    finalizada_em = models.DateTimeField(null=True)
    total_aulas = models.PositiveIntegerField(default=0)
    total_reservas = models.PositiveIntegerField(default=0)
    total_canceladas = models.PositiveIntegerField(default=0)
    cancelamentos = models.JSONField(default=list)
    erro = models.TextField(blank=True)

    class Meta:
        ordering = ['-iniciada_em', '-id']
