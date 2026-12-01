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


def _dados_e_revisao(reserva, tipo):
    dados = dados_documento(reserva, tipo)
    modelo = Path(__file__).resolve().parents[1] / 'documentos' / 'termos' / MODELOS[tipo]
    revisao = revisao_documento({
        'dados': dados,
        'modelo': hashlib.sha256(modelo.read_bytes()).hexdigest(),
    })
    return dados, revisao


def buscar_documento_atual(reserva, tipo):
    """Consulta a revisão já gerada sem criar documento nem adquirir lock."""
    dados, revisao = _dados_e_revisao(reserva, tipo)
    documento = DocumentoVeiculo.objects.filter(
        reserva_id=reserva.pk, tipo=tipo, revisao=revisao,
    ).first()
    return documento, dados


def _texto_word(valor):
    texto = '' if valor is None else str(valor)
    texto = texto.replace('\r\n', '\n').replace('\r', '\n')
    texto = ''.join(
        caractere for caractere in texto
        if ord(caractere) in (0x09, 0x0A, 0x0D)
        or 0x20 <= ord(caractere) <= 0xD7FF
        or 0xE000 <= ord(caractere) <= 0xFFFD
        or 0x10000 <= ord(caractere) <= 0x10FFFF
    )
    if not texto:
        texto = '____________________'
    return '</w:t><w:br/><w:t xml:space="preserve">'.join(
        escape(linha) for linha in texto.split('\n')
    )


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
                    xml = xml.replace('{{' + chave + '}}', _texto_word(valor))
                conteudo = xml.encode('utf-8')
            destino.writestr(item, conteudo)
    return saida.getvalue()


def obter_documento(reserva, tipo):
    from api.models.reserva_veiculo_model import ReservaVeiculo
    with escrita_fluxo_veiculo():
        r = ReservaVeiculo.objects.select_related('usuario', 'veiculo').get(pk=reserva.pk)
        dados, revisao = _dados_e_revisao(r, tipo)
        doc, _ = DocumentoVeiculo.objects.get_or_create(reserva=r, tipo=tipo, revisao=revisao,
            defaults={'dados': dados, 'conteudo': preencher_modelo(tipo, dados)})
        return doc


def validar_documento(reserva, tipo, identificador):
    if identificador:
        try:
            doc = DocumentoVeiculo.objects.get(pk=identificador, reserva_id=reserva.pk, tipo=tipo)
        except (DocumentoVeiculo.DoesNotExist, ValueError, TypeError, ModelValidationError):
            raise ValidationError('Baixe o documento preenchido desta reserva antes de enviar o PDF.')
    else:
        doc, _ = buscar_documento_atual(reserva, tipo)
    if doc is None:
        raise ValidationError('Baixe o documento preenchido desta reserva antes de enviar o PDF.')
    if revisao_documento(doc.dados) != revisao_documento(dados_documento(reserva, tipo)):
        raise ValidationError('Os dados da reserva mudaram. Baixe a nova versão e obtenha as assinaturas novamente.')
    return doc
