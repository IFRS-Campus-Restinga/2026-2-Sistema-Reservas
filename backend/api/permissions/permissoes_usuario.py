from accounts.services.administrador_service import e_master
from api.models.reserva_model import Reserva
from .grupo_permissions import tipos_grupo_que_pode_criar
from .regras_comuns import usuario_e_admin, usuario_pode_configurar_notificacoes
from .regras_reserva import autorizacoes_vigentes, tipos_reserva_livre


def permissoes_do_usuario(usuario):
    possui_reservas = (
        Reserva.objects.filter(usuario=usuario).exists()
        if getattr(usuario, 'is_authenticated', False) and usuario.pk is not None
        else False
    )
    return {
        'administrador': usuario_e_admin(usuario),
        'administrador_master': bool(getattr(usuario, 'email', None)) and e_master(usuario),
        'criar_grupos_de': tipos_grupo_que_pode_criar(usuario),
        'reservar_sem_grupo': list(tipos_reserva_livre(usuario)),
        'possui_reservas': possui_reservas,
        'configurar_notificacoes': usuario_pode_configurar_notificacoes(usuario),
    }


def resumo_autorizacoes(usuario):
    return [
        {
            'grupo': membro.grupo.id,
            'grupo_nome': membro.grupo.nome,
            'tipos_recurso_autorizados': membro.grupo.tipos_recurso_autorizados,
            'tipos_recurso': [tipo_recurso.id for tipo_recurso in membro.grupo.tipos_recurso],
            'valido_ate': membro.data_fim_validade or membro.grupo.data_fim_validade,
        }
        for membro in autorizacoes_vigentes(usuario)
    ]
