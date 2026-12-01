from api.permissions.regras_comuns import SomenteAdminMaster


class PodeConfigurarTimetable(SomenteAdminMaster):
    message = 'Apenas administradores master podem configurar ou executar a sincronização do timetable.'
