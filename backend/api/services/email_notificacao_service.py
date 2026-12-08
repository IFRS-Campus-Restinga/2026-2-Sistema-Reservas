"""Envio por e-mail das notificações do sistema."""

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

from api.services.preferencia_notificacao_service import recebe_por_email

logger = logging.getLogger(__name__)


def montar_email(notificacao):
    """Monta assunto, texto e destinatário do e-mail de uma notificação."""
    usuario = notificacao.usuario
    nome = getattr(usuario, 'nome', '')
    linhas = [
        f'Olá, {nome}.' if nome else 'Olá.',
        '',
        notificacao.mensagem,
        '',
        f'Abra o sistema para ver os detalhes: {settings.SISTEMA_URL.rstrip("/")}/notificacoes',
        '',
        'Sistema de Reservas - IFRS Campus Restinga',
        'Este é um e-mail automático. Você pode escolher quais avisos recebe por e-mail em '
        'Notificações > Configurar.',
    ]

    destinatario = usuario.email
    if settings.EMAIL_REDIRECIONAR_PARA:
        # Trava de teste: tudo vai para um endereço só, avisando para quem iria de verdade.
        linhas = [f'[TESTE] Este e-mail seria enviado para: {usuario.email}', ''] + linhas
        destinatario = settings.EMAIL_REDIRECIONAR_PARA

    return {
        'subject': f'[Reservas IFRS] {notificacao.titulo}',
        'message': '\n'.join(linhas),
        'recipient_list': [destinatario],
    }


def enviar_email_notificacao(notificacao):
    """
    Envia o e-mail se a pessoa recebe esse tipo por e-mail.
    Uma falha no envio só fica registrada no log: não pode quebrar a reserva.
    Retorna True quando o e-mail foi enviado.
    """
    if notificacao is None or not recebe_por_email(notificacao.usuario, notificacao.tipo):
        return False

    try:
        send_mail(from_email=settings.DEFAULT_FROM_EMAIL, fail_silently=False, **montar_email(notificacao))
    except Exception:
        logger.exception('Falha ao enviar o e-mail da notificação %s.', notificacao.pk)
        return False
    return True


def agendar_email_notificacao(notificacao):
    """
    Envia o e-mail só depois que a operação (reserva, termo...) terminar de salvar no banco.
    Se a operação der erro e for desfeita, nenhum e-mail sai.
    """
    if notificacao is not None:
        transaction.on_commit(lambda: enviar_email_notificacao(notificacao))
    return notificacao
