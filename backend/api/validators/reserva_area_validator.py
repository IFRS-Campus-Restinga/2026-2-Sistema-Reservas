from datetime import datetime
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from accounts.enumerations import Papel
from api.enumerations import StatusReserva, TipoReserva
from api.enumerations.area_enumerations.area_enums import StatusRecurso
from api.enumerations.auditoria_enumerations import AcaoAuditoria, EntidadeAuditoria
from api.enumerations.tipo_recurso_reservavel import TipoRecursoReservavel
from api.models.reserva_area_model import ReservaArea
from api.permissions.regras_comuns import usuario_e_admin
from api.permissions.regras_reserva import pode_reservar
from api.services.auditoria import foto, registrar_auditoria
from api.services.notificacao_service import criar_notificacao_cancelamento


def validar_autorizacao(usuario, dados, ator=None, validar_aula=True):
    responsavel_aula = ator or usuario
    if validar_aula and dados.get("aula") and not (
        usuario_e_admin(responsavel_aula)
        or getattr(responsavel_aula, "papel", None) == Papel.SERVIDOR
    ):
        raise PermissionDenied(
            "Apenas servidores ou administradores podem criar reservas de aula."
        )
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
    eh_aula = bool(dados.get("aula"))

    reservas = reservas_ativas_area(area, [dados["data"]], excluir_reserva)

    for reserva in reservas:
        if eh_aula and not reserva.aula and reserva.celula_timetable_id is None:
            continue
        inicio_reserva = datetime.combine(reserva.data, reserva.horario_inicio)
        fim_reserva = datetime.combine(reserva.data, reserva.horario_fim)

        if inicio < fim_reserva and fim > inicio_reserva:
            raise ValidationError(
                {"horario_inicio": "Já existe uma reserva nesse período para essa área."}
            )


def cancelar_conflitos_por_prioridade_aula(reserva_aula, ator=None):
    """Cancela reservas avulsas conflitantes quando uma reserva de aula é confirmada."""
    if not reserva_aula.aula or reserva_aula.status not in (
        StatusReserva.PENDENTE,
        StatusReserva.CONFIRMADA,
    ):
        return 0

    conflitos = (
        ReservaArea.objects.select_for_update()
        .select_related("usuario")
        .filter(
            area=reserva_aula.area,
            data=reserva_aula.data,
            celula_timetable__isnull=True,
            aula=False,
            status__in=[StatusReserva.PENDENTE, StatusReserva.CONFIRMADA],
            horario_inicio__lt=reserva_aula.horario_fim,
            horario_fim__gt=reserva_aula.horario_inicio,
        )
        .exclude(pk=reserva_aula.pk)
    )

    responsavel = ator or reserva_aula.usuario
    agora = timezone.now()
    canceladas = 0
    for conflito in conflitos:
        antes = foto(conflito)
        conflito.status = StatusReserva.CANCELADA
        conflito.motivo_cancelamento = (
            f'Prioridade de reserva de aula: "{reserva_aula.nome}".'
        )[:500]
        conflito.cancelada_em = agora
        conflito.cancelada_por = responsavel
        conflito.save(
            update_fields=["status", "motivo_cancelamento", "cancelada_em", "cancelada_por"]
        )
        registrar_auditoria(
            responsavel,
            AcaoAuditoria.CANCELAR,
            conflito,
            antes=antes,
            depois=foto(conflito),
            entidade=EntidadeAuditoria.RESERVA_AREA,
            descricao=f'Cancelamento automático por prioridade de aula ({reserva_aula.nome})',
        )
        criar_notificacao_cancelamento(conflito)
        canceladas += 1

    return canceladas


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
