from accounts.enumerations import Papel
from accounts.models import AdministradorAutorizado, HubUser, Setor


def e_administrador(email):
    return AdministradorAutorizado.objects.filter(email__iexact=email).exists()


def e_master(usuario):
    return AdministradorAutorizado.objects.filter(email__iexact=usuario.email, master=True).exists()


def setor_do_administrador(usuario):
    return AdministradorAutorizado.objects.filter(email__iexact=usuario.email).values_list('setor_id', flat=True).first()


def buscar_setor(nome):
    return Setor.objects.get(nome__iexact=nome) if nome else None


def autorizar_administrador(email, setor=None, master=False):
    administrador, _ = AdministradorAutorizado.objects.update_or_create(
        email=email.lower(), defaults={'setor': setor, 'master': master},
    )
    HubUser.objects.filter(email__iexact=email).update(papel=Papel.ADMIN, is_staff=True, is_superuser=True)
    return administrador


def remover_administrador(usuario):
    AdministradorAutorizado.objects.filter(email__iexact=usuario.email).delete()
    HubUser.objects.filter(pk=usuario.pk).update(papel=Papel.SERVIDOR, is_staff=False, is_superuser=False)
