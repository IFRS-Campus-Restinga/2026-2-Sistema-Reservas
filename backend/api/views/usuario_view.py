from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.enumerations import Papel
from accounts.models import AdministradorAutorizado, HubUser
from api.enumerations.auditoria_enumerations import AcaoAuditoria
from api.models.membro_grupo_model import MembroGrupo
from api.permissions.regras_comuns import SomenteAdmin
from api.serializers.usuario_serializer import GrupoDoUsuarioSerializer, UsuarioSerializer
from api.services.auditoria import foto, registrar_auditoria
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


class UsuarioGruposView(APIView):
    permission_classes = [SomenteAdmin]

    def get_membros(self, pk):
        usuario = get_object_or_404(HubUser, pk=pk)
        return MembroGrupo.objects.filter(usuario=usuario).select_related('grupo').order_by('grupo__nome')

    def get(self, request, pk):
        return listar(request, self.get_membros(pk), GrupoDoUsuarioSerializer)

    def delete(self, request, pk):
        with transaction.atomic():
            for membro in self.get_membros(pk):
                registrar_auditoria(request.user, AcaoAuditoria.EXCLUIR, membro, antes=foto(membro))
                membro.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
