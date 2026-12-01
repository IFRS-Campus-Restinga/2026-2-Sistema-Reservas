from django.db import migrations


class Migration(migrations.Migration):
    """Reúne os ramos que já existiam sem editar migrations aplicadas."""

    dependencies = [
        ('api', '0038_merge_20261130_2306'),
        ('api', '0038_agendamento_timetable'),
        ('api', '0040_campos_manuais_exclusivos_documento'),
    ]

    operations = []
