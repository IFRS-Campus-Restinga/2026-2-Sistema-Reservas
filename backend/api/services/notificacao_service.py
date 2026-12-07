"""Serviço de criação e gerenciamento de notificações de reservas, termos e grupos."""

from datetime import timedelta

from django.utils import timezone
from api.enumerations.status_termo import StatusTermo
from api.enumerations.tipo_notificacao import TipoNotificacao
from api.enumerations.tipo_termo import TipoTermo
from api.models.grupo_model import Grupo
from api.models.notificacao_model import Notificacao
from api.services.setor_reserva_service import administradores_responsaveis
from api.services.preferencia_notificacao_service import recebe_no_sistema
from api.services.email_notificacao_service import agendar_email_notificacao

DIAS_AVISO_VENCIMENTO_GRUPO = 7

NOTIFICACOES_TERMO_OPERACIONAL = {
    TipoTermo.CHEFIA_VEICULO: {
        'nome': 'autorização da chefia', 'enviado': TipoNotificacao.CHEFIA_ENVIADA,
        'reenviado': TipoNotificacao.CHEFIA_ENVIADA, 'aprovado': TipoNotificacao.CHEFIA_APROVADA,
        'rejeitado': TipoNotificacao.CHEFIA_REJEITADA,
        'apos_aprovacao': 'A reserva foi autorizada pela Infraestrutura. Aguarde a etapa de retirada.',
    },
    TipoTermo.RETIRADA_VEICULO: {
        'nome': 'retirada',
        'enviado': TipoNotificacao.RETIRADA_ENVIADA,
        'reenviado': TipoNotificacao.RETIRADA_REENVIADA,
        'aprovado': TipoNotificacao.RETIRADA_APROVADA,
        'rejeitado': TipoNotificacao.RETIRADA_REJEITADA,
        'apos_aprovacao': 'Ao devolver o veículo, envie o termo de devolução.',
    },
    TipoTermo.DEVOLUCAO_VEICULO: {
        'nome': 'devolução',
        'enviado': TipoNotificacao.DEVOLUCAO_ENVIADA,
        'reenviado': TipoNotificacao.DEVOLUCAO_REENVIADA,
        'aprovado': TipoNotificacao.DEVOLUCAO_APROVADA,
        'rejeitado': TipoNotificacao.DEVOLUCAO_REJEITADA,
        'apos_aprovacao': 'A reserva foi concluída.',
    },
}

# qual documento cada tipo de notificação de termo se refere (usado pelo serializer)
TIPO_TERMO_POR_NOTIFICACAO = {
    TipoNotificacao.TERMO_ENVIADO: TipoTermo.RESPONSABILIDADE,
    TipoNotificacao.TERMO_REENVIADO: TipoTermo.RESPONSABILIDADE,
    TipoNotificacao.TERMO_APROVADO: TipoTermo.RESPONSABILIDADE,
    TipoNotificacao.TERMO_REJEITADO: TipoTermo.RESPONSABILIDADE,
}
for _tipo_termo, _config in NOTIFICACOES_TERMO_OPERACIONAL.items():
    for _evento in ('enviado', 'reenviado', 'aprovado', 'rejeitado'):
        TIPO_TERMO_POR_NOTIFICACAO[_config[_evento]] = _tipo_termo

TIPOS_NOTIFICACAO_TERMO_REJEITADO = (
    TipoNotificacao.TERMO_REJEITADO,
    TipoNotificacao.RETIRADA_REJEITADA,
    TipoNotificacao.DEVOLUCAO_REJEITADA,
)


def _somente_email(usuario, tipo, titulo, mensagem):
    """
    O tipo está desligado no sino: a notificação não é criada no sistema,
    mas o e-mail ainda vai se a pessoa deixou o e-mail ligado (são independentes).
    """
    agendar_email_notificacao(Notificacao(usuario=usuario, tipo=tipo, titulo=titulo, mensagem=mensagem[:255]))
    return None


def criar_notificacao_confirmacao(reserva):
    """Cria a notificação enviada ao dono quando a reserva é confirmada."""
    titulo = "Reserva confirmada"
    mensagem = f'Sua reserva "{reserva.nome}" foi confirmada.'
    if not recebe_no_sistema(reserva.usuario, TipoNotificacao.CONFIRMACAO_RESERVA):
        return _somente_email(reserva.usuario, TipoNotificacao.CONFIRMACAO_RESERVA, titulo, mensagem)

    notificacao, criada = Notificacao.objects.get_or_create(
        usuario=reserva.usuario,
        reserva=reserva,
        tipo=TipoNotificacao.CONFIRMACAO_RESERVA,
        defaults={"titulo": titulo, "mensagem": mensagem},
    )
    if criada:
        agendar_email_notificacao(notificacao)
    return notificacao

def criar_notificacao_cancelamento(reserva):
    titulo = "Reserva cancelada"
    mensagem = f'Sua reserva "{reserva.nome}" foi cancelada pelo administrador.'
    if not recebe_no_sistema(reserva.usuario, TipoNotificacao.CANCELAMENTO_RESERVA):
        return _somente_email(reserva.usuario, TipoNotificacao.CANCELAMENTO_RESERVA, titulo, mensagem)

    notificacao, criada = Notificacao.objects.get_or_create(
        usuario=reserva.usuario,
        reserva=reserva,
        tipo=TipoNotificacao.CANCELAMENTO_RESERVA,
        defaults={"titulo": titulo, "mensagem": mensagem},
    )
    if criada:
        agendar_email_notificacao(notificacao)

    return notificacao


def criar_notificacao_cancelamento_por_terceiro(reserva, ator, mensagem=None):
    """Notifica o dono da reserva quando ela é cancelada por um administrador."""
    nome_ator = getattr(ator, 'nome', None) or getattr(ator, 'email', None) or 'administrador'
    mensagem = mensagem or f'Sua reserva "{reserva.nome}" foi cancelada pela administração ({nome_ator}).'

    return _registrar_notificacao(
        usuario=reserva.usuario,
        reserva=reserva,
        tipo=TipoNotificacao.CANCELAMENTO_RESERVA,
        titulo="Reserva cancelada",
        mensagem=mensagem,
    )


def criar_notificacao_alteracao_por_terceiro(reserva, ator):
    """Notifica o dono da reserva quando ela é alterada por um administrador."""
    nome_ator = getattr(ator, 'nome', None) or getattr(ator, 'email', None) or 'administrador'
    mensagem = f'Sua reserva "{reserva.nome}" foi alterada pela administração ({nome_ator}).'

    return _registrar_notificacao(
        usuario=reserva.usuario,
        reserva=reserva,
        tipo=TipoNotificacao.ALTERACAO_RESERVA,
        titulo="Reserva alterada",
        mensagem=mensagem,
    )

def _registrar_notificacao(usuario, reserva, tipo, titulo, mensagem):
    # O usuário pode ter desligado este tipo nas configurações (as obrigatórias chegam sempre).
    if not recebe_no_sistema(usuario, tipo):
        return _somente_email(usuario, tipo, titulo, mensagem)

    notificacao, _ = Notificacao.objects.update_or_create(
        usuario=usuario,
        reserva=reserva,
        tipo=tipo,
        defaults={
            "titulo": titulo,
            "mensagem": mensagem[:255],
            "lida": False,
            "lida_em": None,
            "criada_em": timezone.now(),
        },
    )

    # Cada chamada aqui é um acontecimento novo (enviou, reenviou, analisou...), então manda o e-mail.
    return agendar_email_notificacao(notificacao)

def criar_notificacao_termo_enviado(termo, reenviado=False):
    reserva = termo.reserva
    responsavel = termo.enviado_por.nome or termo.enviado_por.email

    tipo = (
        TipoNotificacao.TERMO_REENVIADO
        if reenviado
        else TipoNotificacao.TERMO_ENVIADO
    )

    titulo = (
        "Termo reenviado para análise"
        if reenviado
        else "Novo termo para análise"
    )

    acao = "reenviou" if reenviado else "enviou"

    mensagem = (
        f'{responsavel} {acao} o termo de responsabilidade '
        f'da reserva "{reserva.nome}".'
    )

    for administrador in administradores_responsaveis(reserva):
        _registrar_notificacao(
            administrador,
            reserva,
            tipo,
            titulo,
            mensagem,
        )

def criar_notificacao_termo_aprovado(reserva):
    return _registrar_notificacao(
        reserva.usuario,
        reserva,
        TipoNotificacao.TERMO_APROVADO,
        "Termo aprovado",
        (
            f'O termo da reserva "{reserva.nome}" foi aprovado '
            "e sua reserva foi confirmada."
        ),
    )

def criar_notificacao_termo_rejeitado(reserva, motivo):
    motivo = (motivo or "").strip()

    return _registrar_notificacao(
        reserva.usuario,
        reserva,
        TipoNotificacao.TERMO_REJEITADO,
        "Termo recusado",
        (
            f'O termo da reserva "{reserva.nome}" foi recusado. '
            f'Motivo: {motivo}'
        ),
    )


def criar_notificacao_termo_operacional_enviado(termo, reenviado=False):
    """Avisa os administradores sobre envio/reenvio do termo de retirada ou devolução."""
    reserva = termo.reserva
    config = NOTIFICACOES_TERMO_OPERACIONAL[termo.tipo]
    nome = config['nome']
    responsavel = termo.enviado_por.nome or termo.enviado_por.email

    tipo = config['reenviado'] if reenviado else config['enviado']
    titulo = (
        f'Termo de {nome} reenviado para análise'
        if reenviado
        else f'Novo termo de {nome} para análise'
    )
    acao = 'reenviou' if reenviado else 'enviou'
    mensagem = f'{responsavel} {acao} o termo de {nome} da reserva "{reserva.nome}".'

    for administrador in administradores_responsaveis(reserva):
        _registrar_notificacao(administrador, reserva, tipo, titulo, mensagem)


def criar_notificacao_termo_operacional_analisado(reserva, tipo_termo, decisao, motivo=''):
    """Avisa o responsável pela reserva sobre a análise do termo de retirada ou devolução."""
    config = NOTIFICACOES_TERMO_OPERACIONAL[tipo_termo]
    nome = config['nome']

    if decisao == StatusTermo.APROVADO:
        return _registrar_notificacao(
            reserva.usuario,
            reserva,
            config['aprovado'],
            f'Termo de {nome} aprovado',
            f'O termo de {nome} da reserva "{reserva.nome}" foi aprovado. {config["apos_aprovacao"]}',
        )

    motivo = (motivo or '').strip()
    return _registrar_notificacao(
        reserva.usuario,
        reserva,
        config['rejeitado'],
        f'Termo de {nome} recusado',
        f'O termo de {nome} da reserva "{reserva.nome}" foi recusado. Motivo: {motivo}',
    )


def _mensagem_vencimento_grupo(grupo, hoje):
    data_formatada = grupo.data_fim_validade.strftime("%d/%m/%Y")
    dias_restantes = (grupo.data_fim_validade - hoje).days
    if dias_restantes == 0:
        return f'A vigência do grupo "{grupo.nome}" vence hoje ({data_formatada}).'
    if dias_restantes == 1:
        return f'A vigência do grupo "{grupo.nome}" vence amanhã ({data_formatada}).'
    return f'A vigência do grupo "{grupo.nome}" vence em {dias_restantes} dias ({data_formatada}).'


def notificar_grupos_proximos_vencimento(usuario, dias_antecedencia=DIAS_AVISO_VENCIMENTO_GRUPO):
    """Garante notificação ao criador para grupos ativos que vencem dentro da janela configurada."""
    if not getattr(usuario, "is_authenticated", False) or usuario.pk is None:
        return []

    hoje = timezone.localdate()
    limite = hoje + timedelta(days=dias_antecedencia)
    grupos = list(
        Grupo.objects.filter(
            criador=usuario,
            data_fim_validade__gte=hoje,
            data_fim_validade__lte=limite,
        )
    )
    ids_grupos_vencendo = [grupo.id for grupo in grupos]
    Notificacao.objects.filter(
        usuario=usuario,
        tipo=TipoNotificacao.GRUPO_PROXIMO_VENCIMENTO,
    ).exclude(grupo_id__in=ids_grupos_vencendo).delete()

    if not grupos or not recebe_no_sistema(usuario, TipoNotificacao.GRUPO_PROXIMO_VENCIMENTO):
        return []

    existentes = {
        notificacao.grupo_id: notificacao
        for notificacao in Notificacao.objects.filter(
            usuario=usuario,
            tipo=TipoNotificacao.GRUPO_PROXIMO_VENCIMENTO,
            grupo_id__in=[grupo.id for grupo in grupos],
        )
    }

    criadas_ou_atualizadas = []
    agora = timezone.now()
    for grupo in grupos:
        existente = existentes.get(grupo.id)
        if existente and existente.data_referencia == grupo.data_fim_validade:
            continue

        notificacao, _ = Notificacao.objects.update_or_create(
            usuario=usuario,
            grupo=grupo,
            tipo=TipoNotificacao.GRUPO_PROXIMO_VENCIMENTO,
            defaults={
                "titulo": "Vigência de grupo próxima do vencimento",
                "mensagem": _mensagem_vencimento_grupo(grupo, hoje)[:255],
                "data_referencia": grupo.data_fim_validade,
                "lida": False,
                "lida_em": None,
                "criada_em": agora,
            },
        )
        agendar_email_notificacao(notificacao)
        criadas_ou_atualizadas.append(notificacao)

    return criadas_ou_atualizadas
