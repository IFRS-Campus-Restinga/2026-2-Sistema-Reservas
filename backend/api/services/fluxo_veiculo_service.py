from contextlib import contextmanager
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from accounts.models import AdministradorAutorizado
from api.models.documento_veiculo_model import ControleFluxoVeiculo
from api.permissions.regras_comuns import usuario_e_admin


@contextmanager
def escrita_fluxo_veiculo():
    with transaction.atomic():
        if not ControleFluxoVeiculo.objects.filter(pk=1).update(versao=F('versao') + 1):
            ControleFluxoVeiculo.objects.create(pk=1)
        yield


@contextmanager
def escrita_reserva(pk):
    """Usa o lock global somente quando a reserva é de veículo."""
    from api.models.reserva_veiculo_model import ReservaVeiculo

    contexto = (
        escrita_fluxo_veiculo()
        if ReservaVeiculo.objects.filter(pk=pk).exists()
        else transaction.atomic()
    )
    with contexto:
        yield


def pode_autorizar_veiculo(usuario):
    return usuario_e_admin(usuario) and AdministradorAutorizado.objects.filter(
        Q(master=True) | Q(setor__nome__iexact='Infraestrutura'), email__iexact=usuario.email,
    ).exists()


def exigir_infra(usuario):
    if not pode_autorizar_veiculo(usuario):
        raise PermissionDenied('Somente administradores de Infraestrutura ou master podem analisar veículos.')


def exigir_acesso_documento(usuario, reserva):
    if reserva.usuario_id != usuario.pk:
        exigir_infra(usuario)


def liberacao_ocorrencia(reserva):
    from api.models.reserva_veiculo_model import ReservaVeiculo
    from api.services.reserva_veiculo_service import instante
    if not reserva.recorrencia_id:
        return None
    anterior = ReservaVeiculo.objects.filter(recorrencia_id=reserva.recorrencia_id).filter(
        Q(data__lt=reserva.data) | Q(data=reserva.data, horario_inicio__lt=reserva.horario_inicio)
        | Q(data=reserva.data, horario_inicio=reserva.horario_inicio, pk__lt=reserva.pk)
    ).order_by('-data', '-horario_inicio', '-pk').first()
    return instante(anterior.data_devolucao_prevista, anterior.horario_fim) if anterior else None


def validar_liberacao(reserva):
    liberada_em = liberacao_ocorrencia(reserva)
    if liberada_em and timezone.now() < liberada_em:
        raise ValidationError('O fluxo desta ocorrência será liberado após o retorno previsto da ocorrência anterior.')
