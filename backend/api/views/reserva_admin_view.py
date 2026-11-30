from django.db.models import Q
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from api.models.reserva_model import Reserva
from api.pagination import PaginacaoPadrao
from api.permissions.regras_comuns import SomenteAdmin
from api.serializers.reserva_serializer import ReservaSerializer
from api.services.filtros_listagem import filtrar_periodo_reservas, ids_do_parametro
from api.services.timetable.reservas_timetable_service import ReservasTimetableService
from .view_helpers import listar_agrupado_por_recorrencia


class ReservasAdminListView(APIView):
    permission_classes = [SomenteAdmin]

    def get(self, request):
        ReservasTimetableService.garantir_apenas_reservas_base()
        busca = request.query_params.get('busca', '').strip()
        tipo = request.query_params.get('tipo', 'todos')

        reservas = (
            Reserva.objects
            .select_related(
                'usuario',
                'recorrencia',
                'reservaarea__area__bloco',
                'reservaarea__celula_timetable__periodo_letivo',
                'reservaveiculo__veiculo',
                'reservarecursogeral__recurso_geral__tipo_recurso',
            )
            .order_by('-data', '-horario_inicio', '-pk')
        )

        if tipo == 'area':
            reservas = reservas.filter(
                reservaarea__isnull=False
            )
        elif tipo == 'veiculo':
            reservas = reservas.filter(
                reservaveiculo__isnull=False
            )
        elif tipo == 'recurso_geral':
            reservas = reservas.filter(
                reservarecursogeral__isnull=False
            )
        elif tipo != 'todos':
            raise ValidationError({
                'tipo': 'Tipo de reserva inválido.'
            })

        tipos_recurso = ids_do_parametro(request.query_params, 'tipo_recurso')
        if tipos_recurso:
            reservas = reservas.filter(
                reservarecursogeral__recurso_geral__tipo_recurso_id__in=tipos_recurso
            )

        reservas = filtrar_periodo_reservas(reservas, request.query_params)

        if busca:
            reservas = reservas.filter(
                Q(nome__icontains=busca)
                | Q(usuario__nome__icontains=busca)
                | Q(usuario__email__icontains=busca)
                | Q(reservaarea__area__nome__icontains=busca)
                | Q(reservaveiculo__veiculo__nome__icontains=busca)
                | Q(reservaveiculo__veiculo__placa__icontains=busca)
                | Q(reservarecursogeral__recurso_geral__nome__icontains=busca)
                | Q(reservarecursogeral__recurso_geral__tipo_recurso__descricao__icontains=busca)
                | Q(status__icontains=busca)
            ).distinct()

        if request.query_params.get('agrupar_recorrencias') == 'true':
            return listar_agrupado_por_recorrencia(request, reservas, ReservaSerializer)

        paginacao = PaginacaoPadrao()
        pagina = paginacao.paginate_queryset(
            reservas,
            request,
        )

        return paginacao.get_paginated_response(
            ReservaSerializer(
                pagina,
                many=True,
            ).data
        )
