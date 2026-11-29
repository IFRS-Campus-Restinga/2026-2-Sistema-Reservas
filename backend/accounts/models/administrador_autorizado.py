from django.db import models


class AdministradorAutorizado(models.Model):
    email = models.EmailField(unique=True, verbose_name="Email")
    setor = models.ForeignKey(
        'Setor',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='administradores',
        verbose_name="Setor",
    )
    master = models.BooleanField(default=False, verbose_name="Master")
    criado_em = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")

    class Meta:
        db_table = 'administrador_autorizado'
        verbose_name = 'Administrador autorizado'
        verbose_name_plural = 'Administradores autorizados'
        ordering = ['email']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(master=False) | models.Q(setor__isnull=True),
                name='administrador_master_sem_setor',
                violation_error_message='O admin master não pode ter setor.',
            ),
        ]

    def __str__(self):
        return self.email
