from dataclasses import dataclass
from datetime import date

from django.conf import settings
from django.utils import timezone


class ConfiguracaoTimetableInvalida(ValueError):
    pass


@dataclass(frozen=True)
class ConfiguracaoGrade:
    grade_id: str
    periodo_nome: str
    data_inicio: date
    data_fim: date


def obter_configuracao_grade(exigir_periodo_vigente=True):
    grade_id = str(getattr(settings, 'EDUPAGE_TIMETABLE_ID', '') or '').strip()
    periodo_nome = str(getattr(settings, 'TIMETABLE_PERIODO_NOME', '') or '').strip()
    data_inicio = getattr(settings, 'TIMETABLE_PERIODO_INICIO', None)
    data_fim = getattr(settings, 'TIMETABLE_PERIODO_FIM', None)

    if not grade_id or not grade_id.isdigit() or not periodo_nome or not data_inicio or not data_fim:
        raise ConfiguracaoTimetableInvalida(
            'Configure um ID numérico de grade e o nome, início e fim do período letivo antes de sincronizar.'
        )
    if data_fim < data_inicio:
        raise ConfiguracaoTimetableInvalida('O fim do período letivo não pode ser anterior ao início.')

    hoje = timezone.localdate()
    if exigir_periodo_vigente and not data_inicio <= hoje <= data_fim:
        raise ConfiguracaoTimetableInvalida(
            f'O período letivo configurado ({data_inicio:%d/%m/%Y} a {data_fim:%d/%m/%Y}) não está vigente.'
        )

    return ConfiguracaoGrade(grade_id, periodo_nome, data_inicio, data_fim)
