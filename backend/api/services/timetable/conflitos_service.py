from collections import defaultdict

from django.db.models import Q
from django.utils import timezone

from api.enumerations import StatusReserva
from api.enumerations.auditoria_enumerations import AcaoAuditoria
from api.models.reserva_area_model import ReservaArea
from api.services.auditoria import foto, registrar_auditoria
from api.services.notificacao_service import criar_notificacao_cancelamento_por_terceiro
from .controle_service import FUSO
from .reservas_timetable_service import MAPA_DIAS_SEMANA, ReservasTimetableService


def identificar_conflitos(celulas):
    agora = timezone.now().astimezone(FUSO)
    indice = defaultdict(list)
    for celula in celulas:
        indice[(celula.area_id, MAPA_DIAS_SEMANA[celula.dia_semana])].append(celula)
    if not celulas:
        return []
    candidatas = ReservaArea.objects.filter(
        Q(data__gt=agora.date()) | Q(data=agora.date(), horario_inicio__gt=agora.time().replace(tzinfo=None)),
        celula_timetable__isnull=True,
        status__in=[StatusReserva.PENDENTE, StatusReserva.CONFIRMADA],
        area_id__in={c.area_id for c in celulas},
        data__lte=max(c.periodo_letivo.data_fim for c in celulas),
    ).select_related('usuario', 'area', 'recorrencia')
    encontrados = []
    for reserva in candidatas:
        conflitos = [c for c in indice[(reserva.area_id, reserva.data.weekday())]
                     if c.periodo_letivo.data_inicio <= reserva.data <= c.periodo_letivo.data_fim
                     and reserva.horario_inicio < c.horario_fim
                     and reserva.horario_fim > c.horario_inicio]
        if conflitos:
            encontrados.append((reserva, conflitos))
    return encontrados


def dados_conflito(reserva, conflitos, motivo=''):
    return {
        'reserva_id': reserva.pk, 'nome': reserva.nome, 'area': reserva.area.nome,
        'data': reserva.data.isoformat(), 'inicio': str(reserva.horario_inicio),
        'fim': str(reserva.horario_fim), 'motivo': motivo,
        'recorrencia_id': reserva.recorrencia_id,
        'aulas': [c.disciplina for c in conflitos],
    }


def prever_conflitos(celulas):
    return [dados_conflito(reserva, conflitos) for reserva, conflitos in identificar_conflitos(celulas)]


def cancelar_conflitos(celulas, execucao):
    """Chamado dentro da transação/mutex da sincronização; preserva o histórico."""
    encontrados = identificar_conflitos(celulas)
    agora = timezone.now().astimezone(FUSO)
    sistema = ReservasTimetableService.obter_usuario_responsavel()
    cancelamentos = []
    notificacoes = defaultdict(list)
    for reserva, conflitos in encontrados:
        antes = foto(reserva)
        motivo = f'Cancelada automaticamente por conflito com a grade oficial do EduPage. Sincronização #{execucao.pk}.'
        reserva.status = StatusReserva.CANCELADA
        reserva.motivo_cancelamento = motivo
        reserva.cancelada_em = agora
        reserva.cancelada_por = sistema
        reserva.save(update_fields=['status', 'motivo_cancelamento', 'cancelada_em', 'cancelada_por'])
        registrar_auditoria(sistema, AcaoAuditoria.CANCELAR, reserva, antes=antes,
                            depois=foto(reserva), descricao=motivo)
        chave = (reserva.usuario_id, reserva.recorrencia_id or f'reserva-{reserva.pk}')
        notificacoes[chave].append(reserva)
        cancelamentos.append(dados_conflito(reserva, conflitos, motivo))

    for reservas in notificacoes.values():
        primeira = reservas[0]
        if primeira.recorrencia_id and len(reservas) > 1:
            mensagem = (
                f'{len(reservas)} ocorrências da série "{primeira.nome}" foram canceladas por conflito '
                'com o timetable. Consulte os motivos nas reservas.'
            )
        else:
            mensagem = (
                f'Sua reserva "{primeira.nome}" foi cancelada por conflito com o timetable. '
                'Consulte o motivo na reserva.'
            )
        criar_notificacao_cancelamento_por_terceiro(primeira, sistema, mensagem=mensagem)
    return cancelamentos
