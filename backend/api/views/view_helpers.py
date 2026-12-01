import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Case, Count, F, IntegerField, Max, Min, Q, Value, When
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response

from api.enumerations.auditoria_enumerations import AcaoAuditoria
from api.models.reserva_model import Reserva
from api.pagination import PaginacaoPadrao
from api.services.filtros_listagem import filtrar_listagem, periodo_do_parametro
from api.services.auditoria import foto, registrar_auditoria
from api.services.timetable.reservas_timetable_service import ReservasTimetableService

class BuscarObjetoComPermissaoMixin:
    queryset = None

    def get_queryset(self):
        return self.queryset

    def get_object(self, pk):
        obj = get_object_or_404(self.get_queryset(), pk=pk)
        self.check_object_permissions(self.request, obj)
        return obj


def listar(request, queryset, serializer_class, campos_busca=None):
    queryset = filtrar_listagem(request, queryset, campos_busca)
    paginator = PaginacaoPadrao()
    pagina = paginator.paginate_queryset(queryset, request)
    serializer = serializer_class(pagina, many=True)
    return paginator.get_paginated_response(serializer.data)


# Reservas de veículo podem terminar em outro dia
def _data_fim(reserva):
    veiculo = getattr(reserva, 'reservaveiculo', None)
    return veiculo.data_devolucao_prevista if veiculo is not None else reserva.data


# Cada série vira um item: a próxima reserva em aberto, com as demais em "ocorrencias"
def listar_agrupado_por_recorrencia(request, reservas, serializer_class):
    data_inicio, data_fim = periodo_do_parametro(request.query_params)
    grupos = (
        reservas.order_by()
        .annotate(reserva_avulsa=Case(
            When(recorrencia_id__isnull=True, then=F('pk')),
            default=Value(None), output_field=IntegerField(),
        ))
        .values('recorrencia_id', 'reserva_avulsa')
        .annotate(ultima_data=Max('data'), ultimo_horario=Max('horario_inicio'), ultimo_pk=Max('pk'))
        .order_by('-ultima_data', '-ultimo_horario', '-ultimo_pk')
    )
    paginator = PaginacaoPadrao()
    pagina_grupos = paginator.paginate_queryset(grupos, request)
    ids_series = {g['recorrencia_id'] for g in pagina_grupos if g['recorrencia_id']}
    ids_avulsas = {g['reserva_avulsa'] for g in pagina_grupos if g['reserva_avulsa']}
    por_grupo = {}
    for reserva in reservas.filter(Q(recorrencia_id__in=ids_series) | Q(pk__in=ids_avulsas)):
        chave = ('serie', reserva.recorrencia_id) if reserva.recorrencia_id else ('reserva', reserva.pk)
        area_reserva = getattr(reserva, 'reservaarea', None)
        if area_reserva is not None and area_reserva.celula_timetable_id is not None:
            # Aulas da timetable têm uma única reserva base, projetada semanalmente no período
            projetadas = []
            for projetada in ReservasTimetableService.projetar_reserva(area_reserva, data_inicio, data_fim):
                ocorrencia = copy.copy(reserva)
                ocorrencia.data = projetada.data
                projetadas.append(ocorrencia)
            por_grupo[chave] = projetadas or [reserva]
            continue
        por_grupo.setdefault(chave, []).append(reserva)
    pagina = [
        por_grupo[('serie', g['recorrencia_id'])] if g['recorrencia_id'] else por_grupo[('reserva', g['reserva_avulsa'])]
        for g in pagina_grupos
    ]
    series = {
        resumo['recorrencia_id']: resumo
        for resumo in Reserva.objects.filter(recorrencia_id__in=ids_series).order_by()
        .values('recorrencia_id').annotate(primeira=Min('data'), ultima=Max('data'), total=Count('id'))
    }
    agora = timezone.localtime()
    resultados = []
    for grupo in pagina:
        grupo.sort(key=lambda r: (r.data, r.horario_inicio, r.pk))
        futuras = [r for r in grupo if r.status not in ('CANCELADA', 'REJEITADA') and
                   (_data_fim(r), r.horario_fim) >= (agora.date(), agora.time().replace(tzinfo=None))]
        principal = (futuras or grupo)[0]
        dados = serializer_class(principal).data
        area_principal = getattr(principal, 'reservaarea', None)
        if area_principal is not None and area_principal.celula_timetable_id is not None:
            todas_semestre = list(ReservasTimetableService.projetar_reserva(area_principal, None, None))
            dados.update(
                primeira_data=todas_semestre[0].data if todas_semestre else principal.data,
                ultima_data=todas_semestre[-1].data if todas_semestre else principal.data,
                total_ocorrencias=len(todas_semestre) or 1,
                ocorrencias=serializer_class(grupo, many=True).data,
            )
        elif principal.recorrencia_id:
            serie = series[principal.recorrencia_id]
            dados.update(primeira_data=serie['primeira'], ultima_data=serie['ultima'],
                         total_ocorrencias=serie['total'],
                         ocorrencias=serializer_class(grupo, many=True).data)
        resultados.append(dados)
    resposta = paginator.get_paginated_response(resultados)
    reservas_timetable = reservas.filter(reservaarea__celula_timetable__isnull=False).select_related(
        'reservaarea__celula_timetable__periodo_letivo',
    )
    total_timetable = sum(
        sum(1 for _ in ReservasTimetableService.projetar_reserva(reserva.reservaarea, data_inicio, data_fim))
        for reserva in reservas_timetable
    )
    total_demais = reservas.filter(
        Q(reservaarea__isnull=True) | Q(reservaarea__celula_timetable__isnull=True)
    ).order_by().count()
    resposta.data['total_reservas'] = total_demais + total_timetable
    return resposta


def detalhar(instance, serializer_class):
    return Response(serializer_class(instance).data, status=status.HTTP_200_OK)


def _salvar(request, serializer, acao, antes=None, **campos_extra):
    try:
        with transaction.atomic():
            objeto = serializer.save(**campos_extra)
            registrar_auditoria(request.user, acao, objeto, antes=antes, depois=foto(objeto))
    except DjangoValidationError as exc:
        detail = exc.message_dict if hasattr(exc, 'message_dict') else {'detail': exc.messages}
        return Response(detail, status=status.HTTP_400_BAD_REQUEST)
    except IntegrityError:
        return Response(
            {'detail': 'Este registro conflita com um já existente.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return None


def criar(request, serializer_class, context=None, **campos_extra):
    serializer = serializer_class(data=request.data, context=context or {})
    if serializer.is_valid():
        erro = _salvar(request, serializer, AcaoAuditoria.CRIAR, **campos_extra)
        if erro:
            return erro
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


def atualizar(request, instance, serializer_class, partial=False):
    antes = foto(instance)
    serializer = serializer_class(instance, data=request.data, partial=partial)
    if serializer.is_valid():
        erro = _salvar(request, serializer, AcaoAuditoria.EDITAR, antes=antes)
        if erro:
            return erro
        return Response(serializer.data, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


def remover(request, instance):
    with transaction.atomic():
        registrar_auditoria(request.user, AcaoAuditoria.EXCLUIR, instance, antes=foto(instance))
        instance.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
