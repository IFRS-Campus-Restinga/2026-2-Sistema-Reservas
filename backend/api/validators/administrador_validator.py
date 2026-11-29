from rest_framework.exceptions import ValidationError

from accounts.enumerations import Papel


def validar_alteracao_de_administrador(usuario, administrador):
    if administrador is not None and administrador.master:
        raise ValidationError({'detail': 'O admin master só pode ser alterado pelo arquivo de administradores.'})
    if usuario.papel not in (Papel.SERVIDOR, Papel.ADMIN):
        raise ValidationError({'detail': 'Só servidores podem ser administradores.'})
