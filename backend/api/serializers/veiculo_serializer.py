from rest_framework import serializers
from api.models.veiculo_model import Veiculo

class VeiculoSerializer(serializers.ModelSerializer):
    setor_nome = serializers.CharField(source='setor.nome', read_only=True, allow_null=True)

    class Meta:
        model = Veiculo
        fields = "__all__"