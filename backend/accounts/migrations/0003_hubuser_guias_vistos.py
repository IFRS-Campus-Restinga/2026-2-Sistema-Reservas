from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_hubuser_papel'),
    ]

    operations = [
        migrations.AddField(
            model_name='hubuser',
            name='guias_vistos',
            field=models.JSONField(blank=True, default=list, verbose_name='Guias vistos'),
        ),
    ]
