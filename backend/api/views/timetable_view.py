from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import logging
from api.permissions.escrita_admin import EscritaAdmin
from api.models.timetable.celula_timetable_model import CelulaTimetable
from api.services.timetable.sincronizacao_service import ultima_sincronizacao, sincronizar, SincronizacaoEmAndamento

logger = logging.getLogger(__name__)


class TimetableView(APIView):
    """
    Endpoint para consulta e sincronização da grade horária (Timetable).
    - GET: Retorna a grade horária agrupada por Sala e Dia da Semana (leitura para usuários autenticados).
    - POST: Dispara a sincronização completa com o EduPage (restrito a Administradores via EscritaAdmin).
    """
    permission_classes = [EscritaAdmin]

    def get(self, request):
        # 1. Busca todas as células cadastradas no banco
        celulas = CelulaTimetable.objects.select_related('area', 'horario').all()
        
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
        try:
            execucao = sincronizar(usuario=request.user)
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
        except Exception:
            logger.exception('Falha ao sincronizar timetable')
            return Response({'erro': 'Não foi possível sincronizar. A grade anterior e as reservas foram preservadas. Consulte o histórico.'}, status=502)
