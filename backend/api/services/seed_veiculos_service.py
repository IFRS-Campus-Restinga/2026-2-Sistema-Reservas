"""Cenários fictícios do popular_banco. Não autoriza reservas reais nem envia avisos."""
from datetime import timedelta
from io import BytesIO

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject

from api.models import Reserva, ReservaVeiculo, Veiculo, TermoResponsabilidade
from api.services.documento_veiculo_service import obter_documento


CENARIOS = [
    ('Aguardando chefia', 'AGUARDANDO_CHEFIA', []),
    ('Documento em análise', 'PENDENTE', [('CHEFIA_VEICULO', 'PENDENTE')]),
    ('Correção do documento', 'AGUARDANDO_CHEFIA', [('CHEFIA_VEICULO', 'REJEITADO')]),
    ('Reserva recusada', 'REJEITADA', [('CHEFIA_VEICULO', 'REJEITADO')]),
    ('Reserva autorizada', 'CONFIRMADA', [('CHEFIA_VEICULO', 'APROVADO')]),
    ('Retirada em análise', 'CONFIRMADA', [('CHEFIA_VEICULO', 'APROVADO'), ('RETIRADA_VEICULO', 'PENDENTE')]),
    ('Aguardando devolução', 'AGUARDANDO_TERMO_DEVOLUCAO', [('CHEFIA_VEICULO', 'APROVADO'), ('RETIRADA_VEICULO', 'APROVADO')]),
    ('Devolução em análise', 'AGUARDANDO_TERMO_DEVOLUCAO', [('CHEFIA_VEICULO', 'APROVADO'), ('RETIRADA_VEICULO', 'APROVADO'), ('DEVOLUCAO_VEICULO', 'PENDENTE')]),
    ('Viagem concluída', 'CONCLUIDA', [('CHEFIA_VEICULO', 'APROVADO'), ('RETIRADA_VEICULO', 'APROVADO'), ('DEVOLUCAO_VEICULO', 'APROVADO')]),
]


NOMES_VIAGENS = {'Aguardando chefia': 'Reunião de planejamento acadêmico', 'Documento em análise': 'Visita ao laboratório de informática', 'Correção do documento': 'Participação em feira de profissões', 'Reserva recusada': 'Encontro regional de extensão', 'Reserva autorizada': 'Reunião com parceiros de pesquisa', 'Retirada em análise': 'Transporte para atividade de campo', 'Aguardando devolução': 'Visita técnica à biblioteca', 'Devolução em análise': 'Retorno de reunião pedagógica', 'Viagem concluída': 'Participação em seminário de educação'}


def pdf_demonstracao(reserva, tipo):
    writer = PdfWriter()
    page = writer.add_blank_page(width=595, height=842)
    font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')})
    page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(f'BT /F1 12 Tf 40 780 Td (SEM VALIDADE OU ASSINATURA) Tj 0 -25 Td (Reserva {reserva.pk} - {tipo}) Tj ET'.encode('ascii'))
    page[NameObject('/Contents')] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@transaction.atomic
def popular_fluxo_veiculos(usuarios):
    # Veículo exclusivo do seed evita interferir na agenda dos veículos existentes.
    veiculo, _ = Veiculo.objects.get_or_create(placa='DEM1A23', defaults={
        'nome': 'Sedan de Apoio Institucional', 'marca': 'Chevrolet', 'modelo': 'Onix Plus',
        'capacidade': 5, 'combustivel': 'Flex', 'quilometragem': 28500, 'cor': 'Branco',
    })
    agora = timezone.localtime().replace(second=0, microsecond=0)
    criados = 0
    for indice, (nome, estado, etapas) in enumerate(CENARIOS):
        # As viagens operacionais já começaram; os pedidos de autorização são futuros.
        inicio = agora - timedelta(days=indice - 5, minutes=30) if indice >= 5 else agora + timedelta(days=indice + 10)
        fim = inicio + timedelta(hours=2)
        nome_viagem = NOMES_VIAGENS[nome]
        antiga = ReservaVeiculo.objects.filter(nome=f'Demo fluxo: {nome}', usuario=usuarios['servidor']).first()
        if antiga:
            Reserva.objects.filter(pk=antiga.pk).update(nome=nome_viagem, descricao='Deslocamento para atividade institucional.')
            reserva = antiga
            criada = False
        else:
            reserva, criada = ReservaVeiculo.objects.get_or_create(
                nome=nome_viagem, usuario=usuarios['servidor'],
                defaults={'veiculo': veiculo, 'descricao': 'Deslocamento para atividade institucional.',
                    'data': inicio.date(), 'horario_inicio': inicio.time(), 'data_devolucao_prevista': fim.date(),
                    'horario_fim': fim.time(), 'destino': 'Campus Porto Alegre', 'finalidade': nome_viagem,
                    'quantidade_passageiros': 2, 'passageiros': 'Roberto Almeida\nPaulo Rezende',
                    'condutor': 'Roberto Almeida' if indice >= 4 else '', 'fluxo_chefia': True})
        criados += int(criada)
        for tipo, status in etapas:
            documento = obter_documento(reserva, tipo)
            termo = reserva.termos.filter(tipo=tipo, atual=True).first()
            if termo is None:
                termo = TermoResponsabilidade(reserva=reserva, tipo=tipo, status=status,
                    enviado_por=usuarios['servidor'], nome_original=f'{tipo.lower()}.pdf')
                if status != 'PENDENTE':
                    termo.validado_por = usuarios['admin-2']
                    termo.data_validacao = agora
                if status == 'REJEITADO':
                    termo.motivo_rejeicao = 'Atividade reagendada pela coordenação.' if estado == 'REJEITADA' else 'Providenciar a assinatura da chefia antes de reenviar.'
            termo.arquivo_original.save(f'{tipo.lower()}.docx', ContentFile(bytes(documento.conteudo)), save=False)
            termo.arquivo_assinado.save(f'{tipo.lower()}.pdf', ContentFile(pdf_demonstracao(reserva, tipo)), save=False)
            termo.documento_gerado = documento
            termo.save()
        if criada:
            Reserva.objects.filter(pk=reserva.pk).update(status=estado)
    return criados
