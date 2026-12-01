from django.db import models


class Guia(models.TextChoices):
    HOME = "home", "Home"
    RESERVA_RECURSO_GERAL = "reserva_recurso_geral", "Reserva de recurso geral"
    MINHAS_RESERVAS = "minhas_reservas", "Minhas reservas"
    RESERVA_AREA = "reserva_area", "Reserva de área"
    SOLICITACOES = "solicitacoes", "Solicitações (administração)"
    CALENDARIO = "calendario", "Calendário"
    GRUPOS = "grupos", "Meus grupos"
    RESERVA_VEICULO = "reserva_veiculo", "Reserva de veículo"
