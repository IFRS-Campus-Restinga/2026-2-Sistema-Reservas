from django.db import models


class StatusReserva(models.TextChoices):
    AGUARDANDO_CHEFIA = "AGUARDANDO_CHEFIA", "Aguardando documento da chefia"
    PENDENTE = "PENDENTE", "Pendente"
    CONFIRMADA = "CONFIRMADA", "Confirmada"
    CANCELADA = "CANCELADA", "Cancelada"
    REJEITADA = "REJEITADA", "Rejeitada"
    AGUARDANDO_TERMO = "AGUARDANDO_TERMO", "Aguardando termo"
    AGUARDANDO_TERMO_DEVOLUCAO = "AGUARDANDO_TERMO_DEVOLUCAO", "Aguardando termo de devolução"
    CONCLUIDA = "CONCLUIDA", "Concluída"
