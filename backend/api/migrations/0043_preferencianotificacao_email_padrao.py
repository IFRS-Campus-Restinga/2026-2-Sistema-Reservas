from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0042_limpa_timetable_periodos_sobrepostos'),
    ]

    operations = [
        migrations.AlterField(
            model_name='preferencianotificacao',
            name='por_email',
            field=models.BooleanField(default=True, verbose_name='Receber por e-mail'),
        ),
    ]
