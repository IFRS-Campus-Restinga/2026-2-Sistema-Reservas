import { cpfValido, formatarCPF } from '../../utils/cpf';
import SelectRemoto from '../SelectRemoto/SelectRemoto';
import useListaPaginada from '../../hooks/useListaPaginada';
import useDisponibilidadeReserva, { intervaloDisponivel } from '../../hooks/useDisponibilidadeReserva';
/* eslint-disable react-hooks/set-state-in-effect */
import { useEffect, useRef, useState } from 'react';
import { CheckCircle2, Clock3, Info } from 'lucide-react';

import Modal from '../Administracao/Modal/Modal';
import Botao from '../Botao/Botao';
import BotaoGuia from '../Guia/BotaoGuia';
import { useGuiaAutomatico } from '../../hooks/useGuiaAutomatico';
import { GUIA } from '../../config/guias';
import CalendarioReserva from '../CalendarioReserva/CalendarioReserva';
import CamposRecorrencia from '../CamposRecorrencia/CamposRecorrencia';
import { atualizarReservaVeiculo, consultarDisponibilidadeVeiculo, criarReservaVeiculo } from '../../services/reservasVeiculos';
import {
  TIPO_RECORRENCIA,
  conflitosRecorrencia,
  datasConflitantesRecorrencia,
  gerarDatasRecorrencia,
  montarRecorrencia,
  ocorrenciasSobrepostas,
  validarRecorrencia,
} from '../../utils/recorrencia';
import AlertBanner from '../AlertBanner/AlertBanner';
import { mensagemDeErro } from '../../utils/erros';
import styles from './ReservaVeiculoModal.module.css';

const HORARIOS = Array.from({ length: 48 }, (_, indice) => {
  const horas = String(Math.floor(indice / 2)).padStart(2, '0');
  const minutos = indice % 2 ? '30' : '00';
  return `${horas}:${minutos}`;
});

function hojeISO() {
  const agora = new Date();
  const ano = agora.getFullYear();
  const mes = String(agora.getMonth() + 1).padStart(2, '0');
  const dia = String(agora.getDate()).padStart(2, '0');
  return `${ano}-${mes}-${dia}`;
}

function horarioEhFuturo(data, horario) {
  if (!data || !horario) return false;
  return new Date(`${data}T${horario}:00`) > new Date();
}

function opcoesHorario(data, valorAtual = '') {
  const hoje = hojeISO();
  const filtradas = data === hoje
    ? HORARIOS.filter((horario) => horarioEhFuturo(data, horario))
    : HORARIOS;

  return valorAtual && !filtradas.includes(valorAtual)
    ? [valorAtual, ...filtradas].sort()
    : filtradas;
}

function ReservaVeiculoModal({
  aberto,
  veiculoInicial,
  dataInicial,
  horarioInicial,
  reservaEdicao,
  aoFechar,
  aoReservar,
}) {
  const controleModal = useRef(null);
  // Abre o guia sozinho só em reserva nova; na edição o usuário já conhece o formulário.
  useGuiaAutomatico(GUIA.RESERVA_VEICULO, aberto && !reservaEdicao);
  const [veiculoId, setVeiculoId] = useState('');
  const consultaVeiculo = useListaPaginada('/api/veiculos/', { id: veiculoId }, aberto && Boolean(veiculoId));
  const [titulo, setTitulo] = useState('');
  const [descricao, setDescricao] = useState('');
  const [data, setData] = useState('');
  const [dataRetorno, setDataRetorno] = useState('');
  const [selecionandoRetorno, setSelecionandoRetorno] = useState(false);
  const [mesSaida, setMesSaida] = useState(new Date());
  const [horarioInicio, setHorarioInicio] = useState('');
  const [horarioFim, setHorarioFim] = useState('');
  const [destino, setDestino] = useState('');
  const [finalidade, setFinalidade] = useState('');
  const [passageiros, setPassageiros] = useState([]);
  const [ocupantes, setOcupantes] = useState(1);
  const [recorrente, setRecorrente] = useState(false);
  const [tipoRecorrencia, setTipoRecorrencia] = useState(TIPO_RECORRENCIA.SEMANAL);
  const [dataFimRecorrencia, setDataFimRecorrencia] = useState('');
  const [falhaRecorrencia, setFalhaRecorrencia] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const [verificando, setVerificando] = useState(false);
  const [disponivel, setDisponivel] = useState(null);
  const [erro, setErro] = useState('');
  const consultaAtual = useRef(0);

  useEffect(() => {
    if (!aberto) return;

    const saida = reservaEdicao ? reservaEdicao.data || '' : dataInicial || '';
    const retorno = reservaEdicao ? reservaEdicao.data_devolucao_prevista || '' : dataInicial || '';
    setVeiculoId(String(reservaEdicao?.veiculo || veiculoInicial?.id || ''));
    setTitulo(reservaEdicao?.nome || '');
    setDescricao(reservaEdicao?.descricao || '');
    setData(saida);
    setDataRetorno(retorno);
    setSelecionandoRetorno(false);
    setMesSaida(saida ? new Date(`${saida}T12:00:00`) : new Date());
    setHorarioInicio(
      reservaEdicao ? reservaEdicao.horario_inicio?.slice(0, 5) || '' : horarioInicial || ''
    );
    setHorarioFim(reservaEdicao?.horario_fim?.slice(0, 5) || '');
    setDestino(reservaEdicao?.destino || '');
    setFinalidade(reservaEdicao?.finalidade || '');
    setPassageiros((reservaEdicao?.passageiros || '').split('\n').filter(Boolean).map(linha => {
      const [nome, cpf = ''] = linha.split(' | CPF: ');
      return { nome, cpf: formatarCPF(cpf) };
    }));
    setOcupantes(reservaEdicao?.quantidade_passageiros || 1);
    setRecorrente(false);
    setTipoRecorrencia(TIPO_RECORRENCIA.SEMANAL);
    setDataFimRecorrencia('');
    setFalhaRecorrencia(null);
    setDisponivel(null);
    setErro('');
  }, [aberto, veiculoInicial, dataInicial, horarioInicial, reservaEdicao]);

  const veiculo = consultaVeiculo.itens[0] || veiculoInicial;
  const disponibilidade = useDisponibilidadeReserva({
    tipo: 'VEICULO', recurso: veiculoId, mes: mesSaida,
    excluirReserva: reservaEdicao?.id,
  }, aberto && Boolean(veiculoId));
  const limitePassageiros = Math.max(0, Math.min(Number(ocupantes) || 0, veiculo?.capacidade || 0));
  const intervaloCompleto = Boolean(
    veiculoId && data && dataRetorno && horarioInicio && horarioFim &&
    new Date(`${dataRetorno}T${horarioFim}:00`) > new Date(`${data}T${horarioInicio}:00`)
  );

  useEffect(() => {
    if (!aberto || !intervaloCompleto) {
      return;
    }

    const numeroConsulta = ++consultaAtual.current;
    const temporizador = window.setTimeout(async () => {
      setVerificando(true);
      setDisponivel(null);
      try {
        await consultarDisponibilidadeVeiculo({
          veiculo: veiculoId,
          data,
          horario_inicio: horarioInicio,
          data_devolucao_prevista: dataRetorno,
          horario_fim: horarioFim,
          ...(reservaEdicao ? { excluir_reserva: reservaEdicao.id } : {}),
        });
        if (numeroConsulta === consultaAtual.current) {
          setDisponivel(true);
          setErro('');
        }
      } catch (falha) {
        if (numeroConsulta === consultaAtual.current) {
          setDisponivel(false);
          setErro(mensagemDeErro(falha, 'Não foi possível consultar a disponibilidade.'));
        }
      } finally {
        if (numeroConsulta === consultaAtual.current) setVerificando(false);
      }
    }, 300);

    return () => {
      window.clearTimeout(temporizador);
      consultaAtual.current += 1;
    };
  }, [aberto, intervaloCompleto, veiculoId, data, horarioInicio, dataRetorno,
      horarioFim, reservaEdicao]);

  function escolherData(novaData) {
    setDisponivel(null);
    setErro('');

    if (!selecionandoRetorno || novaData < data) {
      setData(novaData);
      setDataRetorno(novaData);
      setSelecionandoRetorno(true);
      setHorarioInicio('');
      setHorarioFim('');
      return;
    }

    setDataRetorno(novaData);
    setSelecionandoRetorno(false);
    setHorarioFim('');
  }

  const mesExibido = `${mesSaida.getFullYear()}-${String(mesSaida.getMonth() + 1).padStart(2, '0')}`;
  const disponibilidadeSaida = data.startsWith(mesExibido)
    ? (disponibilidade.horarios[data] || [])
    : null;
  const horariosSaida = opcoesHorario(data, reservaEdicao?.data === data ? horarioInicio : '')
    .filter((horario) => disponibilidadeSaida === null || disponibilidadeSaida.includes(horario));
  const horariosRetorno = opcoesHorario(
    dataRetorno,
    reservaEdicao?.data_devolucao_prevista === dataRetorno ? horarioFim : ''
  ).filter((horario) => {
    if (!(disponibilidade.horarios[dataRetorno] || []).includes(horario)) return false;
    return dataRetorno !== data ||
      (horario > horarioInicio && intervaloDisponivel(disponibilidade.horarios[data] || [], horarioInicio, horario));
  });

  const recorrenciaAtiva = recorrente && !reservaEdicao;
  const recorrenciaValida =
    recorrenciaAtiva && !validarRecorrencia(data, tipoRecorrencia, dataFimRecorrencia);
  const datasRecorrencia = recorrenciaValida
    ? gerarDatasRecorrencia(data, tipoRecorrencia, dataFimRecorrencia)
    : [];
  const erroSobreposicao = ocorrenciasSobrepostas(
    datasRecorrencia, data, horarioInicio, dataRetorno, horarioFim
  );
  const quantidadeReservas = datasRecorrencia.length || 1;

  const assinaturaPedido = JSON.stringify([
    veiculoId, data, horarioInicio, dataRetorno, horarioFim, tipoRecorrencia, dataFimRecorrencia,
  ]);
  const falhaAtual =
    falhaRecorrencia?.assinatura === assinaturaPedido ? falhaRecorrencia : null;

  function enviar(evento) {
    evento.preventDefault();
    salvar();
  }

  async function salvar({ pularConflitos = false } = {}) {
    setErro('');
    setFalhaRecorrencia(null);

    if (!intervaloCompleto) {
      setErro('Informe uma saída e um retorno válidos.');
      return;
    }
    if (!reservaEdicao && !horarioEhFuturo(data, horarioInicio)) {
      setErro('O horário de retirada deve ser futuro.');
      return;
    }
    if (!veiculoId || !veiculo) {
      setErro('Selecione um veículo.');
      return;
    }
    if (!Number.isInteger(ocupantes) || ocupantes < 1 || ocupantes > veiculo.capacidade) {
      setErro(`Informe de 1 a ${veiculo.capacidade} ocupantes, incluindo o motorista.`);
      return;
    }

    const cpfInvalido = passageiros.findIndex(p => p.cpf.trim() && !cpfValido(p.cpf));
    if (cpfInvalido !== -1) {
      setErro(`CPF inválido do passageiro ${cpfInvalido + 1}. Confira os 11 dígitos.`);
      return;
    }

    if (passageiros.length > limitePassageiros) {
      setErro('A lista de passageiros excede a quantidade de ocupantes informada. Remova os excedentes ou ajuste a quantidade.');
      return;
    }

    if (recorrenciaAtiva && (!recorrenciaValida || erroSobreposicao)) {
      return;
    }

    const dadosIntervalo = {
      veiculo: veiculoId,
      data,
      horario_inicio: horarioInicio,
      data_devolucao_prevista: dataRetorno,
      horario_fim: horarioFim,
      ...(reservaEdicao ? { excluir_reserva: reservaEdicao.id } : {}),
    };

    try {
      setEnviando(true);
      if (!recorrenciaAtiva) await consultarDisponibilidadeVeiculo(dadosIntervalo);

      const dados = {
        nome: titulo.trim(),
        descricao: descricao.trim(),
        veiculo: Number(veiculoId),
        data,
        horario_inicio: horarioInicio,
        data_devolucao_prevista: dataRetorno,
        horario_fim: horarioFim,
        destino: destino.trim(),
        finalidade: finalidade.trim(),
        passageiros: passageiros.filter(p => p.nome.trim() || p.cpf.trim()).map(p => p.cpf.trim() ? `${p.nome.trim()} | CPF: ${p.cpf.trim()}` : p.nome.trim()).join('\n'),
        quantidade_passageiros: Number(ocupantes),
      };
      const resultado = reservaEdicao
        ? await atualizarReservaVeiculo(reservaEdicao.id, dados)
        : await criarReservaVeiculo({
            ...dados,
            recorrencia: montarRecorrencia(
              recorrenciaAtiva,
              tipoRecorrencia,
              dataFimRecorrencia,
              pularConflitos
            ),
          });
      aoReservar(resultado);
    } catch (falha) {
      const conflitos = conflitosRecorrencia(falha);

      if (conflitos.length) {
        setFalhaRecorrencia({
          assinatura: assinaturaPedido,
          conflitos,
          datas: datasConflitantesRecorrencia(falha),
        });
      } else {
        setDisponivel(false);
        setErro(mensagemDeErro(falha, 'Não foi possível salvar a reserva.'));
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
      titulo={reservaEdicao ? 'Editar reserva de veículo' : 'Reservar veículo'}
      aoFechar={enviando ? undefined : aoFechar}
    >
      <form className={styles.formulario} onSubmit={enviar}>
        <BotaoGuia guia={GUIA.RESERVA_VEICULO} rotulo="Como reservar?" comTexto />

        <div className={styles.aviso}>
          <CheckCircle2 size={16} />
          A disponibilidade será confirmada ao salvar.
        </div>

        <label>
          Título
          <input required minLength={5} maxLength={50} value={titulo}
            onChange={(evento) => setTitulo(evento.target.value)} />
        </label>

        <label data-guia="vei-veiculo">
          Veículo
          <SelectRemoto url="/api/veiculos/" ativo={aberto}
            filtros={{ status: 'ATIVO', page_size: 100 }} mostrarBusca={false}
            required ariaLabel="Veículo" valor={veiculoId}
            aoAlterar={(valor) => { setVeiculoId(valor); setData(''); setDataRetorno(''); setHorarioInicio(''); setHorarioFim(''); setDisponivel(null); }} />
        </label>

        <div className={styles.campo} data-guia="vei-periodo">
          <span>Período da reserva</span>
          <CalendarioReserva
            mes={mesSaida}
            alterarMes={setMesSaida}
            selecionada={dataRetorno || data}
            selecionar={escolherData}
            inicioPeriodo={data}
            fimPeriodo={dataRetorno}
            datasDisponiveis={disponibilidade.diasDisponiveis}
            carregandoDisponibilidade={disponibilidade.carregando}
            erroDisponibilidade={disponibilidade.erro}
          />
          <small>
            {!data
              ? 'Selecione a data de retirada.'
              : selecionandoRetorno
                ? `Retirada e retorno em ${data.split('-').reverse().join('/')}. Para devolver em outro dia, selecione uma data posterior.`
                : `Retirada em ${data.split('-').reverse().join('/')} e retorno em ${dataRetorno.split('-').reverse().join('/')}. Clique em outra data para escolher um novo período.`}
          </small>
        </div>

        <div className={styles.horarios} data-guia="vei-horarios">
          <label>
            Horário de retirada
            <select required value={horarioInicio} onChange={(evento) => {
              setHorarioInicio(evento.target.value);
              setDisponivel(null);
            }}>
              <option value="">Selecione</option>
              {horariosSaida.map((horario) => <option key={horario}>{horario}</option>)}
            </select>
          </label>
          <label>
            Horário de retorno
            <select required value={horarioFim} onChange={(evento) => {
              setHorarioFim(evento.target.value);
              setDisponivel(null);
            }}>
              <option value="">Selecione</option>
              {horariosRetorno.map((horario) => <option key={horario}>{horario}</option>)}
            </select>
          </label>
        </div>

        {intervaloCompleto && (
          <p className={`${styles.disponibilidade} ${disponivel === false ? styles.indisponivel : ''}`}>
            <Clock3 size={15} />
            {verificando
              ? 'Verificando disponibilidade...'
              : disponivel
                ? recorrenciaAtiva
                  ? 'Veículo disponível na primeira reserva da série.'
                  : 'Veículo disponível no período selecionado.'
                : 'Revise a disponibilidade do período.'}
          </p>
        )}

        {!reservaEdicao && (
          <div className={styles.recorrencia} data-guia="vei-recorrencia">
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
              erroAdicional={erroSobreposicao}
            />
          </div>
        )}

        <label>
          Destino
          <input required maxLength={50} value={destino}
            onChange={(evento) => setDestino(evento.target.value)} />
        </label>
        <div className={styles.aviso} role="note">
          <Info size={20} style={{ flexShrink: 0 }} aria-hidden="true" />
          <span>Após reservar, baixe a solicitação preenchida em Minhas Reservas e obtenha a assinatura da chefia. A Infraestrutura analisará o PDF enviado.</span>
        </div>
        <label data-guia="vei-ocupantes">
          Ocupantes, incluindo motorista
          <input required type="number" min={1} max={veiculo?.capacidade || 1}
            value={ocupantes} onChange={(evento) => setOcupantes(Number(evento.target.value))} />
          <small>Capacidade do veículo: {veiculo?.capacidade || 0} pessoas.</small>
        </label>
        <fieldset className={styles.passageiros} disabled={enviando}>
          <legend>Passageiros</legend>
          <small>{passageiros.length} de {limitePassageiros} ocupantes listados. Inclua o motorista nesta lista.</small>
          {passageiros.length > limitePassageiros && <AlertBanner tipo="erro" mensagem="Remova os passageiros excedentes ou aumente a quantidade de ocupantes." />}
          {passageiros.map((passageiro, indice) => (
            <div key={indice} className={styles.passageiro}>
              <label>Nome do passageiro {indice + 1}
                <input maxLength={150} value={passageiro.nome} onChange={evento => setPassageiros(lista => lista.map((p, i) => i === indice ? { ...p, nome: evento.target.value } : p))} />
              </label>
              <label>CPF
                <input inputMode="numeric" maxLength={14} placeholder="000.000.000-00" value={passageiro.cpf}
                  onBlur={evento => evento.target.setCustomValidity(passageiro.cpf.trim() && !cpfValido(passageiro.cpf) ? 'Informe um CPF válido com 11 dígitos.' : '')}
                  onInput={evento => evento.target.setCustomValidity('')} onChange={evento => setPassageiros(lista => lista.map((p, i) => i === indice ? { ...p, cpf: formatarCPF(evento.target.value) } : p))} />
                {passageiro.cpf && !cpfValido(passageiro.cpf) && <small role="status" className={styles.erroCpf}>CPF inválido ou incompleto. Confira os 11 dígitos.</small>}
              </label>
              <Botao titulo="Remover" estilo="secundario" aoClicar={() => setPassageiros(lista => lista.filter((_, i) => i !== indice))} />
            </div>
          ))}
          <Botao titulo="Adicionar passageiro" estilo="secundario" desabilitado={passageiros.length >= limitePassageiros} aoClicar={() => setPassageiros(lista => lista.length < limitePassageiros ? [...lista, { nome: '', cpf: '' }] : lista)} />
        </fieldset>
        <label>
          Finalidade
          <input required maxLength={255} value={finalidade}
            placeholder="Ex.: Visita técnica"
            onChange={(evento) => setFinalidade(evento.target.value)} />
        </label>

        <label>
          Observações
          <textarea rows={3} maxLength={255} value={descricao}
            placeholder="Informações adicionais..."
            onChange={(evento) => setDescricao(evento.target.value)} />
        </label>

        <AlertBanner tipo="erro" mensagem={erro} />

        <div className={styles.acoes} data-guia="vei-acoes">
          <Botao titulo="Cancelar" estilo="secundario" aoClicar={() => controleModal.current?.fechar()} desabilitado={enviando} />
          <Botao tipo="submit" desabilitado={enviando || verificando}
            titulo={
              enviando
                ? 'Salvando...'
                : reservaEdicao
                  ? 'Salvar alterações'
                  : quantidadeReservas > 1
                    ? `Confirmar ${quantidadeReservas} reservas`
                    : 'Confirmar reserva'
            } />
        </div>
      </form>
    </Modal>
  );
}

export default ReservaVeiculoModal;
