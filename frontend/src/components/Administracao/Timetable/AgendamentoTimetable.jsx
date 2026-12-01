import { useEffect, useState } from 'react';
import { timetableApi, useTimetableStore } from '../../../store/timetableStore';
import styles from './TimetableAdmin.module.css';

const formatar = valor => valor ? new Date(valor).toLocaleString('pt-BR', {
  timeZone: 'America/Sao_Paulo', dateStyle: 'short', timeStyle: 'short',
}) : '—';

export default function AgendamentoTimetable({ ultimaSincronizacao }) {
  const [agenda, setAgenda] = useState(null);
  const [form, setForm] = useState(null);
  const [salvando, setSalvando] = useState(false);
  const [revisao, setRevisao] = useState(0);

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
        setForm(anterior => anterior ?? { ativo: resposta.data.ativo });
        if (resposta.data.ultima_sincronizacao &&
            new Date(resposta.data.ultima_sincronizacao).getTime() !== new Date(ultimaSincronizacao).getTime()) {
          await useTimetableStore.getState().fetchTimetable();
        }
      } catch (erro) {
        if (!controller.signal.aborted) console.error('Não foi possível consultar o agendamento.', erro);
      } finally {
        consultando = false;
      }
    };
    carregar();
    const timer = setInterval(carregar, 30000);
    return () => { controller.abort(); clearInterval(timer); };
  }, [ultimaSincronizacao, revisao]);

  const salvar = async event => {
    event.preventDefault();
    setSalvando(true);
    try {
      const resposta = await timetableApi.patch('/timetable/agendamento/', { ativo: !form.ativo });
      setAgenda(resposta.data);
      setForm({ ativo: resposta.data.ativo });
      setRevisao(valor => valor + 1);
    } catch (erro) {
      console.error('Não foi possível salvar o agendamento.', erro);
    } finally {
      setSalvando(false);
    }
  };

  return <AgendamentoTimetablePainel agenda={agenda} form={form}
    salvando={salvando} salvar={salvar} />;
}

export function AgendamentoTimetablePainel({ agenda, form, salvando, salvar }) {
  return <section className={styles.agendamento} aria-label="Sincronização automática do timetable">
    <div className={styles.agendaCabecalho}>
      <div className={styles.agendaTitulo}>
        <h2>Sincronização automática</h2>
      </div>
      {agenda && form && (agenda.pode_configurar ? <form onSubmit={salvar} className={styles.agendaForm}>
        <span className={styles.statusFlag} data-ativo={form.ativo}>{form.ativo ? 'Ativado' : 'Desativado'}</span>
        <button type="submit" className={styles.botaoSincronizar} disabled={salvando}>{salvando ? 'Salvando…' : form.ativo ? 'Desativar' : 'Ativar'}</button>
      </form> : <span className={styles.statusFlag} data-ativo={agenda.ativo}>{agenda.ativo ? 'Ativado' : 'Desativado'}</span>)}
    </div>
    {!agenda && <p role="status">Carregando agendamento…</p>}
    {agenda && form && <>
      <div className={styles.agendaInfo}>
        <span>Horário: 06:00 (Brasília)</span>
        <span>Próxima: {formatar(agenda.previsao_proxima ?? agenda.proxima_execucao)}</span>
        {agenda.em_andamento && <span>Sincronização em andamento.</span>}
        {agenda.tentar_apos && <span>Nova tentativa: {formatar(agenda.tentar_apos)}.</span>}
      </div>
    </>}
  </section>;
}
