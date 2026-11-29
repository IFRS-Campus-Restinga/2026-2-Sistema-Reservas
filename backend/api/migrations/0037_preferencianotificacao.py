import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0036_reserva_externa'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='PreferenciaNotificacao',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tipo', models.CharField(choices=[('CONFIRMACAO_RESERVA', 'Confirmação de reserva'), ('CANCELAMENTO_RESERVA', 'Cancelamento de reserva'), ('REJEICAO_RESERVA', 'Rejeição de reserva'), ('TERMO_ENVIADO', 'Termo enviado'), ('TERMO_REENVIADO', 'Termo reenviado'), ('TERMO_APROVADO', 'Termo aprovado'), ('TERMO_REJEITADO', 'Termo rejeitado'), ('RETIRADA_ENVIADA', 'Termo de retirada enviado'), ('RETIRADA_REENVIADA', 'Termo de retirada reenviado'), ('RETIRADA_APROVADA', 'Termo de retirada aprovado'), ('RETIRADA_REJEITADA', 'Termo de retirada rejeitado'), ('DEVOLUCAO_ENVIADA', 'Termo de devolução enviado'), ('DEVOLUCAO_REENVIADA', 'Termo de devolução reenviado'), ('DEVOLUCAO_APROVADA', 'Termo de devolução aprovado'), ('DEVOLUCAO_REJEITADA', 'Termo de devolução rejeitado'), ('GRUPO_PROXIMO_VENCIMENTO', 'Vigência do grupo próxima do vencimento'), ('ALTERACAO_RESERVA', 'Alteração de reserva')], max_length=30, verbose_name='Tipo')),
                ('no_sistema', models.BooleanField(default=True, verbose_name='Receber no sistema')),
                ('por_email', models.BooleanField(default=False, verbose_name='Receber por e-mail')),
                ('atualizada_em', models.DateTimeField(auto_now=True, verbose_name='Atualizada em')),
                ('usuario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='preferencias_notificacao', to=settings.AUTH_USER_MODEL, verbose_name='Usuário')),
            ],
            options={
                'verbose_name': 'Preferência de notificação',
                'verbose_name_plural': 'Preferências de notificação',
                'db_table': 'preferencia_notificacao',
                'constraints': [models.UniqueConstraint(fields=('usuario', 'tipo'), name='preferencia_notificacao_unica_usuario_tipo')],
            },
        ),
    ]
