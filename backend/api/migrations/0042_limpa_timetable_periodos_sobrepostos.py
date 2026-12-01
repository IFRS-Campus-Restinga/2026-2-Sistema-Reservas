from django.db import migrations


def remover_periodos_sobrepostos(apps, schema_editor):
    PeriodoLetivo = apps.get_model('api', 'PeriodoLetivo')
    CelulaTimetable = apps.get_model('api', 'CelulaTimetable')
    ReservaArea = apps.get_model('api', 'ReservaArea')
    Recorrencia = apps.get_model('api', 'Recorrencia')

    for periodo_ativo in PeriodoLetivo.objects.filter(ativo=True):
        ids_antigos = list(
            PeriodoLetivo.objects.filter(
                data_inicio__lte=periodo_ativo.data_fim,
                data_fim__gte=periodo_ativo.data_inicio,
            ).exclude(pk=periodo_ativo.pk).values_list('pk', flat=True)
        )
        if not ids_antigos:
            continue

        recorrencias = set(
            ReservaArea.objects.filter(
                celula_timetable__periodo_letivo_id__in=ids_antigos,
                recorrencia__isnull=False,
            ).values_list('recorrencia_id', flat=True)
        )
        ReservaArea.objects.filter(
            celula_timetable__periodo_letivo_id__in=ids_antigos,
        ).delete()
        CelulaTimetable.objects.filter(periodo_letivo_id__in=ids_antigos).delete()

        if recorrencias:
            Recorrencia.objects.filter(id__in=recorrencias, reservas__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0041_merge_timetable_fluxo_veiculos'),
    ]

    operations = [
        migrations.RunPython(remover_periodos_sobrepostos, migrations.RunPython.noop),
    ]
