import { useEffect, useRef, useState } from 'react';
import { CheckCircle, Download, Eye, FileText, FileWarning, LoaderCircle, Upload, XCircle } from 'lucide-react';
import { analisarTermo, analisarTermoOperacional, buscarTermo, buscarTermoOperacional, enviarTermo, enviarTermoOperacional } from '../../services/termos';
import AlertBanner from '../AlertBanner/AlertBanner';
import { mensagemDeErro } from '../../utils/erros';
import styles from './TermoReserva.module.css';

const SITUACOES = { PENDENTE: 'Aguardando análise', APROVADO: 'Aprovado', REJEITADO: 'Rejeitado' };
const formatarData = (data) => new Date(data).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

function ArquivoAssinado({ termo }) {
  return (
    <span className={styles.arquivo}>
      <a className={styles.link} href={`${termo.url_arquivo}?visualizar=true`} target="_blank" rel="noopener noreferrer"
        aria-label={`Visualizar ${termo.nome_original} em nova aba`}>
        <Eye size={13} />Visualizar
      </a>
      <a className={styles.link} href={termo.url_arquivo}><Download size={13} />{termo.nome_original}</a>
    </span>
  );
}

function HistoricoTermos({ termos }) {
  if (!termos.length) return null;

  return (
    <details className={styles.historico}>
      <summary>Histórico de envios ({termos.length})</summary>
      {termos.map((termo) => (
        <div className={styles.envioAnterior} key={termo.id}>
          <strong>{SITUACOES[termo.status]} · Substituído</strong>
          <ArquivoAssinado termo={termo} />
          <span>Enviado em {formatarData(termo.data_envio)}</span>
          {termo.motivo_rejeicao && <p className={styles.motivo}>Motivo: {termo.motivo_rejeicao}</p>}
          <a className={styles.link} href={termo.url_modelo}>Modelo deste envio</a>
        </div>
      ))}
    </details>
  );
}

export default function TermoReserva({
  reservaId, administrativo = false, somenteResumo = false,
  rejeitarInicialmente = false, aoAtualizar, aoProcessar,
  tipoDocumento = 'responsabilidade', statusReserva,
  ocultarIndisponivel = false,
}) {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');
  const [aviso, setAviso] = useState('');
  const [ocupado, setOcupado] = useState(false);
  const [rejeitando, setRejeitando] = useState(rejeitarInicialmente);
  const [motivo, setMotivo] = useState('');
  const [recusarReserva, setRecusarReserva] = useState(false);
  const [condutor, setCondutor] = useState('');
  const [guia, setGuia] = useState('');
  const [tentativa, setTentativa] = useState(0);
  const arquivoRef = useRef(null);
  const motivoRef = useRef(null);

  useEffect(() => {
    let ativo = true;
    const buscar = tipoDocumento === 'responsabilidade'
      ? buscarTermo(reservaId)
      : buscarTermoOperacional(reservaId, tipoDocumento);
    buscar.then((resultado) => {
      if (ativo) setDados(resultado);
    }).catch((falha) => {
      if (ativo) setErro(mensagemDeErro(falha, 'Não foi possível carregar o termo.'));
    });
    return () => { ativo = false; };
  }, [reservaId, tentativa, tipoDocumento, statusReserva]);

  useEffect(() => {
    if (rejeitando && dados?.pode_analisar) motivoRef.current?.focus();
  }, [rejeitando, dados?.pode_analisar]);

  useEffect(() => {
    if (!dados?.liberada_em || new Date(dados.liberada_em) <= new Date()) return;
    const timer = setInterval(() => {
      if (new Date(dados.liberada_em) <= new Date()) {
        setTentativa(valor => valor + 1);
        clearInterval(timer);
      }
    }, 30000);
    return () => clearInterval(timer);
  }, [dados?.liberada_em]);

  async function executar(operacao, mensagem) {
    setOcupado(true);
    aoProcessar?.(true);
    setErro('');
    setAviso('');
    try {
      const resultado = await operacao();
      setDados(resultado);
      setMotivo('');
      setRejeitando(false);
      setAviso(mensagem);
      aoAtualizar?.(resultado);
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível salvar o termo. Tente novamente.'));
      setTentativa((valor) => valor + 1);
    } finally {
      setOcupado(false);
      aoProcessar?.(false);
    }
  }

  function recarregarTermo() {
    setErro('');
    setTentativa((valor) => valor + 1);
  }

  function selecionarArquivo(evento) {
    const arquivo = evento.target.files?.[0];
    evento.target.value = '';
    if (!arquivo) return;
    setAviso('');
    if (!arquivo.name.toLowerCase().endsWith('.pdf') || !arquivo.size || arquivo.size > dados.limite_bytes) {
      setErro(`Envie um PDF não vazio de até ${dados.limite_bytes / 1024 / 1024} MB.`);
      return;
    }
    const enviar = tipoDocumento === 'responsabilidade'
      ? () => enviarTermo(reservaId, arquivo)
      : () => enviarTermoOperacional(reservaId, tipoDocumento, arquivo, dados.documento_id);
    executar(enviar, 'Termo enviado. Aguarde a análise de um administrador.');
  }

  function rejeitar(evento) {
    evento.preventDefault();
    if (!motivo.trim() || ocupado) return;
    const analisar = tipoDocumento === 'responsabilidade'
      ? () => analisarTermo(reservaId, dados.atual.id, 'REJEITADO', motivo.trim())
      : () => analisarTermoOperacional(reservaId, tipoDocumento, dados.atual.id, recusarReserva ? 'RECUSAR' : 'REJEITADO', motivo.trim());
    executar(analisar,
      recusarReserva ? 'Reserva recusada.' : 'Documento devolvido para correção. O responsável poderá reenviar.');
  }

  let conteudo;
  if (!dados) {
    conteudo = erro ? null : <p className={styles.carregando} role="status"><LoaderCircle size={14} className={styles.girando} />Carregando termo…</p>;
  } else {
    if (ocultarIndisponivel && tipoDocumento !== 'responsabilidade' && !dados.atual && !dados.pode_enviar) {
      return null;
    }
    const atual = dados.atual;
    let situacao = 'Aguardando envio do termo assinado.';
    let estado = 'NAO_ENVIADO';
    let IconeSituacao = FileWarning;
    if (atual) {
      estado = atual.status;
      situacao = 'Termo enviado. Aguardando análise do administrador.';
      if (atual.status === 'APROVADO') {
        situacao = 'Termo validado pelo administrador.';
        IconeSituacao = CheckCircle;
      } else if (atual.status === 'REJEITADO') {
        situacao = dados.status_reserva === 'REJEITADA'
          ? 'Reserva recusada pela administração. Consulte o motivo abaixo.'
          : 'Documento devolvido para correção.';
        IconeSituacao = XCircle;
      }
    }

    let nomeModelo = 'Termo de responsabilidade — recursos.docx';
    let tituloDocumento = 'Termo deste recurso';
    if (tipoDocumento === 'chefia') {
      nomeModelo = 'Solicitação de veículo e autorização da chefia';
      tituloDocumento = 'Solicitação de veículo';
    }
    if (tipoDocumento === 'retirada') {
      nomeModelo = 'Termo de retirada de veículo';
      tituloDocumento = 'Termo de retirada';
    }
    if (tipoDocumento === 'devolucao') {
      nomeModelo = 'Termo de devolução de veículo';
      tituloDocumento = 'Termo de devolução';
    }

    const resumo = (
      <div className={styles.alerta} data-status={estado}>
        <IconeSituacao size={14} />
        <div><strong>{tipoDocumento === 'chefia' ? 'Autorização da chefia → análise da Infraestrutura' : tituloDocumento}</strong><p>{situacao}</p></div>
      </div>
    );

    let documento;
    if (atual) {
      let tituloEnvio = 'Arquivo assinado enviado';
      let IconeDocumento = CheckCircle;
      if (atual.status === 'APROVADO') tituloEnvio = 'Termo validado';
      if (atual.status === 'REJEITADO') {
        tituloEnvio = 'Termo rejeitado';
        IconeDocumento = XCircle;
      }
      documento = (
        <div className={styles.documento} data-administrativo={administrativo} data-status={atual.status}>
          {administrativo && <strong className={styles.tituloEnvio}><IconeDocumento size={12} />{tituloEnvio}</strong>}
          <ArquivoAssinado termo={atual} />
          <span>Enviado em {formatarData(atual.data_envio)} por {atual.enviado_por}</span>
          {atual.data_validacao && <span>Analisado em {formatarData(atual.data_validacao)} por {atual.validado_por}</span>}
          {atual.motivo_rejeicao && <p className={styles.motivo}><strong>Motivo da rejeição:</strong> {atual.motivo_rejeicao}</p>}
          {tipoDocumento !== 'responsabilidade' && <a className={styles.link} href={atual.url_modelo}>Documento original deste envio (.docx)</a>}
        </div>
      );
    } else if (administrativo) {
      documento = <div className={styles.semArquivo}><FileWarning size={14} /><p>Arquivo assinado ainda não enviado pelo usuário.</p></div>;
    }

    let textoEnvio = 'Enviar termo assinado';
    let IconeEnvio = Upload;
    if (atual) textoEnvio = 'Reenviar termo assinado';
    if (ocupado) {
      textoEnvio = 'Enviando termo…';
      IconeEnvio = LoaderCircle;
    }

    let acoesAnalise;
    if (administrativo && dados.pode_analisar) {
      acoesAnalise = (
        <div className={`${styles.acoes} ${styles.acoesDocumento}`}>
          {tipoDocumento === 'chefia' && <>
            <label>Condutor responsável<input maxLength={150} value={condutor} onChange={event => setCondutor(event.target.value)} disabled={ocupado} /></label>
            <label>Número da guia<input maxLength={50} value={guia} onChange={event => setGuia(event.target.value)} disabled={ocupado} /></label>
            <button type="button" disabled={ocupado} onClick={() => { setRecusarReserva(true); setRejeitando(true); }}>Recusar reserva</button>
          </>}
          <button type="button" className={styles.rejeitar} disabled={ocupado} onClick={() => { setRecusarReserva(false); setRejeitando(true); }}>
            <XCircle size={13} />{tipoDocumento === 'chefia' ? 'Solicitar correção' : 'Rejeitar termo'}
          </button>
          <button type="button" className={styles.aprovar} disabled={ocupado}
            onClick={() => executar(() => {
              if (tipoDocumento === 'responsabilidade') {
                return analisarTermo(reservaId, atual.id, 'APROVADO', '');
              }
              return analisarTermoOperacional(reservaId, tipoDocumento, atual.id, 'APROVADO', '', tipoDocumento === 'chefia' ? { condutor, numero_guia: guia } : {});
            }, 'Termo aprovado pelo administrador.')}>
            <CheckCircle size={13} />{tipoDocumento === 'chefia' ? 'Autorizar reserva' : 'Validar termo'}
          </button>
        </div>
      );
      if (rejeitando) {
        acoesAnalise = (
          <form className={styles.analise} onSubmit={rejeitar}>
            <label htmlFor={`motivo-termo-${reservaId}`}>{recusarReserva ? 'Motivo da recusa' : 'Motivo da correção'} <span>(obrigatório)</span></label>
            <textarea ref={motivoRef} id={`motivo-termo-${reservaId}`} maxLength={1000} required
              value={motivo} disabled={ocupado} aria-describedby={`orientacao-termo-${reservaId}`}
              placeholder={recusarReserva ? 'Explique por que a viagem não foi autorizada.' : 'Descreva o que precisa ser corrigido no documento.'}
              onChange={(evento) => setMotivo(evento.target.value)} />
            <small id={`orientacao-termo-${reservaId}`}>{recusarReserva ? 'A reserva será encerrada como rejeitada.' : 'O responsável poderá consultar este motivo e reenviar o documento.'}</small>
            <div className={styles.acoes}>
              <button type="button" disabled={ocupado} onClick={() => setRejeitando(false)}>Voltar</button>
              <button type="submit" className={styles.rejeitar} disabled={ocupado || !motivo.trim()}><XCircle size={13} />{recusarReserva ? 'Confirmar recusa da reserva' : 'Devolver para correção'}</button>
            </div>
          </form>
        );
      }
    }

    if (somenteResumo) {
      conteudo = resumo;
    } else if (administrativo) {
      conteudo = <>
        {tipoDocumento === 'chefia' && dados.dados_reserva && <dl className={styles.dadosReserva}>
          {[['nome', 'Solicitante'], ['veiculo', 'Veículo'], ['placa', 'Placa'], ['destino', 'Destino'], ['finalidade', 'Finalidade'], ['saida', 'Saída prevista'], ['hora_saida', 'Horário de saída'], ['retorno', 'Retorno previsto'], ['hora_retorno', 'Horário de retorno'], ['ocupantes', 'Quantidade de ocupantes']].map(([campo, rotulo]) => <div key={campo}><dt>{rotulo}</dt><dd>{dados.dados_reserva[campo] || 'Não informado'}</dd></div>)}
        </dl>}
        {tipoDocumento === 'chefia' && dados.dados_reserva?.passageiros && <details className={styles.historico}>
          <summary>Passageiros ({dados.dados_reserva.passageiros.split('\n').filter(Boolean).length})</summary>
          <ul>{dados.dados_reserva.passageiros.split('\n').filter(Boolean).map((passageiro, indice) => <li key={indice}>{passageiro}</li>)}</ul>
        </details>}
        <div className={styles.modelo}>
          <span className={styles.iconeModelo}><FileText size={14} /></span>
          <div><span>Modelo original</span><strong>{nomeModelo}</strong></div>
        </div>
        {(tipoDocumento === 'responsabilidade' ? atual?.status !== 'APROVADO' : dados.documento_id) && (
          <a className={styles.link} href={dados.url_modelo}><Download size={13} />{tipoDocumento === 'responsabilidade' ? 'Baixar modelo em branco' : tipoDocumento === 'chefia' ? 'Baixar solicitação (.docx)' : tipoDocumento === 'retirada' ? 'Baixar termo de retirada (.docx)' : 'Baixar termo de devolução (.docx)'}</a>
        )}
        {documento}
        {acoesAnalise}
        <HistoricoTermos termos={dados.historico} />
      </>;
    } else {
      conteudo = <>
        {resumo}
        <div className={styles.arquivos}>
          <strong>{tituloDocumento}</strong>
          {dados.pode_enviar && (
            <a className={styles.link} href={dados.url_modelo}><Download size={13} />{tipoDocumento === 'responsabilidade' ? 'Baixar termo em branco' : tipoDocumento === 'chefia' ? 'Baixar solicitação (.docx)' : tipoDocumento === 'retirada' ? 'Baixar termo de retirada (.docx)' : 'Baixar termo de devolução (.docx)'}</a>
          )}
          {documento}
          {dados.pode_enviar && <>
            <p>{tipoDocumento === 'chefia' ? 'Complete o Word, assine, obtenha a assinatura da chefia e envie o PDF para autorização da Infraestrutura. Se mudar dados da viagem, atualize a reserva e baixe um novo Word.' : tipoDocumento === 'responsabilidade' ? 'Baixe o Word, preencha os dados e assine. Depois, envie o documento em PDF.' : 'Baixe o Word, confira os dados previstos e preencha somente os dados realizados que conhecer. Assine e envie em PDF.'}</p>
            <input ref={arquivoRef} type="file" accept=".pdf,application/pdf" hidden onChange={selecionarArquivo} />
            <button className={`${styles.link} ${styles.enviar}`} type="button" disabled={ocupado} onClick={() => arquivoRef.current?.click()}>
              <IconeEnvio size={13} />{textoEnvio}
            </button>
            <small>PDF sem senha, até {dados.limite_bytes / 1024 / 1024} MB.</small>
          </>}
          {!dados.pode_enviar && !atual && <small>{dados.liberada_em ? `O fluxo é liberado após o retorno previsto da ocorrência anterior: ${formatarData(dados.liberada_em)}. Pendências anteriores continuam acessíveis.` : 'O envio está indisponível para a situação desta reserva.'}</small>}
        </div>
        <HistoricoTermos termos={dados.historico} />
      </>;
    }
  }

  return (
    <section className={styles.termo} aria-label={tipoDocumento === 'responsabilidade' ? 'Termo de responsabilidade' : `Termo de ${tipoDocumento}`} aria-busy={ocupado}>
      {conteudo}
      {ocupado && administrativo && <p role="status" className={styles.carregando}><LoaderCircle size={14} className={styles.girando} />Salvando análise…</p>}
      <AlertBanner
        tipo="erro"
        mensagem={erro}
        aoFechar={dados ? () => setErro('') : undefined}
        acao={dados ? undefined : { rotulo: 'Tentar novamente', aoClicar: recarregarTermo }}
      />
      <AlertBanner mensagem={aviso} aoFechar={() => setAviso('')} />
    </section>
  );
}
