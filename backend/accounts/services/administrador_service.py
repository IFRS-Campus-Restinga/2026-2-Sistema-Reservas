from accounts.enumerations import Papel
from accounts.models import AdministradorAutorizado, HubUser, Setor


def e_administrador(email):
    return AdministradorAutorizado.objects.filter(email__iexact=email).exists()


def setor_do_administrador(usuario):
    return AdministradorAutorizado.objects.filter(email__iexact=usuario.email).values_list('setor_id', flat=True).first()


def autorizar_administrador(email, nome_setor=None):
    setor = Setor.objects.get(nome__iexact=nome_setor) if nome_setor else None
    AdministradorAutorizado.objects.update_or_create(email=email.lower(), defaults={'setor': setor})
    HubUser.objects.filter(email__iexact=email).update(papel=Papel.ADMIN, is_staff=True, is_superuser=True)
