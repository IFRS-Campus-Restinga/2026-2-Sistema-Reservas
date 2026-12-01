from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import logging
from api.permissions.escrita_admin import EscritaAdmin
from api.permissions.timetable_permissions import PodeConfigurarTimetable
from api.models.timetable.celula_timetable_model import CelulaTimetable
from api.services.timetable.sincronizacao_service import (
    PreviaDesatualizada,
    SincronizacaoEmAndamento,
    prever_sincronizacao,
    sincronizar,
    ultima_sincronizacao,
)

logger = logging.getLogger(__name__)


class TimetableView(APIView):
    """
    Endpoint para consulta e sincronização da grade horária (Timetable).
    - GET: Retorna a grade horária agrupada por Sala e Dia da Semana (leitura para usuários autenticados).
    - POST: Dispara a sincronização após prévia e confirmação (restrito a administrador master).
    """
    def get_permissions(self):
        return [EscritaAdmin() if self.request.method in ('GET', 'HEAD', 'OPTIONS') else PodeConfigurarTimetable()]

    def get(self, request):
        # 1. Busca todas as células cadastradas no banco
        celulas = CelulaTimetable.objects.filter(
            periodo_letivo__ativo=True,
        ).select_related('area', 'horario').all()
        
        # 2. Agrupa por Sala -> Dia
        dados_organizados = {}
        for c in celulas:
            sala = c.area.nome if c.area else "Sem Sala"
            dia = c.dia_semana
            
            if sala not in dados_organizados:
                dados_organizados[sala] = {}
            if dia not in dados_organizados[sala]:
                dados_organizados[sala][dia] = []
                
            dados_organizados[sala][dia].append({
                "id": c.id,
                "horario_inicio": str(c.horario_inicio),
                "horario_fim": str(c.horario_fim),
                "linha_inicial": c.horario.edupage_id if c.horario else None,
                "tamanho_bloco": c.duracao_periodos,
                "turma": c.turma,
                "disciplina": c.disciplina,
                "professor": c.professor,
            })
            
        if request.query_params.get('incluir_metadados') == '1':
            instante = ultima_sincronizacao()
            return Response({
                'grade': dados_organizados,
                'ultima_sincronizacao': instante.isoformat() if instante else None,
            })
        return Response(dados_organizados, status=status.HTTP_200_OK)

    def post(self, request):
        confirmacao = request.data.get('confirmacao_previa')
        if not isinstance(confirmacao, str) or not confirmacao:
            return Response(
                {'erro': 'Consulte a prévia e confirme os possíveis cancelamentos antes de sincronizar.'},
                status=400,
            )
        try:
            execucao = sincronizar(usuario=request.user, confirmacao=confirmacao)
            return Response({
                'mensagem': 'Timetable sincronizada com sucesso com o EduPage.',
                'execucao_id': execucao.pk,
                'total_aulas': execucao.total_aulas,
                'total_reservas': execucao.total_reservas,
                'total_canceladas': execucao.total_canceladas,
                'ultima_sincronizacao': execucao.finalizada_em.isoformat(),
            })
        except SincronizacaoEmAndamento as erro:
            return Response({'erro': str(erro)}, status=409)
        except PreviaDesatualizada as erro:
            return Response({'erro': str(erro)}, status=409)
        except Exception:
            logger.exception('Falha ao sincronizar timetable')
            return Response({'erro': 'Não foi possível sincronizar. A grade anterior e as reservas foram preservadas.'}, status=502)


class TimetablePreviaView(APIView):
    permission_classes = [PodeConfigurarTimetable]

    def post(self, request):
        try:
            return Response(prever_sincronizacao())
        except SincronizacaoEmAndamento as erro:
            return Response({'erro': str(erro)}, status=409)
        except Exception as erro:
            logger.exception('Falha ao simular sincronização do timetable')
            return Response({'erro': str(erro)}, status=502)
