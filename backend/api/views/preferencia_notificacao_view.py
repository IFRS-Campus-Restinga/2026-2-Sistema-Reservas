from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions.regras_comuns import PodeConfigurarNotificacoes
from api.serializers.preferencia_notificacao_serializer import PreferenciaNotificacaoSerializer
from api.services.preferencia_notificacao_service import preferencias_do_usuario, salvar_preferencias


class PreferenciasNotificacaoView(APIView):
    """Lê e salva quais notificações o usuário (admin ou servidor) quer receber."""
    permission_classes = [PodeConfigurarNotificacoes]

    def get(self, request):
        return Response(preferencias_do_usuario(request.user))

    def put(self, request):
        serializer = PreferenciaNotificacaoSerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        salvar_preferencias(request.user, serializer.validated_data)
        return Response(preferencias_do_usuario(request.user))
