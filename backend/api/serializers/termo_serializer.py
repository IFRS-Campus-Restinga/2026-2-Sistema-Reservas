from rest_framework import serializers

from api.enumerations.status_termo import StatusTermo


class AnaliseTermoSerializer(serializers.Serializer):
    condutor = serializers.CharField(max_length=150, required=False, allow_blank=True)
    numero_guia = serializers.CharField(max_length=50, required=False, allow_blank=True)
    termo_id = serializers.IntegerField(min_value=1)
    status = serializers.ChoiceField(choices=[StatusTermo.APROVADO, StatusTermo.REJEITADO, 'RECUSAR'])
    motivo = serializers.CharField(max_length=1000, required=False, allow_blank=True, default='')

    def validate(self, dados):
        if dados['status'] in (StatusTermo.REJEITADO, 'RECUSAR') and not dados['motivo'].strip():
            raise serializers.ValidationError({'motivo': 'Informe o motivo da rejeição.'})
        return dados
