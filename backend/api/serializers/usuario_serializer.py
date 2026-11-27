from rest_framework import serializers

from accounts.enumerations import Papel
from accounts.models import AdministradorAutorizado, HubUser


class UsuarioSerializer(serializers.ModelSerializer):
    setor = serializers.SerializerMethodField()

    class Meta:
        model = HubUser
        fields = ['id', 'nome', 'email', 'perfil_acesso', 'papel', 'is_active', 'sincronizado_em', 'setor']

    def get_setor(self, usuario):
        if usuario.papel != Papel.ADMIN:
            return None
        return AdministradorAutorizado.objects.filter(email__iexact=usuario.email).values_list('setor__nome', flat=True).first()
