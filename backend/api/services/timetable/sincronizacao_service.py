from datetime import timedelta
from uuid import uuid4

from django.core import signing
from django.db import transaction
from django.utils import timezone
from api.models.timetable import PeriodoLetivo

from api.models.timetable.sincronizacao_model import ExecucaoTimetable
from api.services.auditoria import registrar_auditoria
from api.enumerations.auditoria_enumerations import AcaoAuditoria, EntidadeAuditoria
from .controle_service import escrita_reservas_area, horario_do_dia, proximo_horario
from .estrutura_timetable_service import EstruturaTimetableService
from .celulas_service import CelulasService
from .reservas_timetable_service import ReservasTimetableService
from .configuracao_service import ConfiguracaoTimetableInvalida, obter_configuracao_grade
from .conflitos_service import cancelar_conflitos, prever_conflitos


def ultima_sincronizacao():
    return (PeriodoLetivo.objects.exclude(ultima_sincronizacao=None)
            .order_by('-ultima_sincronizacao')
            .values_list('ultima_sincronizacao', flat=True).first())


def sincronizacao_concluida():
    instante = timezone.now()
    PeriodoLetivo.objects.filter(ativo=True).update(ultima_sincronizacao=instante)
    return instante


class SincronizacaoEmAndamento(Exception):
    pass


class PreviaDesatualizada(ValueError):
    pass


SALT_PREVIA = 'timetable.previa.v1'
VALIDADE_PREVIA_SEGUNDOS = 10 * 60


def _dados_confirmacao(configuracao, conflitos):
    return {
        'grade_id': configuracao.grade_id,
        'periodo': configuracao.periodo_nome,
        'reservas': sorted(conflito['reserva_id'] for conflito in conflitos),
    }


def _validar_confirmacao(token, configuracao, conflitos):
    try:
        confirmados = signing.loads(token, salt=SALT_PREVIA, max_age=VALIDADE_PREVIA_SEGUNDOS)
    except (signing.BadSignature, signing.SignatureExpired) as erro:
        raise PreviaDesatualizada('A prévia expirou ou é inválida. Gere uma nova prévia antes de sincronizar.') from erro
    if confirmados != _dados_confirmacao(configuracao, conflitos):
        raise PreviaDesatualizada(
            'A grade ou as reservas em conflito mudaram desde a prévia. Revise uma nova prévia antes de sincronizar.'
        )


def validar_tabelas(tabelas):
    if not isinstance(tabelas, list):
        raise ValueError('Resposta inválida do EduPage.')
    por_nome = {t.get('id'): t.get('data_rows') for t in tabelas if isinstance(t, dict)}
    for nome in ('cards', 'lessons', 'classrooms', 'subjects', 'teachers', 'classes'):
        if not isinstance(por_nome.get(nome), list):
            raise ValueError(f'Tabela obrigatória ausente ou inválida: {nome}.')
    if not por_nome['cards'] or not por_nome['lessons'] or not por_nome['classrooms']:
        raise ValueError(
            'Grade vazia recebida do EduPage para o ID configurado. '
            'Confira EDUPAGE_TIMETABLE_ID e o período letivo; a grade anterior foi preservada.'
        )


def prever_sincronizacao():
    """Monta a nova grade em uma transação revertida e retorna os conflitos sem alterar o banco."""
    configuracao = obter_configuracao_grade()
    estrutura = EstruturaTimetableService()
    tabelas = estrutura.api_service.obter_tabelas_brutas()
    validar_tabelas(tabelas)
    with escrita_reservas_area():
        estrutura.preparar_estrutura(tabelas)
        celulas = CelulasService().processar_e_salvar_aulas(tabelas)
        if not celulas:
            raise ValueError('Nenhuma aula válida encontrada. A grade anterior foi preservada.')
        conflitos = prever_conflitos(celulas)
        resultado = {
            'total_aulas': len(celulas),
            'total_conflitos': len(conflitos),
            'conflitos': conflitos,
            'periodo': {
                'nome': configuracao.periodo_nome,
                'inicio': configuracao.data_inicio.isoformat(),
                'fim': configuracao.data_fim.isoformat(),
            },
            'grade_id': configuracao.grade_id,
            'confirmacao': signing.dumps(
                _dados_confirmacao(configuracao, conflitos),
                salt=SALT_PREVIA,
                compress=True,
            ),
        }
        transaction.set_rollback(True)
    return resultado


def sincronizar(usuario=None, automatica=False, confirmacao=None):
    agora = timezone.now()
    with escrita_reservas_area() as config:
        if automatica:
            config.verificado_em = agora
            config.save(update_fields=['verificado_em'])
        if config.token and config.bloqueado_ate and config.bloqueado_ate > agora:
            if automatica:
                return None
            raise SincronizacaoEmAndamento('Já existe uma sincronização em andamento.')
        # Recupera execuções abandonadas, inclusive após reiniciar o processo.
        if config.token:
            ExecucaoTimetable.objects.filter(status='EXECUTANDO').update(
                status='INTERROMPIDA', finalizada_em=agora,
                erro='Processo interrompido ou prazo de execução expirado. Uma nova tentativa é permitida.',
            )
            config.token = None
            config.bloqueado_ate = None
            config.save(update_fields=['token', 'bloqueado_ate'])
        if automatica and config.ativo and config.proxima_execucao is None:
            # Configurações antigas ou recém-criadas podem ainda não ter uma
            # ocorrência persistida. Às 06:00 vencida, a primeira verificação
            # após o boot executa a sincronização imediatamente.
            config.proxima_execucao = horario_do_dia(agora)
            config.save(update_fields=['proxima_execucao'])
        if automatica and (
            not config.ativo or not config.proxima_execucao or config.proxima_execucao > agora
            or (config.tentar_apos and config.tentar_apos > agora)
        ):
            return None
        token = uuid4()
        config.token = token
        # Prazo recuperável após queda; o token impede um processo antigo de publicar.
        config.bloqueado_ate = agora + timedelta(minutes=15)
        config.save(update_fields=['token', 'bloqueado_ate'])
        execucao = ExecucaoTimetable.objects.create(
            origem='AUTOMATICA' if automatica else 'MANUAL', solicitada_por=usuario,
            prevista_para=config.proxima_execucao if automatica else None, iniciada_em=agora,
        )
    try:
        configuracao_grade = obter_configuracao_grade()
        estrutura = EstruturaTimetableService()
        # Rede fora da transação: usuários podem reservar durante a consulta.
        tabelas = estrutura.api_service.obter_tabelas_brutas()
        validar_tabelas(tabelas)
        with escrita_reservas_area() as config:
            if config.token != token:
                raise SincronizacaoEmAndamento('Esta execução foi substituída após expirar.')
            estrutura.preparar_estrutura(tabelas)
            celulas = CelulasService().processar_e_salvar_aulas(tabelas)
            if not celulas:
                raise ValueError('Nenhuma aula válida encontrada. A grade anterior foi preservada.')
            if confirmacao:
                _validar_confirmacao(confirmacao, configuracao_grade, prever_conflitos(celulas))
            total = ReservasTimetableService.gerar_reservas_das_celulas(celulas)
            cancelamentos = cancelar_conflitos(celulas, execucao)
            instante = sincronizacao_concluida()
            execucao.status = 'SUCESSO'
            execucao.finalizada_em = instante
            execucao.total_aulas = len(celulas)
            execucao.total_reservas = total
            execucao.total_canceladas = len(cancelamentos)
            execucao.cancelamentos = cancelamentos
            execucao.save()
            registrar_auditoria(
                usuario or ReservasTimetableService.obter_usuario_responsavel(),
                AcaoAuditoria.SINCRONIZAR, entidade=EntidadeAuditoria.TIMETABLE,
                descricao=f'Sincronização #{execucao.pk} ({execucao.origem}) com o EduPage',
                depois={'execucao_id': execucao.pk, 'total_aulas': len(celulas),
                        'total_reservas': total, 'total_canceladas': len(cancelamentos)},
            )
            if automatica and config.proxima_execucao == execucao.prevista_para:
                # Consolida todos os horários perdidos em uma atualização atual.
                config.proxima_execucao = proximo_horario(instante)
                config.tentar_apos = None
            config.token = None
            config.bloqueado_ate = None
            config.save()
        return execucao
    except Exception as erro:
        # Fora da transação revertida: a falha fica registrada no histórico.
        with escrita_reservas_area() as config:
            if config.token == token:
                ExecucaoTimetable.objects.filter(pk=execucao.pk).update(
                    status='ERRO', finalizada_em=timezone.now(), erro=str(erro)[:2000],
                )
                config.token = None
                config.bloqueado_ate = None
                if automatica:
                    config.tentar_apos = (
                        proximo_horario(timezone.now())
                        if isinstance(erro, ConfiguracaoTimetableInvalida)
                        else timezone.now() + timedelta(minutes=5)
                    )
                config.save()
        raise
