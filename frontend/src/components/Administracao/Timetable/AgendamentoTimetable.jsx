import { useEffect, useState } from 'react';
import { timetableApi, useTimetableStore } from '../../../store/timetableStore';
import { mensagemDeErro } from '../../../utils/erros';
import styles from './TimetableAdmin.module.css';

const formatar = valor => valor ? new Date(valor).toLocaleString('pt-BR', {
  timeZone: 'America/Sao_Paulo', dateStyle: 'short', timeStyle: 'short',
}) : '—';

export default function AgendamentoTimetable({ ultimaSincronizacao }) {
  const [agenda, setAgenda] = useState(null);
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    let consultando = false;
    const carregar = async () => {
      if (consultando) return;
      consultando = true;
      try {
        const resposta = await timetableApi.get('/timetable/agendamento/', { signal: controller.signal });
        if (controller.signal.aborted) return;
        setAgenda(resposta.data);
        setErro('');
        if (resposta.data.ultima_sincronizacao &&
            new Date(resposta.data.ultima_sincronizacao).getTime() !== new Date(ultimaSincronizacao).getTime()) {
          await useTimetableStore.getState().fetchTimetable();
        }
      } catch (erro) {
        if (!controller.signal.aborted) setErro(mensagemDeErro(erro, 'Não foi possível consultar o agendamento.'));
      } finally {
        consultando = false;
      }
    };
    carregar();
    const timer = setInterval(carregar, 30000);
    return () => { controller.abort(); clearInterval(timer); };
  }, [ultimaSincronizacao]);

  const salvar = async event => {
    event.preventDefault();
    if (!agenda) return;
    setSalvando(true);
    setErro('');
    try {
      const resposta = await timetableApi.patch('/timetable/agendamento/', { ativo: !agenda.ativo });
      setAgenda(resposta.data);
    } catch (erro) {
      setErro(mensagemDeErro(erro, 'Não foi possível salvar o agendamento.'));
    } finally {
      setSalvando(false);
    }
  };

  return <AgendamentoTimetablePainel agenda={agenda} erro={erro}
    salvando={salvando} salvar={salvar} />;
}

export function AgendamentoTimetablePainel({ agenda, erro, salvando, salvar }) {
  return <section className={styles.agendamento} aria-label="Sincronização automática do timetable">
    <div className={styles.agendaCabecalho}>
      <div className={styles.agendaTitulo}>
        <h2>Sincronização automática</h2>
      </div>
      {agenda && (agenda.pode_configurar ? <form onSubmit={salvar} className={styles.agendaForm}>
        <span className={styles.statusFlag} data-ativo={agenda.ativo}>{agenda.ativo ? 'Ativado' : 'Desativado'}</span>
        <button type="submit" className={styles.botaoSincronizar}
          disabled={salvando || (!agenda.ativo && (!agenda.agendador_operante || !agenda.configuracao_valida))}>
          {salvando ? 'Salvando…' : agenda.ativo ? 'Desativar' : 'Ativar'}
        </button>
      </form> : <span className={styles.statusFlag} data-ativo={agenda.ativo}>{agenda.ativo ? 'Ativado' : 'Desativado'}</span>)}
    </div>
    {!agenda && <p role="status">Carregando agendamento…</p>}
    {agenda && <>
      <div className={styles.agendaInfo}>
        <span>Horário: 06:00 (Brasília)</span>
        <span>Próxima: {formatar(agenda.previsao_proxima ?? agenda.proxima_execucao)}</span>
        {agenda.em_andamento && <span>Sincronização em andamento.</span>}
        {agenda.tentar_apos && <span>Nova tentativa: {formatar(agenda.tentar_apos)}.</span>}
      </div>
      {!agenda.agendador_operante && <p className={styles.agendaAviso} role="alert">
        O processo automático não está em execução. Inicie o comando agendar_timetable no servidor.
      </p>}
      {!agenda.configuracao_valida && <p className={styles.agendaAviso} role="alert">{agenda.erro_configuracao}</p>}
    </>}
    {erro && <p className={styles.agendaAviso} role="alert">{erro}</p>}
  </section>;
}
