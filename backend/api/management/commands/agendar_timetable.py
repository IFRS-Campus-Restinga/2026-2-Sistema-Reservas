import logging
import time

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from api.services.timetable.sincronizacao_service import sincronizar

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Verifica a agenda persistida a cada 30 segundos e recupera horários perdidos.'

    def add_arguments(self, parser):
        parser.add_argument('--uma-vez', action='store_true', help='Verifica uma vez para um scheduler externo.')

    def handle(self, *args, **options):
        while True:
            try:
                close_old_connections()
                execucao = sincronizar(automatica=True)
                if execucao:
                    self.stdout.write(f'Sincronização #{execucao.pk} concluída; {execucao.total_canceladas} cancelamentos.')
            except KeyboardInterrupt:
                return
            except Exception as erro:
                logger.exception('Falha na verificação/sincronização agendada do timetable')
                if options['uma_vez']:
                    raise CommandError(str(erro)) from erro
            if options['uma_vez']:
                return
            try:
                time.sleep(30)
            except KeyboardInterrupt:
                return
