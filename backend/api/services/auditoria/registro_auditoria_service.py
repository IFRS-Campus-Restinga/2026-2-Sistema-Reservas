from accounts.enumerations import Papel
from accounts.models import AdministradorAutorizado, HubUser, Setor
from api.enumerations.auditoria_enumerations import EntidadeAuditoria
from api.models.area_model import Area
from api.models.bloco_model import Bloco
from api.models.categoria_recurso_model import CategoriaRecurso
from api.models.equipamento_area_model import EquipamentoArea
from api.models.grupo_model import Grupo
from api.models.log_auditoria_model import LogAuditoria
from api.models.membro_grupo_model import MembroGrupo
from api.models.recorrencia_model import Recorrencia
from api.models.recurso_geral_model import RecursoGeral
from api.models.reserva_area_model import ReservaArea
from api.models.reserva_model import Reserva
from api.models.reserva_recurso_geral_model import ReservaRecursoGeral
from api.models.reserva_veiculo_model import ReservaVeiculo
from api.models.tipo_recurso_model import TipoRecurso
from api.models.veiculo_model import Veiculo
from api.permissions.regras_comuns import usuario_e_admin

ENTIDADE_POR_MODEL = {
    ReservaArea: EntidadeAuditoria.RESERVA_AREA,
    ReservaVeiculo: EntidadeAuditoria.RESERVA_VEICULO,
    ReservaRecursoGeral: EntidadeAuditoria.RESERVA_RECURSO_GERAL,
    Recorrencia: EntidadeAuditoria.RECORRENCIA_RESERVA_AREA,
    Grupo: EntidadeAuditoria.GRUPO,
    MembroGrupo: EntidadeAuditoria.MEMBRO_GRUPO,
    RecursoGeral: EntidadeAuditoria.RECURSO_GERAL,
    TipoRecurso: EntidadeAuditoria.TIPO_RECURSO,
    CategoriaRecurso: EntidadeAuditoria.CATEGORIA_RECURSO,
    Area: EntidadeAuditoria.AREA,
    EquipamentoArea: EntidadeAuditoria.EQUIPAMENTO_AREA,
    Setor: EntidadeAuditoria.SETOR,
    AdministradorAutorizado: EntidadeAuditoria.ADMINISTRADOR,
    Bloco: EntidadeAuditoria.BLOCO,
    Veiculo: EntidadeAuditoria.VEICULO,
}

MODELS_AUDITADOS_PARA_SERVIDOR = (
    Grupo,
    MembroGrupo,
    Reserva,
    ReservaArea,
    ReservaRecursoGeral,
    ReservaVeiculo,
    Recorrencia,
)


def _dono(objeto):
    if isinstance(objeto, (Reserva, Recorrencia)):
        return objeto.usuario
    if isinstance(objeto, Grupo):
        return objeto.criador
    if isinstance(objeto, MembroGrupo):
        return objeto.grupo.criador
    return None


def _usuario_afetado(objeto):
    if isinstance(objeto, MembroGrupo):
        return objeto.usuario
    if isinstance(objeto, AdministradorAutorizado):
        return HubUser.objects.filter(email__iexact=objeto.email).first()
    return _dono(objeto)


def _perfil_auditado(ator, objeto):
    if usuario_e_admin(ator):
        if isinstance(objeto, (Reserva, Recorrencia)) and objeto.usuario_id == ator.pk:
            return None
        return Papel.ADMIN
    if getattr(ator, 'papel', None) == Papel.SERVIDOR and isinstance(objeto, MODELS_AUDITADOS_PARA_SERVIDOR):
        if isinstance(objeto, (Reserva, Recorrencia)) and objeto.usuario_id == ator.pk:
            return None
        return Papel.SERVIDOR
    return None


def registrar_auditoria(ator, acao, objeto=None, *, antes=None, depois=None, entidade=None, descricao=None):
    perfil = _perfil_auditado(ator, objeto)
    if perfil is None:
        return None
    return LogAuditoria.objects.create(
        responsavel=ator,
        perfil_responsavel=perfil,
        acao=acao,
        entidade=entidade or ENTIDADE_POR_MODEL[type(objeto)],
        objeto_id=getattr(objeto, 'pk', None),
        descricao=(descricao or str(objeto))[:255],
        usuario_afetado=_usuario_afetado(objeto),
        dados_antes=antes,
        dados_depois=depois,
    )
