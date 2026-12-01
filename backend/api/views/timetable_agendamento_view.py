from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.services.administrador_service import e_master
from api.enumerations.auditoria_enumerations import AcaoAuditoria, EntidadeAuditoria
from api.models.timetable.sincronizacao_model import ConfiguracaoTimetable
from api.permissions.regras_comuns import SomenteAdmin
from api.permissions.timetable_permissions import PodeConfigurarTimetable
from api.services.auditoria import registrar_auditoria
from api.services.timetable.controle_service import (
    HORARIO_SINCRONIZACAO,
    escrita_reservas_area,
    proximo_horario,
)
from api.services.timetable.configuracao_service import (
    ConfiguracaoTimetableInvalida,
    obter_configuracao_grade,
)
from api.services.timetable.sincronizacao_service import ultima_sincronizacao


class AgendaSerializer(serializers.Serializer):
    ativo = serializers.BooleanField()

    def to_internal_value(self, data):
        extras = set(data) - set(self.fields)
        if extras:
            raise serializers.ValidationError({'detail': 'O horário é fixo às 06:00 (Brasília) e não pode ser alterado.'})
        return super().to_internal_value(data)


def agendador_operante(config):
    return bool(config.verificado_em and config.verificado_em >= timezone.now() - timedelta(minutes=2))


def situacao_configuracao():
    try:
        obter_configuracao_grade()
        return True, None
    except ConfiguracaoTimetableInvalida as erro:
        return False, str(erro)


def dados_agenda(config, usuario):
    previsao = config.proxima_execucao
    agora = timezone.now()
    if config.ativo and (previsao is None or previsao <= agora):
        previsao = proximo_horario(agora)
    configuracao_valida, erro_configuracao = situacao_configuracao()
    return {
        'ativo': config.ativo, 'horario': HORARIO_SINCRONIZACAO.strftime('%H:%M'),
        'fuso': 'America/Sao_Paulo', 'proxima_execucao': config.proxima_execucao,
        'previsao_proxima': previsao,
        'ultima_sincronizacao': ultima_sincronizacao(),
        'tentar_apos': config.tentar_apos, 'verificado_em': config.verificado_em,
        'em_andamento': bool(config.token and config.bloqueado_ate and config.bloqueado_ate > timezone.now()),
        'pode_configurar': e_master(usuario),
        'agendador_operante': agendador_operante(config),
        'configuracao_valida': configuracao_valida,
        'erro_configuracao': erro_configuracao,
    }


class TimetableAgendamentoView(APIView):
    def get_permissions(self):
        return [SomenteAdmin() if self.request.method in ('GET', 'HEAD', 'OPTIONS') else PodeConfigurarTimetable()]

    def get(self, request):
        return Response(dados_agenda(ConfiguracaoTimetable.objects.get(pk=1), request.user))

    def patch(self, request):
        serializer = AgendaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with escrita_reservas_area() as config:
            antes = {'ativo': config.ativo}
            mudou = any(getattr(config, k) != v for k, v in serializer.validated_data.items())
            if mudou:
                ativar = serializer.validated_data['ativo']
                if ativar and not agendador_operante(config):
                    raise serializers.ValidationError({
                        'ativo': 'Inicie o processo agendar_timetable antes de ativar a sincronização automática.'
                    })
                if ativar:
                    try:
                        obter_configuracao_grade()
                    except ConfiguracaoTimetableInvalida as erro:
                        raise serializers.ValidationError({'ativo': str(erro)}) from erro
                config.ativo = serializer.validated_data['ativo']
                config.proxima_execucao = proximo_horario() if config.ativo else None
                config.tentar_apos = None
                config.save(update_fields=['ativo', 'proxima_execucao', 'tentar_apos'])
                registrar_auditoria(request.user, AcaoAuditoria.EDITAR,
                                    entidade=EntidadeAuditoria.TIMETABLE,
                                    descricao='Configuração da sincronização diária do timetable',
                                    antes=antes, depois={'ativo': config.ativo,
                                                         'horario': HORARIO_SINCRONIZACAO.strftime('%H:%M')})
        return Response(dados_agenda(config, request.user))
