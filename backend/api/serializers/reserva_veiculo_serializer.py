from rest_framework import serializers
from api.validators.cpf_validator import cpf_valido

from api.models.reserva_veiculo_model import ReservaVeiculo
from api.models.veiculo_model import Veiculo
from .recorrencia_serializer import RecorrenciaSerializer, validar_recorrencia
from .reserva_area_serializer import UsuarioResumoSerializer


class VeiculoResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Veiculo
        fields = ['id', 'nome', 'placa', 'modelo', 'capacidade']


class ReservaVeiculoSerializer(serializers.ModelSerializer):
    fim_previsto = serializers.SerializerMethodField()

    def get_fim_previsto(self, reserva):
        from api.services.reserva_veiculo_service import instante
        return instante(reserva.data_devolucao_prevista, reserva.horario_fim).isoformat()

    recorrencia = RecorrenciaSerializer(required=False, allow_null=True)
    usuario_detalhe = UsuarioResumoSerializer(source='usuario', read_only=True)
    veiculo_detalhe = VeiculoResumoSerializer(source='veiculo', read_only=True)

    class Meta:
        model = ReservaVeiculo
        fields = [
            'id', 'nome', 'descricao', 'status', 'data', 'horario_inicio',
            'horario_fim', 'duracao', 'tipo_reserva', 'usuario', 'usuario_detalhe',
            'veiculo', 'veiculo_detalhe', 'destino', 'finalidade', 'quantidade_passageiros', 'data_devolucao_prevista',
            'fim_previsto', 'recorrencia', 'passageiros',
            'condutor', 'numero_guia', 'fluxo_chefia',
        ]
        read_only_fields = ['id', 'status', 'duracao', 'tipo_reserva', 'usuario', 'fluxo_chefia', 'numero_guia', 'condutor']

    def validate(self, dados):
        recorrencia = dados.get('recorrencia')

        if recorrencia:
            validar_recorrencia(dados.get('data', getattr(self.instance, 'data', None)), recorrencia)

        if 'passageiros' in dados or 'quantidade_passageiros' in dados:
            passageiros = dados.get('passageiros', getattr(self.instance, 'passageiros', ''))
            for indice, linha in enumerate(passageiros.splitlines(), 1):
                if ' | CPF: ' in linha:
                    cpf = linha.split(' | CPF: ', 1)[1].strip()
                    if cpf and not cpf_valido(cpf):
                        raise serializers.ValidationError({'passageiros': f'CPF inválido do passageiro {indice}.'})
            ocupantes = dados.get('quantidade_passageiros', getattr(self.instance, 'quantidade_passageiros', 1))
            if len([linha for linha in passageiros.splitlines() if linha.strip()]) > max(0, ocupantes):
                raise serializers.ValidationError({'passageiros': 'A lista excede a quantidade de ocupantes.'})

        return dados


class OcupacaoReservaVeiculoSerializer(serializers.ModelSerializer):

    class Meta:
        model = ReservaVeiculo
        fields = [
            'id', 'status', 'veiculo', 'data', 'horario_inicio',
            'data_devolucao_prevista', 'horario_fim',
        ]
        read_only_fields = fields
