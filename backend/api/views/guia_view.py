from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.enumerations.guia import Guia
from api.permissions.regras_comuns import UsuarioAutenticado


class MarcarGuiaVistoView(APIView):
    """Registra que o usuário concluiu ou pulou o guia de uso de uma tela."""
    permission_classes = [UsuarioAutenticado]

    def patch(self, request, guia):
        if guia not in Guia.values:
            return Response({"detail": "Guia inválido."}, status=status.HTTP_400_BAD_REQUEST)

        usuario = request.user
        if guia not in usuario.guias_vistos:
            usuario.guias_vistos = [*usuario.guias_vistos, guia]
            usuario.save(update_fields=["guias_vistos"])

        return Response({"guias_vistos": usuario.guias_vistos})
