from datetime import datetime
from rest_framework.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from api.enumerations.status_recurso import StatusRecurso
from api.enumerations.status_reserva import StatusReserva
from api.enumerations.tipo_recurso_reservavel import TipoRecursoReservavel
from api.models.reserva_recurso_geral_model import ReservaRecursoGeral
from api.permissions.regras_reserva import pode_reservar


STATUS_RESERVAS_ATIVAS = [
    StatusReserva.PENDENTE,
    StatusReserva.CONFIRMADA,
    StatusReserva.AGUARDANDO_TERMO,
]


def _ids_excluidos(excluir_reserva):
    if excluir_reserva is None:
        return []
    if isinstance(excluir_reserva, (list, tuple, set, frozenset)):
        return list(excluir_reserva)
    return [excluir_reserva]


def ocupacao_maxima(recurso, inicio=None, fim=None, excluir_reserva=None, adicionais=()):
    reservas = ReservaRecursoGeral.objects.filter(
        recurso_geral=recurso, status__in=STATUS_RESERVAS_ATIVAS
    )
    excluidos = _ids_excluidos(excluir_reserva)
    if excluidos:
        reservas = reservas.exclude(pk__in=excluidos)
    if inicio is not None and fim is not None:
        reservas = reservas.filter(
            Q(data__lt=fim.date()) |
            Q(data=fim.date(), horario_inicio__lt=fim.time())
        ).filter(
            Q(data_devolucao_prevista__gt=inicio.date()) |
            Q(data_devolucao_prevista=inicio.date(), horario_fim__gt=inicio.time())
        )

    eventos = []
    for reserva in reservas:
        retirada = datetime.combine(reserva.data, reserva.horario_inicio)
        devolucao = datetime.combine(
            reserva.data_devolucao_prevista, reserva.horario_fim
        )
        if inicio is not None:
            retirada = max(retirada, inicio)
        if fim is not None:
            devolucao = min(devolucao, fim)
        if retirada >= devolucao:
            continue
        eventos.append((retirada, reserva.quantidades))
        eventos.append((devolucao, -reserva.quantidades))

    for retirada, devolucao, quantidade in adicionais:
        if inicio is not None:
            retirada = max(retirada, inicio)
        if fim is not None:
            devolucao = min(devolucao, fim)
        if retirada >= devolucao:
            continue
        eventos.append((retirada, quantidade))
        eventos.append((devolucao, -quantidade))

    em_uso = 0
    maior_ocupacao = 0
    for _, variacao in sorted(eventos, key=lambda item: (item[0], item[1])):
        em_uso += variacao
        maior_ocupacao = max(maior_ocupacao, em_uso)
    return maior_ocupacao


def quantidade_disponivel(dados, excluir_reserva=None):
    inicio = datetime.combine(dados['data'], dados['horario_inicio'])
    fim = datetime.combine(
        dados['data_devolucao_prevista'], dados['horario_fim']
    )
    recurso = dados['recurso_geral']
    return max(
        0,
        recurso.quantidade_total - ocupacao_maxima(
            recurso, inicio, fim, excluir_reserva
        ),
    )

def validar_autorizacao(usuario, dados):
    autorizado = pode_reservar(
        usuario,
        TipoRecursoReservavel.RECURSO_GERAL,
        dados["recurso_geral"].tipo_recurso_id,
        dados["data"],
        dados["data_devolucao_prevista"],
    )
    if not autorizado:
        raise PermissionDenied("Você não tem autorização para reservar este recurso nesse período.")


def validar_disponibilidade(dados, excluir_reserva=None):
    recurso = dados["recurso_geral"]
    quantidade = dados["quantidades"]

    if recurso.status != StatusRecurso.ATIVO:
        raise ValidationError({
            "recurso_geral": "O recurso não está disponível para reserva."
        })

    if quantidade < 1:
        raise ValidationError({
            "quantidades": "A quantidade deve ser maior que zero."
        })


    if quantidade > quantidade_disponivel(dados, excluir_reserva):
        raise ValidationError({
            "quantidades": "Não há quantidade suficiente disponível para esse recurso."
        })


def _intervalo(dados):
    return (
        datetime.combine(dados["data"], dados["horario_inicio"]),
        datetime.combine(dados["data_devolucao_prevista"], dados["horario_fim"]),
    )


def validar_disponibilidade_conjunta(dados, aceitas, excluir_reservas=()):
    recurso = dados["recurso_geral"]
    inicio, fim = _intervalo(dados)
    adicionais = [(*_intervalo(outra), outra["quantidades"]) for outra in aceitas
                  if outra["recurso_geral"].pk == recurso.pk]
    adicionais.append((inicio, fim, dados["quantidades"]))

    if ocupacao_maxima(recurso, inicio, fim, list(excluir_reservas), adicionais) > recurso.quantidade_total:
        raise ValidationError({
            "quantidades": "Não há quantidade suficiente disponível para esse recurso."
        })
