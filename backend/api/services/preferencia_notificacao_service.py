from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import ValidationError

from api.enumerations.tipo_notificacao import TipoNotificacao
from api.models.preferencia_notificacao_model import PreferenciaNotificacao
from api.permissions.regras_comuns import usuario_e_admin, usuario_pode_configurar_notificacoes

# Liga/desliga o envio de e-mail das notificações pelo .env (EMAIL_NOTIFICACOES_ATIVO).
# Desligado, nenhum e-mail sai e a tela desabilita a coluna de e-mail.
def envio_email_disponivel():
    return getattr(settings, 'EMAIL_NOTIFICACOES_ATIVO', True)


# Avisos que exigem uma ação da pessoa ou mudam a data da reserva: não podem ser desligados,
# para ninguém perder prazo por ter desativado sem querer.
TIPOS_OBRIGATORIOS = {
    TipoNotificacao.CANCELAMENTO_RESERVA,
    TipoNotificacao.ALTERACAO_RESERVA,
    TipoNotificacao.TERMO_REJEITADO,
    TipoNotificacao.RETIRADA_REJEITADA,
    TipoNotificacao.DEVOLUCAO_REJEITADA,
    TipoNotificacao.CHEFIA_REJEITADA,
}

# Avisos importantes que chegam sempre por e-mail, para qualquer perfil: mudam se a reserva
# vai acontecer ou pedem uma ação da pessoa. Os outros vêm ligados por padrão e podem ser desligados.
TIPOS_EMAIL_OBRIGATORIO = {
    TipoNotificacao.CONFIRMACAO_RESERVA,
    TipoNotificacao.CANCELAMENTO_RESERVA,
    TipoNotificacao.ALTERACAO_RESERVA,
    TipoNotificacao.TERMO_REJEITADO,
    TipoNotificacao.RETIRADA_REJEITADA,
    TipoNotificacao.DEVOLUCAO_REJEITADA,
    TipoNotificacao.CHEFIA_APROVADA,
    TipoNotificacao.CHEFIA_REJEITADA,
}


def notificacao_obrigatoria(tipo):
    """Aceita tanto o enum quanto o texto que vem da API ('CANCELAMENTO_RESERVA')."""
    return str(tipo) in {obrigatorio.value for obrigatorio in TIPOS_OBRIGATORIOS}


def email_obrigatorio(tipo):
    return str(tipo) in {obrigatorio.value for obrigatorio in TIPOS_EMAIL_OBRIGATORIO}

# Tipos que só chegam para administradores (análise de termos enviados pelos usuários).
TIPOS_SOMENTE_ADMIN = {
    TipoNotificacao.TERMO_ENVIADO,
    TipoNotificacao.TERMO_REENVIADO,
    TipoNotificacao.RETIRADA_ENVIADA,
    TipoNotificacao.RETIRADA_REENVIADA,
    TipoNotificacao.DEVOLUCAO_ENVIADA,
    TipoNotificacao.DEVOLUCAO_REENVIADA,
    TipoNotificacao.CHEFIA_ENVIADA,
}

# Ordem, categoria e explicação de cada tipo na tela de configurações.
# REJEICAO_RESERVA fica de fora: hoje nenhuma ação do sistema cria esse tipo
# (rejeitar uma solicitação gera "Cancelamento de reserva").
TIPOS_CONFIGURAVEIS = [
    (TipoNotificacao.CONFIRMACAO_RESERVA, 'Minhas reservas', 'Quando sua reserva é confirmada.'),
    (TipoNotificacao.CANCELAMENTO_RESERVA, 'Minhas reservas', 'Quando sua reserva é cancelada ou recusada pela administração ou pelo responsável do grupo.'),
    (TipoNotificacao.ALTERACAO_RESERVA, 'Minhas reservas', 'Quando sua reserva é alterada pela administração ou pelo responsável do grupo.'),
    (TipoNotificacao.TERMO_APROVADO, 'Meus termos', 'Quando o termo de responsabilidade da sua reserva é aprovado.'),
    (TipoNotificacao.TERMO_REJEITADO, 'Meus termos', 'Quando o termo de responsabilidade da sua reserva é recusado.'),
    (TipoNotificacao.RETIRADA_APROVADA, 'Meus termos', 'Quando o seu termo de retirada de veículo é aprovado.'),
    (TipoNotificacao.RETIRADA_REJEITADA, 'Meus termos', 'Quando o seu termo de retirada de veículo é recusado.'),
    (TipoNotificacao.DEVOLUCAO_APROVADA, 'Meus termos', 'Quando o seu termo de devolução de veículo é aprovado.'),
    (TipoNotificacao.DEVOLUCAO_REJEITADA, 'Meus termos', 'Quando o seu termo de devolução de veículo é recusado.'),
    (TipoNotificacao.CHEFIA_APROVADA, 'Autorização da chefia (veículos)', 'Quando a Infraestrutura autoriza a sua reserva de veículo depois do documento da chefia.'),
    (TipoNotificacao.CHEFIA_REJEITADA, 'Autorização da chefia (veículos)', 'Quando o documento da chefia é devolvido para correção ou a reserva de veículo é recusada.'),
    (TipoNotificacao.GRUPO_PROXIMO_VENCIMENTO, 'Grupos', 'Quando a vigência de um grupo que você criou vence em até 7 dias.'),
    (TipoNotificacao.TERMO_ENVIADO, 'Análise de termos (administração)', 'Quando um usuário envia um termo de responsabilidade para análise.'),
    (TipoNotificacao.TERMO_REENVIADO, 'Análise de termos (administração)', 'Quando um usuário reenvia um termo de responsabilidade recusado.'),
    (TipoNotificacao.RETIRADA_ENVIADA, 'Análise de termos (administração)', 'Quando um usuário envia um termo de retirada de veículo.'),
    (TipoNotificacao.RETIRADA_REENVIADA, 'Análise de termos (administração)', 'Quando um usuário reenvia um termo de retirada recusado.'),
    (TipoNotificacao.DEVOLUCAO_ENVIADA, 'Análise de termos (administração)', 'Quando um usuário envia um termo de devolução de veículo.'),
    (TipoNotificacao.DEVOLUCAO_REENVIADA, 'Análise de termos (administração)', 'Quando um usuário reenvia um termo de devolução recusado.'),
    (TipoNotificacao.CHEFIA_ENVIADA, 'Análise de termos (administração)', 'Quando um usuário envia ou reenvia o documento da chefia de uma reserva de veículo.'),
]


def tipos_configuraveis(usuario):
    """Tipos que aparecem para o usuário: quem não é admin não vê os que só chegam para administradores."""
    admin = usuario_e_admin(usuario)
    return [
        item for item in TIPOS_CONFIGURAVEIS
        if admin or item[0] not in TIPOS_SOMENTE_ADMIN
    ]


def preferencias_do_usuario(usuario):
    salvas = {
        preferencia.tipo: preferencia
        for preferencia in PreferenciaNotificacao.objects.filter(usuario=usuario)
    }
    preferencias = []
    for tipo, categoria, descricao in tipos_configuraveis(usuario):
        salva = salvas.get(tipo)
        obrigatoria = notificacao_obrigatoria(tipo)
        email_travado = email_obrigatorio(tipo)
        preferencias.append({
            'tipo': tipo.value,
            'rotulo': tipo.label,
            'categoria': categoria,
            'descricao': descricao,
            'obrigatoria': obrigatoria,
            'email_obrigatorio': email_travado,
            'no_sistema': True if obrigatoria else (salva.no_sistema if salva else True),
            # E-mail vem ligado por padrão, igual ao sistema.
            'por_email': True if email_travado else (salva.por_email if salva else True),
        })
    return {
        'envio_email_disponivel': envio_email_disponivel(),
        'preferencias': preferencias,
    }


def salvar_preferencias(usuario, itens):
    permitidos = {tipo.value for tipo, _, _ in tipos_configuraveis(usuario)}
    invalidos = sorted({item['tipo'] for item in itens} - permitidos)
    if invalidos:
        raise ValidationError({'tipo': f'Tipo de notificação não disponível para o seu perfil: {", ".join(invalidos)}.'})

    desligadas = sorted(
        TipoNotificacao(item['tipo']).label for item in itens
        if notificacao_obrigatoria(item['tipo']) and not item['no_sistema']
    )
    if desligadas:
        raise ValidationError({'no_sistema': f'Estas notificações são obrigatórias e não podem ser desligadas: {", ".join(desligadas)}.'})

    emails_desligados = sorted(
        TipoNotificacao(item['tipo']).label for item in itens
        if email_obrigatorio(item['tipo']) and not item['por_email']
    )
    if emails_desligados:
        raise ValidationError({'por_email': f'O e-mail destas notificações é obrigatório e não pode ser desligado: {", ".join(emails_desligados)}.'})

    with transaction.atomic():
        for item in itens:
            PreferenciaNotificacao.objects.update_or_create(
                usuario=usuario,
                tipo=item['tipo'],
                defaults={'no_sistema': item['no_sistema'], 'por_email': item['por_email']},
            )


def recebe_no_sistema(usuario, tipo):
    """
    Diz se a notificação deve ser criada para o usuário.
    As obrigatórias chegam sempre, mesmo que exista uma preferência antiga desligada.
    """
    if notificacao_obrigatoria(tipo) or not usuario_pode_configurar_notificacoes(usuario):
        return True
    return not PreferenciaNotificacao.objects.filter(
        usuario=usuario,
        tipo=tipo,
        no_sistema=False,
    ).exists()


def recebe_por_email(usuario, tipo):
    """
    Diz se a notificação também deve ir por e-mail.
    Os importantes vão sempre; os outros vão a não ser que a pessoa tenha desligado.
    """
    if not envio_email_disponivel() or not getattr(usuario, 'email', ''):
        return False
    if email_obrigatorio(tipo):
        return True
    return not PreferenciaNotificacao.objects.filter(
        usuario=usuario,
        tipo=tipo,
        por_email=False,
    ).exists()
