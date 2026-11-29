from accounts.models import Setor


def setor_ensino():
    return Setor.objects.filter(nome='Ensino').values_list('id', flat=True).first()


def setor_infraestrutura():
    return Setor.objects.filter(nome='Infraestrutura').values_list('id', flat=True).first()
