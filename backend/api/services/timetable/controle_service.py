from contextlib import contextmanager
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from api.models.timetable.sincronizacao_model import ConfiguracaoTimetable

FUSO = ZoneInfo('America/Sao_Paulo')
HORARIO_SINCRONIZACAO = time(6, 0)


@contextmanager
def escrita_reservas_area():
    """UPDATE antes de qualquer leitura: mutex transacional também no SQLite.

    Todos os caminhos HTTP que criam/editam reservas de área e o importador
    adquirem este mesmo mutex. O banco libera o lock no commit/rollback.
    """
    with transaction.atomic():
        atualizadas = ConfiguracaoTimetable.objects.filter(pk=1).update(versao=F('versao') + 1)
        if not atualizadas:
            raise RuntimeError('Execute as migrations do timetable antes de iniciar o servidor.')
        yield ConfiguracaoTimetable.objects.get(pk=1)


def horario_do_dia(agora=None):
    """Retorna a ocorrência das 06:00 de Brasília para a data atual."""
    agora = (agora or timezone.now()).astimezone(FUSO)
    return datetime.combine(agora.date(), HORARIO_SINCRONIZACAO, tzinfo=FUSO)


def proximo_horario(agora=None):
    """Retorna a próxima ocorrência diária das 06:00 de Brasília."""
    agora = (agora or timezone.now()).astimezone(FUSO)
    proximo = horario_do_dia(agora)
    if proximo <= agora:
        proximo += timedelta(days=1)
    return proximo
