from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from accounts.enumerations import Papel
from accounts.models import AdministradorAutorizado, HubUser
from api.permissions.regras_comuns import SomenteAdmin
from api.serializers.usuario_serializer import UsuarioSerializer
from .view_helpers import listar


class UsuarioListView(APIView):
    permission_classes = [SomenteAdmin]

    def get(self, request):
        usuarios = HubUser.objects.order_by('nome', 'email')
        if request.query_params.get('incluir_inativos') != 'true':
            usuarios = usuarios.filter(is_active=True)
        setor = request.query_params.get('setor', 'todos')
        if setor != 'todos':
            usuarios = self.filtrar_por_setor(usuarios.filter(papel=Papel.ADMIN), setor)
        return listar(request, usuarios, UsuarioSerializer)

    def filtrar_por_setor(self, administradores, setor):
        com_setor = AdministradorAutorizado.objects.exclude(setor=None)
        if setor == 'geral':
            return administradores.exclude(email__in=com_setor.values('email'))
        try:
            return administradores.filter(email__in=com_setor.filter(setor_id=int(setor)).values('email'))
        except ValueError:
            raise ValidationError({'setor': 'Informe o id do setor ou "geral".'})
