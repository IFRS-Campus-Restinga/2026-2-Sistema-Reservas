from rest_framework import serializers

from api.enumerations.tipo_notificacao import TipoNotificacao


class PreferenciaNotificacaoSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=TipoNotificacao.choices)
    no_sistema = serializers.BooleanField()
    por_email = serializers.BooleanField()
