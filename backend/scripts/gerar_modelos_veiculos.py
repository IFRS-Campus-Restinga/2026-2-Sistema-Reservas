from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
root=Path(__file__).resolve().parents[1]/'api/documentos/termos'
ref=Document(root/'referencia-veiculos.docx')
for tipo,nome,titulo in [('chefia','solicitacao-chefia-veiculo.docx','SOLICITAÇÃO E AUTORIZAÇÃO DA CHEFIA'),('retirada','termo-retirada-veiculo.docx','TERMO DE RETIRADA'),('devolucao','termo-devolucao-veiculo.docx','TERMO DE DEVOLUÇÃO')]:
 d=Document(); sec=d.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7)
 sec.top_margin=Cm(3.5);sec.bottom_margin=Cm(2);sec.left_margin=Cm(2);sec.right_margin=Cm(2)
 sec.header_distance=Cm(0.8)
 h=sec.header._element
 for p in list(h): h.remove(p)
 for origem in ref.paragraphs[:4]:
  p=sec.header.add_paragraph(origem.text)
  p.alignment=WD_ALIGN_PARAGRAPH.CENTER
  p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0)
  p.paragraph_format.line_spacing=1
  for run in p.runs: run.font.name='Times New Roman';run.font.size=Pt(9)
 style=d.styles['Normal'];style.font.name='Times New Roman';style.font.size=Pt(11);style.paragraph_format.space_after=Pt(7)
 for text in ['CONTROLE DE ATIVIDADE DE VEÍCULOS OFICIAIS','ANEXO VIII',titulo]:
  p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;r=p.add_run(text);r.bold=True
 def linha(rotulo, token): d.add_paragraph(rotulo+': {{'+token+'}}')
 linha('Reserva','id');linha('Solicitante','nome')
 linha('Veículo','veiculo');linha('Placa','placa')
 if tipo=='chefia':
  linha('Setor','setor');linha('Finalidade','finalidade')
  linha('Passageiros','passageiros');linha('Quantidade de ocupantes incluindo motorista','ocupantes');linha('Destino','destino');linha('Roteiro','roteiro');linha('Motorista','motorista')
  t=d.add_table(rows=1, cols=3);t.style='Table Grid'
  for c,txt in zip(t.rows[0].cells,['Previsto','Data','Horário']): c.text=txt
  for vals in [('SAÍDA','{{saida}}','{{hora_saida}}'),('RETORNO','{{retorno}}','{{hora_retorno}}')]:
   for c,txt in zip(t.add_row().cells,vals): c.text=txt
  d.add_paragraph()
  linha('Data da solicitação','solicitada');linha('Chefia imediata','chefia')
  d.add_paragraph('__________________________          __________________________\nAssinatura do solicitante                         Assinatura da chefia imediata')
  d.add_paragraph('Após as assinaturas, envie este documento em PDF pelo sistema. A utilização do veículo depende da autorização da Infraestrutura.')
 elif tipo=='retirada':
  d.add_paragraph('Declaro que recebi o veículo identificado acima para utilização na viagem autorizada nesta reserva.')
  d.add_paragraph('Data da retirada: ____/____/________')
  p=d.add_paragraph('___________________________________\nAssinatura de quem retira o veículo')
  p.paragraph_format.space_before=Pt(44)
 else:
  d.add_paragraph('Registro da devolução do veículo identificado acima.')
  t=d.add_table(rows=1,cols=3);t.style='Table Grid'
  for c,txt in zip(t.rows[0].cells,['Data do retorno','Horário do retorno','Quilometragem final']):c.text=txt
  for c in t.add_row().cells:c.text='____________'
  d.add_paragraph('Quilometragem percorrida: ____________________')
  d.add_paragraph('Combustível na devolução: (  ) Reserva   (  ) ¼   (  ) ½   (  ) ¾   (  ) Cheio')
  d.add_paragraph('Condições do veículo na devolução e ocorrências durante a viagem:\n________________________________________________________________________\n________________________________________________________________________')
  p=d.add_paragraph('___________________________________\nAssinatura de quem devolve o veículo')
  p.paragraph_format.space_before=Pt(44)
 d.save(root/nome)
