from django.core.management.base import BaseCommand, CommandError
from api.services.timetable.sincronizacao_service import sincronizar


class Command(BaseCommand):
    help = 'Sincroniza o timetable, priorizando a grade oficial e cancelando conflitos.'

    def handle(self, *args, **options):
        try:
            execucao = sincronizar()
        except Exception as erro:
            raise CommandError(str(erro)) from erro
        self.stdout.write(self.style.SUCCESS(
            f'Sincronização #{execucao.pk}: {execucao.total_aulas} aulas, '
            f'{execucao.total_reservas} reservas, {execucao.total_canceladas} cancelamentos.'
        ))
