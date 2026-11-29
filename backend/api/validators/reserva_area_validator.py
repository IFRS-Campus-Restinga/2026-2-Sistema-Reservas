from datetime import datetime
from rest_framework.exceptions import PermissionDenied, ValidationError
from accounts.enumerations import Papel
from api.enumerations import StatusReserva, TipoReserva
from api.enumerations.area_enumerations.area_enums import StatusRecurso
from api.enumerations.tipo_recurso_reservavel import TipoRecursoReservavel
from api.models.reserva_area_model import ReservaArea
from api.permissions.regras_reserva import pode_reservar


def validar_autorizacao(usuario, dados):
    autorizado = pode_reservar(
        usuario,
        TipoRecursoReservavel.AREA,
        data=dados["data"],
    )
    if not autorizado:
        raise PermissionDenied(
            "Você não tem autorização para reservar essa área nesse período."
        )


def validar_reserva_externa(dados):
    if "tipo_reserva" not in dados:
        return
    if dados["tipo_reserva"] != TipoReserva.EXTERNA:
        dados["acompanhante"] = None
        dados["visitante"] = ""
        return
    erros = {}
    acompanhante = dados.get("acompanhante")
    if acompanhante is None:
        erros["acompanhante"] = "Informe o servidor que vai acompanhar o visitante."
    elif not acompanhante.is_active or acompanhante.papel not in (Papel.SERVIDOR, Papel.ADMIN):
        erros["acompanhante"] = "O acompanhante deve ser um servidor ativo."
    dados["visitante"] = (dados.get("visitante") or "").strip()
    if not dados["visitante"]:
        erros["visitante"] = "Informe o visitante ou a instituição."
    if erros:
        raise ValidationError(erros)


def validar_area_ativa(area):
    if area.status != StatusRecurso.ATIVO:
        raise ValidationError({"area": "A área não está ativa para reservas."})

    if not area.disponibilidade:
        raise ValidationError({"area": "A área não está disponível para reservas no momento."})


def validar_disponibilidade_area(dados, excluir_reserva=None):
    area = dados["area"]

    validar_area_ativa(area)

    inicio = datetime.combine(dados["data"], dados["horario_inicio"])
    fim = datetime.combine(dados["data"], dados["horario_fim"])

    reservas = reservas_ativas_area(area, [dados["data"]], excluir_reserva)

    for reserva in reservas:
        inicio_reserva = datetime.combine(reserva.data, reserva.horario_inicio)
        fim_reserva = datetime.combine(reserva.data, reserva.horario_fim)

        if inicio < fim_reserva and fim > inicio_reserva:
            raise ValidationError(
                {"horario_inicio": "Já existe uma reserva nesse período para essa área."}
            )


def reservas_ativas_area(area, datas, excluir_reserva=None):
    """Consulta compartilhada pelo calendário e pela validação de reservas."""
    reservas = ReservaArea.objects.filter(
        area=area, data__in=datas, celula_timetable__isnull=True,
        status__in=[StatusReserva.PENDENTE, StatusReserva.CONFIRMADA],
    )
    if excluir_reserva is not None:
        reservas = reservas.exclude(pk=excluir_reserva)
    from api.services.timetable.reservas_timetable_service import ReservasTimetableService

    datas = set(datas)
    if not datas:
        return []
    projetadas = ReservasTimetableService.projetar_reservas_no_intervalo(
        min(datas), max(datas), area=area,
    )
    return list(reservas) + [r for r in projetadas if r.data in datas and r.pk != excluir_reserva]
