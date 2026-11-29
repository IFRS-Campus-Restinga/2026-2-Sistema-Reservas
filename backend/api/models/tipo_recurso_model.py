from django.db import models

from accounts.models import Setor
from .base_model import BaseModel
from .categoria_recurso_model import CategoriaRecurso


class TipoRecurso(BaseModel):
    descricao = models.CharField(max_length=50)
    categoria = models.ForeignKey(
        CategoriaRecurso,
        on_delete=models.PROTECT,
        related_name='tipos',
        null=True,
        blank=True,
    )
    setor = models.ForeignKey(
        Setor,
        on_delete=models.PROTECT,
        related_name='tipos_recurso',
        null=True,
        blank=True,
        verbose_name='Setor responsável',
    )

    def __str__(self):
        return self.descricao