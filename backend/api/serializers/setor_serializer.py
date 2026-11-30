from rest_framework import serializers

from accounts.models import HubUser, Setor


class SetorSerializer(serializers.ModelSerializer):
    administradores = serializers.SerializerMethodField()

    class Meta:
        model = Setor
        fields = ['id', 'nome', 'administradores']

    def get_administradores(self, setor):
        emails = [administrador.email for administrador in setor.administradores.all()]
        nomes = dict(HubUser.objects.filter(email__in=emails).values_list('email', 'nome'))
        return [{'email': email, 'nome': nomes.get(email, '')} for email in emails]

    def validate_nome(self, valor):
        valor = valor.strip()
        if len(valor) < 2:
            raise serializers.ValidationError('Informe um nome com pelo menos 2 caracteres.')
        repetidos = Setor.objects.filter(nome__iexact=valor)
        if self.instance:
            repetidos = repetidos.exclude(pk=self.instance.pk)
        if repetidos.exists():
            raise serializers.ValidationError('Já existe um setor com esse nome.')
        return valor
