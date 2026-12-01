from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.enumerations import Papel
from accounts.models import AdministradorAutorizado, HubUser, Setor
from accounts.services.administrador_service import autorizar_administrador, remover_administrador
from api.enumerations.auditoria_enumerations import AcaoAuditoria
from api.models.membro_grupo_model import MembroGrupo
from api.permissions.regras_comuns import SomenteAdmin, SomenteAdminMaster, UsuarioAutenticado
from api.serializers.membro_grupo_serializer import CandidatoMembroSerializer
from api.serializers.usuario_serializer import GrupoDoUsuarioSerializer, UsuarioSerializer
from api.services.auditoria import foto, registrar_auditoria
from api.validators.administrador_validator import validar_alteracao_de_administrador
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


class ServidorListView(APIView):
    permission_classes = [UsuarioAutenticado]

    def get(self, request):
        servidores = HubUser.objects.filter(is_active=True, papel__in=[Papel.SERVIDOR, Papel.ADMIN]).order_by('nome', 'email')
        return listar(request, servidores, CandidatoMembroSerializer)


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


class UsuarioAdministradorView(APIView):
    permission_classes = [SomenteAdminMaster]

    def carregar(self, pk):
        usuario = get_object_or_404(HubUser, pk=pk)
        administrador = AdministradorAutorizado.objects.filter(email__iexact=usuario.email).first()
        validar_alteracao_de_administrador(usuario, administrador)
        return usuario, administrador

    def put(self, request, pk):
        usuario, administrador = self.carregar(pk)
        setor_id = request.data.get('setor')
        setor = get_object_or_404(Setor, pk=setor_id) if setor_id else None
        antes = foto(administrador) if administrador else None
        with transaction.atomic():
            administrador = autorizar_administrador(usuario.email, setor)
            registrar_auditoria(
                request.user, AcaoAuditoria.EDITAR if antes else AcaoAuditoria.CRIAR, administrador,
                antes=antes, depois=foto(administrador), descricao=f'Administrador {usuario.nome or usuario.email}',
            )
        usuario.refresh_from_db()
        return Response(UsuarioSerializer(usuario).data)

    def delete(self, request, pk):
        usuario, administrador = self.carregar(pk)
        if administrador is None:
            raise ValidationError({'detail': 'Este usuário não é administrador.'})
        with transaction.atomic():
            registrar_auditoria(
                request.user, AcaoAuditoria.EXCLUIR, administrador,
                antes=foto(administrador), descricao=f'Administrador {usuario.nome or usuario.email}',
            )
            remover_administrador(usuario)
        usuario.refresh_from_db()
        return Response(UsuarioSerializer(usuario).data)
