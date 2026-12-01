import SelectRemoto from '../SelectRemoto/SelectRemoto';
import useListaPaginada from '../../hooks/useListaPaginada';
import useDisponibilidadeReserva, { intervaloDisponivel } from '../../hooks/useDisponibilidadeReserva';
/* eslint-disable react-hooks/set-state-in-effect */
import { useEffect, useRef, useState } from 'react';
import { CheckCircle2 } from 'lucide-react';

import Modal from '../Administracao/Modal/Modal';
import Botao from '../Botao/Botao';
import CalendarioReserva from '../CalendarioReserva/CalendarioReserva';
import CamposRecorrencia from '../CamposRecorrencia/CamposRecorrencia';
import { criarReservaRecursoGeral, atualizarReservaRecursoGeral, consultarDisponibilidadeRecursoGeral } from '../../services/reservasRecursosGerais';
import { TIPO_PRAZO_LABEL } from '../../utils/tipoPrazo';
import {
  TIPO_RECORRENCIA,
  conflitosRecorrencia,
  datasConflitantesRecorrencia,
  gerarDatasRecorrencia,
  montarRecorrencia,
  validarRecorrencia,
} from '../../utils/recorrencia';
import AlertBanner from '../AlertBanner/AlertBanner';
import { mensagemDeErro } from '../../utils/erros';
import BotaoGuia from '../Guia/BotaoGuia';
import { useGuiaAutomatico } from '../../hooks/useGuiaAutomatico';
import { GUIA } from '../../config/guias';
import styles from './ReservaRecursoGeralModal.module.css';

const HORARIOS = Array.from({ length: 29 }, (_, indice) => {
  const total = 7 * 60 + indice * 30;
  const horas = String(Math.floor(total / 60)).padStart(2, '0');
  const minutos = String(total % 60).padStart(2, '0');

  return `${horas}:${minutos}`;
});

function ReservaRecursoGeralModal({
  aberto,
  tipo,
  recursoInicial,
  reservaEdicao,
  aoFechar,
  aoReservar,
}) {
  const controleModal = useRef(null);
  // Abre o guia sozinho só em reserva nova; na edição o usuário já conhece o formulário.
  useGuiaAutomatico(GUIA.RESERVA_RECURSO_GERAL, aberto && !reservaEdicao);
  const [tipoId, setTipoId] = useState('');
  const [recursoId, setRecursoId] = useState('');
  const [titulo, setTitulo] = useState('');
  const [descricao, setDescricao] = useState('');
  const [data, setData] = useState('');
  const [mes, setMes] = useState(
    new Date(new Date().getFullYear(), new Date().getMonth(), 1)
  );
  const [horarioInicio, setHorarioInicio] = useState('08:00');
  const [horarioFim, setHorarioFim] = useState('10:00');
  const [quantidade, setQuantidade] = useState(1);
  const [dataDevolucao, setDataDevolucao] = useState('');
  const [recorrente, setRecorrente] = useState(false);
  const [tipoRecorrencia, setTipoRecorrencia] = useState(TIPO_RECORRENCIA.SEMANAL);
  const [dataFimRecorrencia, setDataFimRecorrencia] = useState('');
  const [falhaRecorrencia, setFalhaRecorrencia] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState('');
  const [disponiveisPeriodo, setDisponiveisPeriodo] = useState(null);
  const [verificando, setVerificando] = useState(false);

  useEffect(() => {
    if (!aberto) return;

    const tipoInicialId =
      tipo?.id ||
      recursoInicial?.tipo_recurso ||
      reservaEdicao?.tipo_detalhe?.id ||
      reservaEdicao?.recurso_detalhe?.tipo_recurso ||
      '';
    const recursoInicialId =
      recursoInicial?.id ||
      reservaEdicao?.recurso_detalhe?.id ||
      reservaEdicao?.recurso_geral ||
      '';

    setTipoId(String(tipoInicialId));
    setRecursoId(String(recursoInicialId));
    setTitulo(reservaEdicao?.nome || '');
    setDescricao(reservaEdicao?.descricao || '');
    setData(reservaEdicao?.data || '');
    setMes(
      reservaEdicao?.data
        ? new Date(`${reservaEdicao.data}T12:00:00`)
        : new Date(new Date().getFullYear(), new Date().getMonth(), 1)
    );
    setHorarioInicio(reservaEdicao?.horario_inicio?.slice(0, 5) || '08:00');
    setHorarioFim(reservaEdicao?.horario_fim?.slice(0, 5) || '10:00');
    setQuantidade(reservaEdicao?.quantidades || 1);
    setDataDevolucao(reservaEdicao?.data_devolucao_prevista || '');
    reiniciarRecorrencia();
    setDisponiveisPeriodo(null);
    setErro('');
  }, [aberto, tipo, recursoInicial, reservaEdicao]);

  const consultaTipo = useListaPaginada('/api/tipos-recurso/', { id: tipoId }, aberto && Boolean(tipoId));
  const tipoSelecionado = consultaTipo.itens[0];
  const consultaRecurso = useListaPaginada('/api/recursos-gerais/', { id: recursoId }, aberto && Boolean(recursoId));
  const recurso = consultaRecurso.itens[0];
  const disponibilidade = useDisponibilidadeReserva({
    tipo: 'RECURSO_GERAL', recurso: recursoId, mes, quantidade,
    excluirReserva: reservaEdicao?.id,
  }, aberto && Boolean(recursoId));
  const horariosDoDia = disponibilidade.horarios[data] || [];
  const horariosInicioDisponiveis = HORARIOS.filter((horario) => horariosDoDia.includes(horario));
  const horariosFimDisponiveis = HORARIOS.filter(
    (horario) => horario > horarioInicio && intervaloDisponivel(horariosDoDia, horarioInicio, horario)
  );

  function selecionarDataDisponivel(novaData) {
    setData(novaData);
    const primeiro = disponibilidade.horarios[novaData]?.[0] || '';
    setHorarioInicio(primeiro);
    const indice = HORARIOS.indexOf(primeiro);
    setHorarioFim(indice >= 0 ? HORARIOS[Math.min(indice + 2, HORARIOS.length - 1)] : '');
  }

  const prazoLongo = recurso?.tipo_prazo === 'LONGO_PRAZO';
  const devolucaoEscolhida = prazoLongo ? dataDevolucao : data;
  const periodoValido = Boolean(
    aberto && recurso && data && devolucaoEscolhida &&
    devolucaoEscolhida >= data &&
    (devolucaoEscolhida > data || horarioFim > horarioInicio)
  );

  useEffect(() => {
    if (!periodoValido) {
      setDisponiveisPeriodo(null);
      setVerificando(false);
      return;
    }

    let ativo = true;
    setVerificando(true);
    setDisponiveisPeriodo(null);

    consultarDisponibilidadeRecursoGeral({
      recurso_geral: recurso.id,
      data,
      horario_inicio: horarioInicio,
      horario_fim: horarioFim,
      data_devolucao_prevista: devolucaoEscolhida,
      ...(reservaEdicao ? { excluir_reserva: reservaEdicao.id } : {}),
    })
      .then((resultado) => {
        if (ativo) setDisponiveisPeriodo(resultado.disponiveis);
      })
      .catch((falha) => {
        if (ativo) {
          setErro(mensagemDeErro(falha, 'Não foi possível consultar a disponibilidade.'));
        }
      })
      .finally(() => {
        if (ativo) setVerificando(false);
      });

    return () => {
      ativo = false;
    };
  }, [
    periodoValido,
    recurso?.id,
    data,
    horarioInicio,
    horarioFim,
    devolucaoEscolhida,
    reservaEdicao,
  ]);

  const limite = recurso
    ? (disponiveisPeriodo ?? Number(recurso.quantidade_total))
    : 0;

  const recorrenciaAtiva = recorrente && !reservaEdicao && !prazoLongo;
  const recorrenciaValida =
    recorrenciaAtiva && !validarRecorrencia(data, tipoRecorrencia, dataFimRecorrencia);
  const quantidadeReservas = recorrenciaValida
    ? gerarDatasRecorrencia(data, tipoRecorrencia, dataFimRecorrencia).length
    : 1;

  const assinaturaPedido = JSON.stringify([
    recursoId, data, horarioInicio, horarioFim, quantidade, tipoRecorrencia, dataFimRecorrencia,
  ]);
  const falhaAtual =
    falhaRecorrencia?.assinatura === assinaturaPedido ? falhaRecorrencia : null;

  function reiniciarRecorrencia() {
    setRecorrente(false);
    setTipoRecorrencia(TIPO_RECORRENCIA.SEMANAL);
    setDataFimRecorrencia('');
    setFalhaRecorrencia(null);
  }

  function selecionarTipo(id) {
    setTipoId(id);
    setRecursoId('');
    setQuantidade(1);
    setDataDevolucao('');
    setDisponiveisPeriodo(null);
    reiniciarRecorrencia();
    setErro('');
  }

  function selecionarRecurso(id) {
    setRecursoId(id);
    setData('');
    setHorarioInicio('');
    setHorarioFim('');
    setQuantidade(1);
    setDataDevolucao('');
    setDisponiveisPeriodo(null);
    reiniciarRecorrencia();
    setErro('');
  }

  function enviar(evento) {
    evento.preventDefault();
    salvar();
  }

  async function salvar({ pularConflitos = false } = {}) {
    setErro('');
    setFalhaRecorrencia(null);

    if (!tipoSelecionado) {
      setErro('Selecione um tipo de recurso.');
      return;
    }

    if (!recurso) {
      setErro('Selecione um recurso.');
      return;
    }

    if (!data) {
      setErro('Escolha uma data para a reserva.');
      return;
    }

    if (prazoLongo && (!dataDevolucao || dataDevolucao < data)) {
      setErro('Informe uma data de devolução igual ou posterior à retirada.');
      return;
    }

    if ((prazoLongo ? dataDevolucao === data : true) && horarioFim <= horarioInicio) {
      setErro('O horário de devolução deve ser posterior ao de retirada no mesmo dia.');
      return;
    }

    const limiteQuantidade = recorrenciaAtiva ? Number(recurso.quantidade_total) : limite;

    if (quantidade < 1 || quantidade > limiteQuantidade) {
      setErro('A quantidade solicitada não está disponível.');
      return;
    }

    if (recorrenciaAtiva && !recorrenciaValida) {
      return;
    }

    try {
      setEnviando(true);

      const dados = {
        nome: titulo.trim(),
        descricao: descricao.trim(),
        data,
        horario_inicio: horarioInicio,
        horario_fim: horarioFim,
        recurso_geral: recurso.id,
        data_devolucao_prevista: prazoLongo ? dataDevolucao : data,
        quantidades: Number(quantidade),
      };

      const resultado = reservaEdicao
        ? await atualizarReservaRecursoGeral(reservaEdicao.id, dados)
        : await criarReservaRecursoGeral({
            ...dados,
            tipo_reserva: 'INTERNA',
            recorrencia: montarRecorrencia(
              recorrenciaAtiva,
              tipoRecorrencia,
              dataFimRecorrencia,
              pularConflitos
            ),
          });

      aoReservar(resultado);
    } catch (erroRequisicao) {
      const conflitos = conflitosRecorrencia(erroRequisicao);

      if (conflitos.length) {
        setFalhaRecorrencia({
          assinatura: assinaturaPedido,
          conflitos,
          datas: datasConflitantesRecorrencia(erroRequisicao),
        });
      } else {
        setErro(mensagemDeErro(erroRequisicao, 'Não foi possível salvar a reserva.'));
      }
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal
      ref={controleModal}
      confirmarDescarte
      aberto={aberto}
      titulo={reservaEdicao ? 'Editar reserva' : 'Reservar recurso'}
      aoFechar={enviando ? undefined : aoFechar}
    >
      <form
        id="form-reserva-recurso-geral"
        className={styles.formulario}
        onSubmit={enviar}
      >
        <BotaoGuia guia={GUIA.RESERVA_RECURSO_GERAL} rotulo="Como reservar?" comTexto />

        <div className={styles.aviso}>
          <CheckCircle2 size={16} />
          A reserva será validada ao salvar.
        </div>

        <label>
          Título
          <input
            required
            maxLength={50}
            minLength={5}
            value={titulo}
            onChange={(evento) => setTitulo(evento.target.value)}
          />
        </label>

        <label data-guia="rg-tipo">Tipo de recurso
          <SelectRemoto url="/api/tipos-recurso/" ativo={aberto}
            filtros={{ page_size: 100 }} mostrarBusca={false}
            required ariaLabel="Tipo de recurso" valor={tipoId} aoAlterar={selecionarTipo} />
        </label>

        <label data-guia="rg-item">
          Item específico
          <SelectRemoto url="/api/recursos-gerais/" ativo={aberto}
            filtros={{ tipo_recurso: tipoId, disponiveis: true, page_size: 100 }} mostrarBusca={false}
            required ariaLabel="Item específico" valor={recursoId}
            aoAlterar={selecionarRecurso} disabled={!tipoId} />
        </label>

        {recurso && (
          <small>
            {TIPO_PRAZO_LABEL[recurso.tipo_prazo] || recurso.tipo_prazo}
          </small>
        )}

        <div className={styles.campo} data-guia="rg-calendario">
          <span>Escolha um dia disponível</span>

          <CalendarioReserva
            mes={mes}
            alterarMes={setMes}
            selecionada={data}
            selecionar={selecionarDataDisponivel}
            datasDisponiveis={disponibilidade.diasDisponiveis}
            carregandoDisponibilidade={disponibilidade.carregando}
            erroDisponibilidade={disponibilidade.erro}
          />
        </div>

        <div className={styles.horarios} data-guia="rg-horarios">
          <label>
            Horário de retirada
            <select
              value={horarioInicio}
              onChange={(evento) => setHorarioInicio(evento.target.value)}
            >
              <option value="">Selecione</option>
              {horariosInicioDisponiveis.map((horario) => (
                <option key={horario} value={horario}>
                  {horario}
                </option>
              ))}
            </select>
          </label>

          <label>
            Horário de devolução
            <select
              value={horarioFim}
              onChange={(evento) => setHorarioFim(evento.target.value)}
            >
              <option value="">Selecione</option>
              {horariosFimDisponiveis.map((horario) => (
                <option key={horario} value={horario}>
                  {horario}
                </option>
              ))}
            </select>
          </label>
        </div>

        <label data-guia="rg-quantidade">
          Quantidade
          <input
            type="number"
            min={1}
            max={limite || 1}
            value={quantidade}
            onChange={(evento) => {
              setQuantidade(Number(evento.target.value));
              setData('');
              setHorarioInicio('');
              setHorarioFim('');
            }}
            required
            disabled={!recurso}
          />

          {recurso && (
            <small>
              {verificando
                ? 'Verificando disponibilidade...'
                : `${limite} unidade(s) disponível(is) no período.`}
            </small>
          )}
        </label>

        {prazoLongo && (
          <label data-guia="rg-devolucao">
            Data de devolução prevista *
            <input
              type="date"
              min={data || undefined}
              value={dataDevolucao}
              onChange={(evento) => setDataDevolucao(evento.target.value)}
              required
            />
          </label>
        )}

        {!reservaEdicao && recurso && !prazoLongo && (
          <div className={styles.recorrencia} data-guia="rg-recorrencia">
            <CamposRecorrencia
              ativa={recorrente}
              aoAlternar={setRecorrente}
              tipo={tipoRecorrencia}
              aoAlterarTipo={setTipoRecorrencia}
              dataFim={dataFimRecorrencia}
              aoAlterarDataFim={setDataFimRecorrencia}
              dataInicio={data}
              conflitos={falhaAtual?.conflitos}
              datasConflitantes={falhaAtual?.datas}
              aoPularConflitos={() => salvar({ pularConflitos: true })}
              desabilitado={enviando}
            />
          </div>
        )}

        <label>
          Observações
          <textarea
            maxLength={255}
            placeholder="Informações adicionais..."
            rows={3}
            value={descricao}
            onChange={(evento) => setDescricao(evento.target.value)}
          />
        </label>

        {recurso?.tem_termo_de_responsabilidade && (
          <p className={styles.termo} data-guia="rg-termo">
            Este recurso exige termo de responsabilidade.
            {recorrenciaAtiva && ' Cada reserva da série exigirá o envio do termo.'}
          </p>
        )}

        <AlertBanner tipo="erro" mensagem={erro} />

        <div className={styles.acoes} data-guia="rg-acoes">
          <Botao
            titulo="Cancelar"
            estilo="secundario"
            aoClicar={() => controleModal.current?.fechar()}
            desabilitado={enviando}
          />

          <Botao
            titulo={
              enviando
                ? 'Salvando...'
                : reservaEdicao
                  ? 'Salvar alterações'
                  : quantidadeReservas > 1
                    ? `Confirmar ${quantidadeReservas} reservas`
                    : 'Confirmar reserva'
            }
            tipo="submit"
            desabilitado={enviando}
          />
        </div>
      </form>
    </Modal>
  );
}

export default ReservaRecursoGeralModal;
