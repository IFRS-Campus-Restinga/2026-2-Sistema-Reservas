from rest_framework import serializers

from accounts.enumerations import Papel
from accounts.models import AdministradorAutorizado, HubUser
from api.models.grupo_model import Grupo
from api.models.membro_grupo_model import MembroGrupo


class UsuarioSerializer(serializers.ModelSerializer):
    setor = serializers.SerializerMethodField()

    class Meta:
        model = HubUser
        fields = ['id', 'nome', 'email', 'perfil_acesso', 'papel', 'is_active', 'sincronizado_em', 'setor']

    def get_setor(self, usuario):
        if usuario.papel != Papel.ADMIN:
            return None
        return AdministradorAutorizado.objects.filter(email__iexact=usuario.email).values_list('setor__nome', flat=True).first()


class GrupoResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grupo
        fields = ['id', 'nome', 'data_inicio_validade', 'data_fim_validade']


class GrupoDoUsuarioSerializer(serializers.ModelSerializer):
    grupo = GrupoResumoSerializer(read_only=True)

    class Meta:
        model = MembroGrupo
        fields = ['id', 'grupo', 'data_fim_validade']
