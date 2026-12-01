"""Permissões de acesso e gerenciamento de reservas."""

from rest_framework.exceptions import PermissionDenied

from accounts.enumerations import Papel
from api.enumerations.tipo_recurso_reservavel import TipoRecursoReservavel
from api.models.recorrencia_model import Recorrencia
from .regras_comuns import UsuarioAutenticado, usuario_e_admin
from .regras_reserva import pode_reservar


class PodeConfirmarReserva(UsuarioAutenticado):
    message = "Apenas administradores podem confirmar reservas."

    def tem_permissao(self, request, view):
        return usuario_e_admin(request.user)


def _modalidade_e_tipo_recurso(reserva):
    if hasattr(reserva, "area_id") or getattr(reserva, "reservaarea", None) is not None:
        return TipoRecursoReservavel.AREA, None

    if hasattr(reserva, "recurso_geral_id"):
        recurso = getattr(reserva, "recurso_geral", None)
        return TipoRecursoReservavel.RECURSO_GERAL, getattr(recurso, "tipo_recurso_id", None)

    recurso_especifico = getattr(reserva, "reservarecursogeral", None)
    if recurso_especifico is not None:
        recurso = getattr(recurso_especifico, "recurso_geral", None)
        return TipoRecursoReservavel.RECURSO_GERAL, getattr(recurso, "tipo_recurso_id", None)

    if hasattr(reserva, "veiculo_id") or getattr(reserva, "reservaveiculo", None) is not None:
        return TipoRecursoReservavel.VEICULO, None

    return None, None


def validar_autorizacao_cancelamento(usuario, objeto):
    """Impede que alunos sem grupo vigente cancelem reservas ou recorrências."""
    if usuario_e_admin(usuario) or getattr(usuario, "papel", None) != Papel.ALUNO:
        return

    if isinstance(objeto, Recorrencia):
        reservas = list(
            objeto.reservas.select_related(
                "reservaarea",
                "reservarecursogeral__recurso_geral",
                "reservaveiculo",
            )
        )
        if not reservas:
            return
        chaves = {_modalidade_e_tipo_recurso(reserva) for reserva in reservas}
    else:
        chaves = {_modalidade_e_tipo_recurso(objeto)}

    for modalidade, tipo_recurso_id in chaves:
        if not modalidade or not pode_reservar(usuario, modalidade, tipo_recurso_id):
            raise PermissionDenied(
                "Você não possui mais autorização vigente para cancelar esta reserva."
            )


def usuario_e_dono_ou_admin(user, reserva):
    return usuario_e_admin(user) or reserva.usuario_id == user.id


def usuario_pode_gerenciar_reserva(user, reserva):
    return usuario_e_dono_ou_admin(user, reserva)


class PodeCancelarReserva(UsuarioAutenticado):
    message = "Apenas administradores podem cancelar reservas por esta tela."

    def tem_permissao(self, request, view):
        return usuario_e_admin(request.user)


class PodeConsultarReservasVeiculo(UsuarioAutenticado):
    message = "Você não tem autorização para reservar veículos."

    def tem_permissao(self, request, view):
        return pode_reservar(request.user, TipoRecursoReservavel.VEICULO)


class PodeGerenciarReserva(UsuarioAutenticado):
    message = "Apenas o responsável pela reserva ou um administrador pode realizar esta ação."

    def has_object_permission(self, request, view, obj):
        return usuario_pode_gerenciar_reserva(request.user, obj)


