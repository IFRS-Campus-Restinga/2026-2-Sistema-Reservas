from rest_framework import serializers

from accounts.enumerations import Papel
from accounts.models import AdministradorAutorizado, HubUser
from api.models.grupo_model import Grupo
from api.models.membro_grupo_model import MembroGrupo


class UsuarioSerializer(serializers.ModelSerializer):
    administrador = serializers.SerializerMethodField()

    class Meta:
        model = HubUser
        fields = ['id', 'nome', 'email', 'perfil_acesso', 'papel', 'is_active', 'sincronizado_em', 'administrador']

    def get_administrador(self, usuario):
        if usuario.papel != Papel.ADMIN:
            return None
        administrador = AdministradorAutorizado.objects.filter(email__iexact=usuario.email).select_related('setor').first()
        if administrador is None:
            return None
        return {
            'setor_id': administrador.setor_id,
            'setor': administrador.setor.nome if administrador.setor else None,
            'master': administrador.master,
        }


class GrupoResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grupo
        fields = ['id', 'nome', 'data_inicio_validade', 'data_fim_validade']


class GrupoDoUsuarioSerializer(serializers.ModelSerializer):
    grupo = GrupoResumoSerializer(read_only=True)

    class Meta:
        model = MembroGrupo
        fields = ['id', 'grupo', 'data_fim_validade']
