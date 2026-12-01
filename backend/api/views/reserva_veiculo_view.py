from api.services.fluxo_veiculo_service import escrita_fluxo_veiculo
from .view_helpers import listar
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date, parse_time
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from api.enumerations import StatusReserva
from api.models.reserva_veiculo_model import ReservaVeiculo
from api.models.veiculo_model import Veiculo
from api.permissions.regras_comuns import UsuarioAutenticado
from api.permissions.reserva_permissions import (
    PodeConsultarReservasVeiculo,
    PodeGerenciarReserva,
    usuario_e_dono_ou_admin,
)
from api.serializers.reserva_veiculo_serializer import (
    OcupacaoReservaVeiculoSerializer,
    ReservaVeiculoSerializer,
)
from api.enumerations.auditoria_enumerations import AcaoAuditoria
from api.services.auditoria import foto, registrar_auditoria
from api.services.termo_service import invalidar_termo_apos_edicao
from api.services.recorrencia_service import (
    RECORRENCIA_VEICULO,
    criar_reservas_recorrentes,
    serializar_recorrencia,
)
from api.services.filtros_listagem import ids_do_parametro, periodo_do_parametro
from api.services.reserva_veiculo_service import (
    STATUS_RESERVAS_FINAIS,
    validar_cancelamento,
    validar_disponibilidade,
    validar_reserva,
)
from .view_helpers import BuscarObjetoComPermissaoMixin


CAMPOS_EDICAO = {
    "passageiros", "chefia_imediata",
    "nome",
    "descricao",
    "data",
    "horario_inicio",
    "horario_fim",
    "veiculo",
    "destino",
    "finalidade",
    "quantidade_passageiros",
    "data_devolucao_prevista",
}


class ReservaVeiculoListCreateView(APIView):
    permission_classes = [UsuarioAutenticado]

    def get(self, request):
        reservas = (
            ReservaVeiculo.objects
            .filter(usuario=request.user)
            .select_related("veiculo", "usuario", "recorrencia")
            .order_by("-data", "-horario_inicio")
        )
        return listar(request, reservas, ReservaVeiculoSerializer)

    def post(self, request):
        serializer = ReservaVeiculoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with escrita_fluxo_veiculo():
            dados = serializer.validated_data
            dados_recorrencia = dados.pop("recorrencia", None)
            veiculo = get_object_or_404(
                Veiculo.objects.select_for_update(), pk=dados["veiculo"].pk
            )
            dados["veiculo"] = veiculo

            if dados_recorrencia:
                recorrencia, datas_puladas = criar_reservas_recorrentes(
                    RECORRENCIA_VEICULO, request.user, dados, dados_recorrencia
                )
                return Response(
                    {
                        **serializar_recorrencia(RECORRENCIA_VEICULO, recorrencia, request.user),
                        "datas_puladas": datas_puladas,
                    },
                    status=status.HTTP_201_CREATED,
                )

            validar_reserva(request.user, dados)
            serializer.save(usuario=request.user)

        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ReservaVeiculoCalendarioView(APIView):
    permission_classes = [PodeConsultarReservasVeiculo]

    def get(self, request):
        data_inicio, data_fim = periodo_do_parametro(request.query_params)
        veiculos = ids_do_parametro(request.query_params, "veiculo")

        reservas = (
            ReservaVeiculo.objects
            .exclude(status__in=STATUS_RESERVAS_FINAIS)
            .select_related("veiculo", "usuario", "recorrencia")
            .order_by("data", "horario_inicio")
        )

        if data_inicio:
            reservas = reservas.filter(data_devolucao_prevista__gte=data_inicio)
        if data_fim:
            reservas = reservas.filter(data__lte=data_fim)
        if veiculos:
            reservas = reservas.filter(veiculo__in=veiculos)

        return Response([
            (
                ReservaVeiculoSerializer
                if usuario_e_dono_ou_admin(request.user, reserva)
                else OcupacaoReservaVeiculoSerializer
            )(reserva).data
            for reserva in reservas
        ])


class ReservaVeiculoDetailView(BuscarObjetoComPermissaoMixin, APIView):
    permission_classes = [PodeGerenciarReserva]
    queryset = ReservaVeiculo.objects.select_related("veiculo", "usuario", "recorrencia")

    def get(self, request, pk):
        return Response(ReservaVeiculoSerializer(self.get_object(pk)).data)

    def patch(self, request, pk):
        alteracao_status = set(request.data) == {"status"}
        if "status" in request.data and not alteracao_status:
            raise ValidationError({
                "status": "O cancelamento não pode ser combinado com outras alterações."
            })

        with escrita_fluxo_veiculo():
            reserva = get_object_or_404(
                ReservaVeiculo.objects.select_for_update(), pk=pk
            )
            self.check_object_permissions(request, reserva)
            antes = foto(reserva)

            if alteracao_status:
                if request.data.get("status") != StatusReserva.CANCELADA:
                    raise ValidationError({
                        "status": "A API permite apenas cancelar a reserva."
                    })
                validar_cancelamento(request.user, reserva)
                reserva.status = StatusReserva.CANCELADA
                reserva.save(update_fields=["status"])
                registrar_auditoria(request.user, AcaoAuditoria.CANCELAR, reserva, antes=antes, depois=foto(reserva))
                return Response(ReservaVeiculoSerializer(reserva).data)

            if not request.data or set(request.data) - CAMPOS_EDICAO:
                raise ValidationError({
                    "detail": "Informe apenas os campos permitidos para edição."
                })

            serializer = ReservaVeiculoSerializer(
                reserva, data=request.data, partial=True
            )
            serializer.is_valid(raise_exception=True)
            dados = serializer.validated_data
            veiculo = dados.get("veiculo", reserva.veiculo)
            veiculo = get_object_or_404(
                Veiculo.objects.select_for_update(), pk=veiculo.pk
            )
            dados["veiculo"] = veiculo
            validar_reserva(request.user, dados, reserva)
            invalidar_termo_apos_edicao(reserva, dados, request.user)
            serializer.save()
            registrar_auditoria(request.user, AcaoAuditoria.EDITAR, reserva, antes=antes, depois=foto(reserva))

        return Response(serializer.data)


class DisponibilidadeReservaVeiculoView(APIView):
    permission_classes = [PodeGerenciarReserva]

    def get(self, request):
        parametros = request.query_params
        dados = {
            "veiculo": get_object_or_404(
                Veiculo, pk=parametros.get("veiculo")
            ),
            "data": parse_date(parametros.get("data", "")),
            "horario_inicio": parse_time(parametros.get("horario_inicio", "")),
            "data_devolucao_prevista": parse_date(
                parametros.get("data_devolucao_prevista", "")
            ),
            "horario_fim": parse_time(parametros.get("horario_fim", "")),
        }
        if not all(dados.values()):
            raise ValidationError({
                "detail": "Informe veículo, datas e horários válidos."
            })
        excluir = request.query_params.get("excluir_reserva")
        reserva = None
        if excluir:
            reserva = get_object_or_404(ReservaVeiculo, pk=excluir)
            self.check_object_permissions(request, reserva)
            antes = foto(reserva)
        validar_disponibilidade(dados, reserva, request.user)
        return Response({"disponivel": True})


