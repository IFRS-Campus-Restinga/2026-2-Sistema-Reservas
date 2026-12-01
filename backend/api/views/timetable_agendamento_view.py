from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from api.enumerations.auditoria_enumerations import AcaoAuditoria, EntidadeAuditoria
from api.models.timetable.sincronizacao_model import ConfiguracaoTimetable
from api.permissions.regras_comuns import SomenteAdmin
from api.permissions.timetable_permissions import PodeConfigurarTimetable, pode_configurar_timetable
from api.services.auditoria import registrar_auditoria
from api.services.timetable.controle_service import (
    HORARIO_SINCRONIZACAO,
    escrita_reservas_area,
    proximo_horario,
)
from api.services.timetable.sincronizacao_service import ultima_sincronizacao


class AgendaSerializer(serializers.Serializer):
    ativo = serializers.BooleanField()

    def to_internal_value(self, data):
        extras = set(data) - set(self.fields)
        if extras:
            raise serializers.ValidationError({'detail': 'O horário é fixo às 06:00 (Brasília) e não pode ser alterado.'})
        return super().to_internal_value(data)


def dados_agenda(config, usuario):
    previsao = config.proxima_execucao
    agora = timezone.now()
    if config.ativo and (previsao is None or previsao <= agora):
        previsao = proximo_horario(agora)
    return {
        'ativo': config.ativo, 'horario': HORARIO_SINCRONIZACAO.strftime('%H:%M'),
        'fuso': 'America/Sao_Paulo', 'proxima_execucao': config.proxima_execucao,
        'previsao_proxima': previsao,
        'ultima_sincronizacao': ultima_sincronizacao(),
        'tentar_apos': config.tentar_apos, 'verificado_em': config.verificado_em,
        'em_andamento': bool(config.token and config.bloqueado_ate and config.bloqueado_ate > timezone.now()),
        'pode_configurar': pode_configurar_timetable(usuario),
        'agendador_operante': bool(config.verificado_em and config.verificado_em >= timezone.now() - timedelta(minutes=2)),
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
