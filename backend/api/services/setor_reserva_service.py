from django.contrib.auth import get_user_model
from django.db.models import Q
from django.db.models.functions import Coalesce

from accounts.models import AdministradorAutorizado
from accounts.services.administrador_service import setor_do_administrador
from api.models.reserva_model import Reserva
from api.permissions.regras_comuns import filtro_usuario_admin


def _setor_da_reserva():
    return Coalesce(
        'reservaarea__area__setor',
        'reservaveiculo__veiculo__setor',
        'reservarecursogeral__recurso_geral__tipo_recurso__setor',
    )


def filtrar_pelo_setor_do_admin(reservas, usuario):
    setor = setor_do_administrador(usuario)
    if setor is None:
        return reservas
    return reservas.alias(setor_responsavel=_setor_da_reserva()).filter(
        Q(setor_responsavel=setor) | Q(setor_responsavel__isnull=True)
    )


def administradores_responsaveis(reserva):
    administradores = get_user_model().objects.filter(filtro_usuario_admin(), is_active=True).distinct()
    if hasattr(reserva, 'reservaveiculo'):
        from api.services.fluxo_veiculo_service import pode_autorizar_veiculo
        return [admin for admin in administradores if pode_autorizar_veiculo(admin)]
    setor = (
        Reserva.objects.filter(pk=reserva.pk)
        .annotate(setor_responsavel=_setor_da_reserva())
        .values_list('setor_responsavel', flat=True)
        .first()
    )
    if setor is None:
        return administradores
    de_outros_setores = AdministradorAutorizado.objects.exclude(setor=None).exclude(setor_id=setor).values('email')
    return administradores.exclude(email__in=de_outros_setores)
