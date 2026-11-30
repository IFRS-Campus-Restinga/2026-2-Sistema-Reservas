from django.conf import settings
from django.db import models

from api.enumerations.tipo_notificacao import TipoNotificacao
from .base_model import BaseModel


class PreferenciaNotificacao(BaseModel):
    """
    Escolha do usuário para um tipo de notificação.
    Só existe linha para o que o usuário já configurou; sem linha vale o padrão
    (recebe no sistema, não recebe por e-mail).
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="preferencias_notificacao",
        verbose_name="Usuário",
    )
    tipo = models.CharField(
        max_length=30,
        choices=TipoNotificacao.choices,
        verbose_name="Tipo",
    )
    no_sistema = models.BooleanField(default=True, verbose_name="Receber no sistema")
    # O envio por e-mail ainda não existe: por enquanto a escolha só fica salva.
    por_email = models.BooleanField(default=False, verbose_name="Receber por e-mail")
    atualizada_em = models.DateTimeField(auto_now=True, verbose_name="Atualizada em")

    class Meta:
        db_table = "preferencia_notificacao"
        verbose_name = "Preferência de notificação"
        verbose_name_plural = "Preferências de notificação"
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "tipo"],
                name="preferencia_notificacao_unica_usuario_tipo",
            ),
        ]

    def __str__(self):
        return f"{self.usuario} - {self.tipo}"
