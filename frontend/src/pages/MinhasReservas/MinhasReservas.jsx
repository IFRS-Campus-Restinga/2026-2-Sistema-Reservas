/**
 * Página de listagem e gerenciamento das reservas do próprio usuário.
 */
import { TIPO_RECORRENCIA_LABEL } from '../../utils/recorrencia';
import useListaPaginada from '../../hooks/useListaPaginada';
import Paginacao from '../../components/Administracao/Paginacao/Paginacao';

import { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useUsuario } from '../../hooks/useUsuario';
import { CalendarCheck, ClipboardList, Info, Package, Repeat, UserRound } from 'lucide-react';

import CartaoReserva from '../../components/CartaoReserva/CartaoReserva';
import ModalDetalheReserva from '../../components/ModalDetalheReserva/ModalDetalheReserva';
import ReservaRecursoGeralModal from '../../components/ReservaRecursoGeral/ReservaRecursoGeralModal';
import ReservaAreaModal from '../../components/ReservaArea/ReservaAreaModal';
import ReservaVeiculoModal from '../../components/ReservaVeiculo/ReservaVeiculoModal';
import GerenciarRecorrenciaModal from '../../components/RecorrenciaArea/GerenciarRecorrenciaModal';
import GerenciarRecorrenciaVeiculoModal from '../../components/RecorrenciaVeiculo/GerenciarRecorrenciaVeiculoModal';
import GerenciarRecorrenciaRecursoGeralModal from '../../components/RecorrenciaRecursoGeral/GerenciarRecorrenciaRecursoGeralModal';
import TermoReserva from '../../components/TermoReserva/TermoReserva';
import AlertBanner from '../../components/AlertBanner/AlertBanner';
import { mensagemDeErro } from '../../utils/erros';
import Select from '../../components/Select/Select';
import BarraFiltros from '../../components/BarraFiltros/BarraFiltros';
import CampoBusca from '../../components/Administracao/CampoBusca/CampoBusca';
import CampoPeriodo from '../../components/CampoPeriodo/CampoPeriodo';
import SelectRemoto from '../../components/SelectRemoto/SelectRemoto';
import { buscarAreas, buscarBlocos, cancelarReservaArea, cancelarReservaVeiculo } from '../../services';
import { cancelarReservaRecursoGeral } from '../../services/reservasRecursosGerais';
import { statusReservaApresentado, SITUACAO_RESERVA_LABEL } from '../../utils/reserva';
import { ehAdministrador, podeReservarModalidade } from '../../utils/permissoes';
import styles from './MinhasReservas.module.css';
import SkeletonListaItens from '../../components/Skeleton/SkeletonListaItens';
import { useGuiaAutomatico, useGuiaDaTela } from '../../hooks/useGuiaAutomatico';
import { GUIA } from '../../config/guias';

const STATUS_ALTERAVEIS = {
  recurso_geral: ['PENDENTE', 'CONFIRMADA', 'AGUARDANDO_TERMO'],
  area: ['PENDENTE', 'CONFIRMADA'],
  veiculo: ['AGUARDANDO_CHEFIA', 'PENDENTE', 'AGUARDANDO_TERMO', 'CONFIRMADA'],
};

const MODALIDADES = {
  recurso_geral: 'Recurso geral',
  veiculo: 'Veículo',
  area: 'Área',
  espaco: 'Espaço',
  sala: 'Sala',
};

const OPCOES_TIPO = [
  { valor: 'area', rotulo: 'Áreas' },
  { valor: 'veiculo', rotulo: 'Veículos' },
  { valor: 'recurso_geral', rotulo: 'Recursos gerais' },
];

const OPCOES_STATUS = Object.entries(SITUACAO_RESERVA_LABEL).map(([valor, rotulo]) => ({
  valor,
  rotulo,
}));

function formatarData(data) {
  if (!data) return '';

  return new Date(`${data}T12:00:00`).toLocaleDateString('pt-BR');
}

function MinhasReservas() {
  const usuario = useUsuario();
  const location = useLocation();

  const [editando, setEditando] = useState(null);
  const [editandoArea, setEditandoArea] = useState(null);
  const [editandoVeiculo, setEditandoVeiculo] = useState(null);
  const [recorrenciaGerenciada, setRecorrenciaGerenciada] = useState(null);
  const [locaisRecorrencia, setLocaisRecorrencia] = useState(null);
  const [selecionada, setSelecionada] = useState(null);
  const [recorrenciasExpandidas, setRecorrenciasExpandidas] = useState({});
  const [filtroTipo, setFiltroTipo] = useState('todos');
  const [filtroTiposRecurso, setFiltroTiposRecurso] = useState([]);
  const [filtroStatus, setFiltroStatus] = useState('todos');
  const [busca, setBusca] = useState('');
  const [periodo, setPeriodo] = useState({ inicio: '', fim: '' });
  const [aviso, setAviso] = useState(
    location.state?.criada
      ? location.state?.tipo === 'veiculo'
        ? 'Reserva registrada. Baixe a solicitação, obtenha a assinatura da chefia e envie o PDF para análise da Infraestrutura.'
        : 'Reserva enviada! Acompanhe sua reserva abaixo.'
      : ''
  );

  const { itens: reservas, erro, setErro, carregando, recarregar, paginacao } = useListaPaginada('/api/reservas/minhas/', {
    busca: busca.trim(),
    modalidade: filtroTipo,
    tipo_recurso: filtroTipo === 'recurso_geral' ? filtroTiposRecurso.join(',') : '',
    situacao: filtroStatus,
    data_inicio: periodo.inicio,
    data_fim: periodo.fim,
    agrupar_recorrencias: true,
  });
  // Espera a lista carregar a primeira vez para o passo "Suas reservas" apontar para a primeira reserva.
  // Depois não volta para false, senão trocar um filtro no meio do guia fecharia o guia.
  const [listaCarregada, setListaCarregada] = useState(false);
  if (!carregando && !listaCarregada) setListaCarregada(true);
  useGuiaDaTela(GUIA.MINHAS_RESERVAS);
  useGuiaAutomatico(GUIA.MINHAS_RESERVAS, listaCarregada);
  useEffect(() => {
    // Troca o cartão principal da série pelo próximo após o retorno previsto,
    // mesmo que a ocorrência anterior continue com documentos pendentes.
    const agora = Date.now();
    const limites = reservas.filter(item => item.modalidade === 'veiculo' && item.recorrencia)
      .map(item => new Date(item.fim_previsto).getTime())
      .filter(instante => instante > agora);
    if (!limites.length) return;
    const timer = setTimeout(recarregar, Math.min(Math.min(...limites) - agora + 1000, 2147483647));
    return () => clearTimeout(timer);
  }, [reservas, recarregar]);

  const filtrando = Boolean(busca.trim()) || filtroTipo !== 'todos' || filtroStatus !== 'todos'
    || Boolean(periodo.inicio) || Boolean(periodo.fim);
  const recursos = reservas.map((item) => item.recurso_detalhe).filter(Boolean);
  const tipos = reservas.map((item) => item.tipo_detalhe).filter(Boolean);
  const veiculos = reservas.map((item) => item.veiculo_detalhe).filter(Boolean);

  function selecionarFiltroTipo(tipo) {
    setFiltroTipo(tipo);
    setFiltroTiposRecurso([]);
  }

  function recursoDaReserva(reserva) {
    return reserva.recurso_detalhe;
  }

  function nomeItem(reserva) {
    if (reserva.modalidade === 'recurso_geral') {
      return recursoDaReserva(reserva)?.nome || `Recurso #${reserva.recurso_geral}`;
    }

    if (reserva.modalidade === 'area') {
      return reserva.area_detalhe?.nome || `Área #${reserva.area}`;
    }

    if (reserva.modalidade === 'veiculo') {
      const veiculo = veiculos.find((item) => String(item.id) === String(reserva.veiculo));
      return veiculo ? `${veiculo.nome} · ${veiculo.placa}` : `Veículo #${reserva.veiculo}`;
    }

    return reserva.item || reserva.descricao || 'Não informado';
  }

  function detalhesRecorrencia(reserva) {
    if (!reserva.recorrencia || reserva.ehOcorrenciaIndividual) return [];

    const tipoLabel = TIPO_RECORRENCIA_LABEL[reserva.recorrencia.tipo] || reserva.recorrencia.tipo || 'Recorrente';
    const inicio = formatarData(reserva.primeira_data || reserva.data);
    const fim = formatarData(reserva.ultima_data || reserva.recorrencia.data_fim || reserva.data);
    const detalhes = [{
      rotulo: 'Recorrência',
      valor: `${tipoLabel} (${inicio} a ${fim})`,
      icone: Repeat,
    }];

    if (reserva.total_ocorrencias > 1) {
      detalhes.push({
        rotulo: 'Total de repetições',
        valor: `${reserva.total_ocorrencias} datas agendadas`,
        icone: CalendarCheck,
      });
    }

    return detalhes;
  }

  function detalhesDaReserva(reserva) {
    if (reserva.modalidade === 'recurso_geral') {
      return [
        {
          rotulo: 'Finalidade',
          valor: reserva.descricao || 'Empréstimo de recurso',
          icone: Info,
        },
        {
          rotulo: 'Quantidade',
          valor: `${reserva.quantidades} unidade(s) · devolução até ${formatarData(reserva.data_devolucao_prevista)}`,
          icone: Package,
        },
        ...detalhesRecorrencia(reserva),
      ];
    }

    if (reserva.modalidade === 'area') {
      const detalhes = [
        {
          rotulo: 'Finalidade',
          valor: reserva.aula ? 'Aula regular' : 'Atividade Acadêmica',
          icone: ClipboardList,
        },
      ];

      detalhes.push(...detalhesRecorrencia(reserva));

      detalhes.push({
        rotulo: 'Observações',
        valor: reserva.descricao || 'Nenhuma',
      });

      return detalhes;
    }

    if (reserva.modalidade === 'veiculo') {
      return [
        { rotulo: 'Finalidade', valor: reserva.finalidade, icone: Info },
        {
          rotulo: 'Destino e ocupantes',
          valor: `${reserva.destino} · ${reserva.quantidade_passageiros} ocupante(s), incluindo motorista`,
          icone: UserRound,
        },
        ...detalhesRecorrencia(reserva),
        { rotulo: 'Observações', valor: reserva.descricao },
      ];
    }

    return reserva.detalhes || [];
  }

  function podeAlterar(reserva) {
    const statusAberto = (STATUS_ALTERAVEIS[reserva?.modalidade] || []).includes(reserva?.status);
    if (!statusAberto || reserva?.modalidade !== 'veiculo') return statusAberto;
    if (ehAdministrador(usuario)) return true;

    const inicio = new Date(`${reserva.data}T${reserva.horario_inicio}`);
    return new Date() <= new Date(inicio.getTime() - 60 * 60 * 1000);
  }

  function podeEditarPorPermissao(reserva) {
    if (!reserva) return false;
    return podeReservarModalidade(usuario, reserva.modalidade, reserva.recurso_detalhe?.tipo_recurso);
  }

  function podeEditar(reserva) {
    return podeAlterar(reserva) && podeEditarPorPermissao(reserva);
  }

  function podeCancelar(reserva) {
    if (!podeAlterar(reserva)) return false;
    if (reserva?.modalidade !== 'veiculo') return podeEditarPorPermissao(reserva);
    return true;
  }

  function motivoIndisponivel(reserva) {
    if (!reserva) return '';
    const statusAberto = (STATUS_ALTERAVEIS[reserva.modalidade] || []).includes(reserva.status);
    if (reserva.modalidade === 'veiculo') {
      if (!statusAberto) return 'Esta reserva está em um estado final e não pode mais ser alterada.';
      if (!ehAdministrador(usuario) && !podeAlterar(reserva)) {
        return 'O prazo para editar ou cancelar encerrou uma hora antes da retirada.';
      }
      if (!podeEditarPorPermissao(reserva)) {
        return 'Você não possui mais autorização vigente para editar esta reserva.';
      }
      return '';
    }
    if (statusAberto && !podeEditarPorPermissao(reserva)) {
      return 'Você não possui mais autorização vigente para editar ou cancelar esta reserva.';
    }
    return '';
  }

  function nomeResponsavel(reserva) {
    if (String(reserva.usuario) === String(usuario?.id)) {
      return usuario.nome;
    }

    return reserva.usuario_nome || 'Não informado';
  }

  async function cancelarSelecionada() {
    const modalidade = selecionada.modalidade;
    modalidade === 'area'
      ? await cancelarReservaArea(selecionada.id)
      : modalidade === 'veiculo'
        ? await cancelarReservaVeiculo(selecionada.id)
        : await cancelarReservaRecursoGeral(selecionada.id);

    recarregar();

    setSelecionada(null);
    setAviso('Reserva cancelada.');
  }

  function abrirEdicao(reserva) {
    if (reserva.modalidade === 'area') {
      setSelecionada(null);
      setEditandoArea(reserva);
      return;
    }

    if (reserva.modalidade === 'veiculo') {
      const veiculo = veiculos.find((item) => String(item.id) === String(reserva.veiculo));
      if (!veiculo) {
        setErro('Não foi possível encontrar o veículo desta reserva.');
        return;
      }
      setSelecionada(null);
      setEditandoVeiculo({ reserva, veiculo });
      return;
    }

    const recurso = recursoDaReserva(reserva);

    const tipo = tipos.find(
      (item) => String(item.id) === String(recurso?.tipo_recurso)
    );

    if (!recurso || !tipo) {
      setErro('Não foi possível encontrar o recurso desta reserva.');
      return;
    }

    setSelecionada(null);

    setEditando({
      reserva,
      recurso,
      tipo: {
        ...tipo,
        recursos: recursos.filter(
          (item) => String(item.tipo_recurso) === String(tipo.id)
        ),
      },
    });
  }

  function salvarEdicao() {
    recarregar();

    setEditando(null);
    setAviso('Reserva atualizada.');
  }

  function salvarEdicaoArea() {
    recarregar();

    setEditandoArea(null);
    setAviso('Reserva atualizada.');
  }

  function salvarEdicaoVeiculo() {
    recarregar();
    setEditandoVeiculo(null);
    setAviso('Reserva atualizada.');
  }

  function podeGerenciarRecorrencia(reserva) {
    return Boolean(reserva?.recorrencia && !reserva.celula_timetable && podeEditar(reserva));
  }

  async function abrirRecorrencia(reserva) {
    setSelecionada(null);

    // O modal de área precisa da lista de áreas e blocos; carrega só na primeira vez
    if (reserva.modalidade === 'area' && !locaisRecorrencia) {
      try {
        const [areas, blocos] = await Promise.all([buscarAreas(), buscarBlocos()]);
        setLocaisRecorrencia({ areas: areas || [], blocos: blocos || [] });
      } catch (falha) {
        setErro(mensagemDeErro(falha, 'Não foi possível carregar as áreas.'));
        return;
      }
    }

    setRecorrenciaGerenciada({ id: reserva.recorrencia.id, modalidade: reserva.modalidade });
  }

  function concluirRecorrencia(mensagem) {
    recarregar();
    setRecorrenciaGerenciada(null);
    setAviso(mensagem);
  }

  function formatarPeriodoCartao(reserva) {
    if (reserva?.modalidade === 'veiculo' && reserva.recorrencia && !reserva.ehOcorrenciaIndividual) {
      const inicio = formatarData(reserva.primeira_data || reserva.data);
      const fim = formatarData(reserva.ultima_data || reserva.recorrencia.data_fim || reserva.data);
      return `${inicio} até ${fim} · retirada ${String(reserva.horario_inicio).slice(0, 5)}, retorno ${String(reserva.horario_fim).slice(0, 5)}`;
    }

    if (reserva?.modalidade === 'veiculo') {
      return `${formatarData(reserva.data)} · ${String(reserva.horario_inicio).slice(0, 5)} até ${formatarData(reserva.data_devolucao_prevista)} · ${String(reserva.horario_fim).slice(0, 5)}`;
    }

    if (reserva?.recorrencia) {
      const inicio = formatarData(reserva.primeira_data || reserva.data);
      const fim = formatarData(reserva.ultima_data || reserva.recorrencia.data_fim || reserva.data);
      const horario = `${String(reserva.horario_inicio).slice(0, 5)}–${String(reserva.horario_fim).slice(0, 5)}`;
      return `${inicio} até ${fim} · ${horario}`;
    }

    return undefined;
  }


  function alternarSanfona(idRecorrencia) {
    setRecorrenciasExpandidas((atuais) => ({
      ...atuais,
      [idRecorrencia]: !atuais[idRecorrencia],
    }));
  }

  const ordenadas = reservas;

  function atualizarSituacaoTermo(dados) {
    recarregar();
    setSelecionada((atual) => {
      if (atual?.id === dados.reserva) {
        return { ...atual, status: dados.status_reserva };
      }
      return atual;
    });
  }

  return (
    <div className={styles.pagina}>
      <BarraFiltros>
        <CampoBusca
          valor={busca}
          aoAlterar={setBusca}
          placeholder="Buscar por título ou item..."
        />

        <Select
          valor={filtroTipo}
          aoAlterar={selecionarFiltroTipo}
          opcoes={OPCOES_TIPO}
          valorTodos="todos"
          rotuloTodos="Todos os tipos"
          ariaLabel="Filtrar por tipo"
        />

        {filtroTipo === 'recurso_geral' && (
          <SelectRemoto
            url="/api/tipos-recurso/"
            valor={filtroTiposRecurso}
            aoAlterar={setFiltroTiposRecurso}
            rotuloTodos="Todos os tipos de recurso"
            ariaLabel="Filtrar por tipo de recurso geral"
            placeholderBusca="Buscar tipo..."
            multiplo
          />
        )}

        <Select
          valor={filtroStatus}
          aoAlterar={setFiltroStatus}
          opcoes={OPCOES_STATUS}
          valorTodos="todos"
          rotuloTodos="Todas as situações"
          ariaLabel="Filtrar por situação da reserva"
        />

        <CampoPeriodo
          inicio={periodo.inicio}
          fim={periodo.fim}
          aoAlterar={setPeriodo}
          ariaLabel="Filtrar por período"
        />
      </BarraFiltros>

      <AlertBanner mensagem={aviso} aoFechar={() => setAviso('')} />
      <AlertBanner tipo="erro" mensagem={erro} />

      <section className={styles.lista} aria-label="Minhas reservas" data-guia="minhas-reservas-lista">
        {carregando && <SkeletonListaItens variante="reserva" quantidade={6} rotulo="Carregando reservas..." />}

        {!carregando && ordenadas.length === 0 && (
          <p className={styles.vazio}>
            {filtrando
              ? 'Nenhuma reserva encontrada para os filtros aplicados.'
              : 'Você ainda não possui reservas cadastradas.'}
          </p>
        )}

        {ordenadas.map((reserva) => {
          const idRecorrencia = reserva.recorrencia?.id;
          const temSanfona = Boolean(idRecorrencia && reserva.ocorrencias?.length);
          const expandida = Boolean(temSanfona && recorrenciasExpandidas[idRecorrencia]);

          return (
            <div key={`${reserva.modalidade}-${reserva.id}`} className={styles.grupoReserva}>
              <CartaoReserva
                reserva={{
                  ...reserva,
                  descricao: nomeItem(reserva),
                }}
                modalidade={MODALIDADES[reserva.modalidade] || 'Reserva'}
                periodo={formatarPeriodoCartao(reserva)}
                mostrarStatus={true}
                mostrarDisponibilidadeRetirada={reserva.modalidade === 'veiculo'}
                aoClicar={() => setSelecionada(reserva)}
                expandido={expandida}
                aoAlternarExpansao={temSanfona ? () => alternarSanfona(idRecorrencia) : undefined}
              />

              {expandida && (
                <div className={styles.listaOcorrencias}>
                  {reserva.ocorrencias.map((ocorrencia) => {
                    const statusOcorrencia = statusReservaApresentado(ocorrencia);
                    const tipoOcorrencia = String(ocorrencia.tipo_reserva || '').toLowerCase();
                    const retornoEmOutroDia = ocorrencia.data_devolucao_prevista && ocorrencia.data_devolucao_prevista !== ocorrencia.data;
                    const horarioCurto = retornoEmOutroDia
                      ? `${String(ocorrencia.horario_inicio).slice(0, 5)} até ${formatarData(ocorrencia.data_devolucao_prevista)} ${String(ocorrencia.horario_fim).slice(0, 5)}`
                      : `${String(ocorrencia.horario_inicio).slice(0, 5)}–${String(ocorrencia.horario_fim).slice(0, 5)}`;

                    return (
                      <button
                        key={ocorrencia.id}
                        type="button"
                        className={styles.linhaOcorrencia}
                        data-tipo={tipoOcorrencia}
                        onClick={() => setSelecionada({ ...ocorrencia, ehOcorrenciaIndividual: true })}
                      >
                        <span
                          className={styles.barraStatusLinha}
                          data-status={statusOcorrencia}
                          data-tipo={tipoOcorrencia}
                          aria-hidden="true"
                        />
                        <span className={styles.conteudoLinhaOcorrencia}>
                          <span className={styles.dataLinhaOcorrencia}>
                            {formatarData(ocorrencia.data)}
                          </span>
                          <span className={styles.separadorLinha}>·</span>
                          <span className={styles.horarioLinhaOcorrencia}>
                            {horarioCurto}
                          </span>
                          <span className={styles.separadorLinha}>·</span>
                          <span className={styles.nomeLinhaOcorrencia}>
                            {ocorrencia.nome}
                          </span>
                          <span className={styles.areaLinhaOcorrencia}>
                            {nomeItem(ocorrencia)}
                          </span>
                        </span>
                        <span className={styles.badgeStatusLinha} data-status={statusOcorrencia}>
                          {SITUACAO_RESERVA_LABEL[statusOcorrencia] || ocorrencia.status}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </section>

      <Paginacao {...paginacao} />

      {selecionada && (
        <ModalDetalheReserva
          reserva={selecionada}
          modalidade={MODALIDADES[selecionada.modalidade] || 'Reserva'}
          item={nomeItem(selecionada)}
          responsavel={nomeResponsavel(selecionada)}
          periodo={formatarPeriodoCartao(selecionada)}
          exigeTermo={selecionada.modalidade === 'recurso_geral' && Boolean(recursoDaReserva(selecionada)?.tem_termo_de_responsabilidade)}
          aoAtualizarTermo={atualizarSituacaoTermo}
          conteudoExtra={selecionada.modalidade === 'veiculo' ? (
            <>
              {selecionada.fluxo_chefia && <TermoReserva statusReserva={selecionada.status} reservaId={selecionada.id} tipoDocumento="chefia" aoAtualizar={atualizarSituacaoTermo} />}
              <TermoReserva statusReserva={selecionada.status} reservaId={selecionada.id} modalidade="veiculo" tipoDocumento="retirada" ocultarIndisponivel aoAtualizar={atualizarSituacaoTermo}/>
              <TermoReserva statusReserva={selecionada.status} reservaId={selecionada.id} modalidade="veiculo" tipoDocumento="devolucao" ocultarIndisponivel aoAtualizar={atualizarSituacaoTermo}/>
            </>
          ) : null}
          detalhes={detalhesDaReserva(selecionada)}
          aoEditar={podeEditar(selecionada) ? () => abrirEdicao(selecionada) : undefined}
          aoCancelar={podeCancelar(selecionada) ? cancelarSelecionada : undefined}
          aoGerenciarRecorrencia={
            podeGerenciarRecorrencia(selecionada)
              ? () => abrirRecorrencia(selecionada)
              : undefined
          }
          motivoAcoesIndisponiveis={motivoIndisponivel(selecionada)}
          aoFechar={() => setSelecionada(null)}
        />
      )}

      {editando && (
        <ReservaRecursoGeralModal
          aberto
          tipo={editando.tipo}
          recursoInicial={editando.recurso}
          reservaEdicao={editando.reserva}
          aoFechar={() => setEditando(null)}
          aoReservar={salvarEdicao}
        />
      )}

      {editandoArea && (
        <ReservaAreaModal
          aberto
          areaInicial={null}
          usuario={usuario}
          reservaEdicao={editandoArea}
          aoFechar={() => setEditandoArea(null)}
          aoReservar={salvarEdicaoArea}
        />
      )}

      {editandoVeiculo && (
        <ReservaVeiculoModal
          aberto
          veiculoInicial={editandoVeiculo.veiculo}
          veiculos={veiculos}
          reservaEdicao={editandoVeiculo.reserva}
          aoFechar={() => setEditandoVeiculo(null)}
          aoReservar={salvarEdicaoVeiculo}
        />
      )}

      {recorrenciaGerenciada?.modalidade === 'area' && (
        <GerenciarRecorrenciaModal
          aberto
          recorrenciaId={recorrenciaGerenciada.id}
          areas={locaisRecorrencia?.areas}
          blocos={locaisRecorrencia?.blocos}
          aoFechar={() => setRecorrenciaGerenciada(null)}
          aoSalvar={() => concluirRecorrencia('Recorrência atualizada.')}
          aoCancelarRecorrencia={() => concluirRecorrencia('Recorrência cancelada.')}
        />
      )}

      {recorrenciaGerenciada?.modalidade === 'veiculo' && (
        <GerenciarRecorrenciaVeiculoModal
          aberto
          recorrenciaId={recorrenciaGerenciada.id}
          aoFechar={() => setRecorrenciaGerenciada(null)}
          aoSalvar={() => concluirRecorrencia('Recorrência atualizada.')}
          aoCancelarRecorrencia={() => concluirRecorrencia('Recorrência cancelada.')}
        />
      )}

      {recorrenciaGerenciada?.modalidade === 'recurso_geral' && (
        <GerenciarRecorrenciaRecursoGeralModal
          aberto
          recorrenciaId={recorrenciaGerenciada.id}
          aoFechar={() => setRecorrenciaGerenciada(null)}
          aoSalvar={() => concluirRecorrencia('Recorrência atualizada.')}
          aoCancelarRecorrencia={() => concluirRecorrencia('Recorrência cancelada.')}
        />
      )}
    </div>
  );
}

export default MinhasReservas;
