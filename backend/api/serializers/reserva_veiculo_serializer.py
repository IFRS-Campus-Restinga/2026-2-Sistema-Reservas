from rest_framework import serializers

from api.models.reserva_veiculo_model import ReservaVeiculo
from api.models.veiculo_model import Veiculo
from .recorrencia_serializer import RecorrenciaSerializer, validar_recorrencia
from .reserva_area_serializer import UsuarioResumoSerializer


class VeiculoResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Veiculo
        fields = ['id', 'nome', 'placa', 'modelo', 'capacidade']


class ReservaVeiculoSerializer(serializers.ModelSerializer):
    recorrencia = RecorrenciaSerializer(required=False, allow_null=True)
    usuario_detalhe = UsuarioResumoSerializer(source='usuario', read_only=True)
    veiculo_detalhe = VeiculoResumoSerializer(source='veiculo', read_only=True)

    class Meta:
        model = ReservaVeiculo
        fields = [
            'id', 'nome', 'descricao', 'status', 'data', 'horario_inicio',
            'horario_fim', 'duracao', 'tipo_reserva', 'usuario', 'usuario_detalhe',
            'veiculo', 'veiculo_detalhe', 'destino', 'finalidade', 'quantidade_passageiros', 'data_devolucao_prevista',
            'recorrencia',
        ]
        read_only_fields = ['id', 'status', 'duracao', 'tipo_reserva', 'usuario']

    def validate(self, dados):
        recorrencia = dados.get('recorrencia')

        if recorrencia:
            validar_recorrencia(dados.get('data', getattr(self.instance, 'data', None)), recorrencia)

        return dados


class OcupacaoReservaVeiculoSerializer(serializers.ModelSerializer):

    class Meta:
        model = ReservaVeiculo
        fields = [
            'id', 'status', 'veiculo', 'data', 'horario_inicio',
            'data_devolucao_prevista', 'horario_fim',
        ]
        read_only_fields = fields
