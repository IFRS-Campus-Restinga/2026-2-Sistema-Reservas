from accounts.models import AdministradorAutorizado
from api.permissions.regras_comuns import UsuarioAutenticado, usuario_e_admin


def pode_configurar_timetable(usuario):
    return usuario_e_admin(usuario) and AdministradorAutorizado.objects.filter(
        master=True, email__iexact=usuario.email,
    ).exists()


class PodeConfigurarTimetable(UsuarioAutenticado):
    message = 'Apenas administradores master podem ativar ou desativar a sincronização automática.'

    def tem_permissao(self, request, view):
        return pode_configurar_timetable(request.user)
