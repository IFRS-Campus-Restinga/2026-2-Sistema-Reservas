import hashlib
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from xml.sax.saxutils import escape

from rest_framework.exceptions import ValidationError
from django.core.exceptions import ValidationError as ModelValidationError
from django.utils import timezone
from api.models.documento_veiculo_model import DocumentoVeiculo
from api.services.fluxo_veiculo_service import escrita_fluxo_veiculo

MODELOS = {'CHEFIA_VEICULO': 'solicitacao-chefia-veiculo.docx',
           'RETIRADA_VEICULO': 'termo-retirada-veiculo.docx', 'DEVOLUCAO_VEICULO': 'termo-devolucao-veiculo.docx'}


def dados_documento(reserva, tipo):
    r = getattr(reserva, 'reservaveiculo', reserva)
    dados = dict(id=str(r.pk), nome=r.usuario.nome,
                 finalidade=r.finalidade, passageiros=r.passageiros,
                 destino=r.destino, ocupantes=str(r.quantidade_passageiros),
                 veiculo=r.veiculo.nome, placa=r.veiculo.placa,
                 saida=r.data.strftime('%d/%m/%Y'), retorno=r.data_devolucao_prevista.strftime('%d/%m/%Y'),
                 hora_saida=r.horario_inicio.strftime('%H:%M'), hora_retorno=r.horario_fim.strftime('%H:%M'),
                 solicitada=timezone.localtime(r.solicitada_em).strftime('%d/%m/%Y') if r.solicitada_em else '')
    if tipo != 'CHEFIA_VEICULO':
        dados.update(condutor=r.condutor, guia=r.numero_guia)
    return dados


def revisao_documento(dados):
    return hashlib.sha256(json.dumps(dados, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def preencher_modelo(tipo, dados):
    dados = {**dados, 'setor': '', 'roteiro': '', 'motorista': '', 'chefia': ''}
    modelo = Path(__file__).resolve().parents[1] / 'documentos' / 'termos' / MODELOS[tipo]
    saida = BytesIO()
    with ZipFile(modelo) as origem, ZipFile(saida, 'w') as destino:
        for item in origem.infolist():
            conteudo = origem.read(item.filename)
            if item.filename == 'word/document.xml':
                # Os placeholders dos modelos estão em um único run. Substituir só
                # seu texto preserva namespaces, cabeçalho e relações do Word.
                xml = conteudo.decode('utf-8')
                for chave, valor in dados.items():
                    xml = xml.replace('{{' + chave + '}}', escape(valor or '____________________'))
                conteudo = xml.encode('utf-8')
            destino.writestr(item, conteudo)
    return saida.getvalue()


def obter_documento(reserva, tipo):
    from api.models.reserva_veiculo_model import ReservaVeiculo
    with escrita_fluxo_veiculo():
        r = ReservaVeiculo.objects.select_related('usuario', 'veiculo').get(pk=reserva.pk)
        dados = dados_documento(r, tipo)
        revisao = revisao_documento({'dados': dados, 'modelo': hashlib.sha256((Path(__file__).resolve().parents[1] / 'documentos' / 'termos' / MODELOS[tipo]).read_bytes()).hexdigest()})
        doc, _ = DocumentoVeiculo.objects.get_or_create(reserva=r, tipo=tipo, revisao=revisao,
            defaults={'dados': dados, 'conteudo': preencher_modelo(tipo, dados)})
        return doc


def validar_documento(reserva, tipo, identificador):
    try:
        doc = DocumentoVeiculo.objects.get(pk=identificador, reserva_id=reserva.pk, tipo=tipo)
    except (DocumentoVeiculo.DoesNotExist, ValueError, TypeError, ModelValidationError):
        raise ValidationError('Baixe o documento preenchido desta reserva antes de enviar o PDF.')
    if revisao_documento(doc.dados) != revisao_documento(dados_documento(reserva, tipo)):
        raise ValidationError('Os dados da reserva mudaram. Baixe a nova versão e obtenha as assinaturas novamente.')
    return doc
