import { useEffect, useState } from "react";
import { Car, ChevronLeft, ChevronRight, Info, LayoutGrid, Repeat, UserRound } from "lucide-react";
import { useUsuario } from "../../hooks/useUsuario";
import {
  buscarDataAtual,
  cancelarReservaVeiculo,
  listarReservasVeiculosCalendario,
} from "../../services";
import { consultarTodasPaginas } from "../../services/paginacao";
import ModalDetalheReserva from "../ModalDetalheReserva/ModalDetalheReserva";
import ReservaVeiculoModal from "../ReservaVeiculo/ReservaVeiculoModal";
import GerenciarRecorrenciaVeiculoModal from "../RecorrenciaVeiculo/GerenciarRecorrenciaVeiculoModal";
import Select from "../Select/Select";
import AlertBanner from "../AlertBanner/AlertBanner";
import Tooltip from "../Tooltip/Tooltip";
import SkeletonGrade from "../Skeleton/SkeletonGrade";
import { diasDaSemana, horarioParaMinutos, somarDias } from "../../utils/data";
import { ehAdministrador, podeReservarVeiculo } from "../../utils/permissoes";
import { STATUS_RECURSO_LABEL } from "../../utils/statusRecurso";
import { mensagemDeErro } from "../../utils/erros";
import styles from "./CalendarioVeiculos.module.css";

const ALTURA_HORA = 56; // Altura das horas em pixels
const HORA_INICIO = 7;
const HORA_FIM = 24;
const MINUTOS_INICIO = HORA_INICIO * 60;
const MINUTOS_FIM = HORA_FIM * 60;
const MINUTOS_DIA = 24 * 60;
const ALTURA_MINIMA = 20;

const HORAS = Array.from({ length: HORA_FIM - HORA_INICIO }, (_, i) => HORA_INICIO + i);

const OPCOES_MODO = [
  { valor: "todos", rotulo: "Todos os veículos", Icone: LayoutGrid },
  { valor: "veiculo", rotulo: "Por veículo", Icone: Car },
];

const OPCOES_VISAO = [
  { valor: "dia", rotulo: "Dia" },
  { valor: "semana", rotulo: "Semana" },
];

const SITUACAO_POR_STATUS = {
  PENDENTE: "pendente",
  AGUARDANDO_TERMO: "pendente",
  CONFIRMADA: "confirmada",
  AGUARDANDO_TERMO_DEVOLUCAO: "confirmada",
};

// Mesmos status que o backend aceita editar/cancelar dentro do prazo (validar_gerenciamento).
const STATUS_ALTERAVEIS = ["PENDENTE", "AGUARDANDO_TERMO", "CONFIRMADA"];

function rotuloHora(hora) {
  return `${String(hora).padStart(2, "0")}:00`;
}

function rotuloDiaSemana(dataISO) {
  return new Date(`${dataISO}T12:00:00`).toLocaleDateString("pt-BR", {
    weekday: "short",
    day: "2-digit",
  });
}

// "2026-11-28" -> "sáb 28/11"
function rotuloDiaCurto(dataISO) {
  const data = new Date(`${dataISO}T12:00:00`);
  const semana = data.toLocaleDateString("pt-BR", { weekday: "short" }).replace(".", "");
  const diaMes = data.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" });

  return `${semana} ${diaMes}`;
}

function dataFormatada(dataISO) {
  return new Date(`${dataISO}T12:00:00`).toLocaleDateString("pt-BR");
}

function veiculoDisponivel(veiculo) {
  return veiculo.status === "ATIVO";
}

function rotuloVeiculo(veiculo) {
  return veiculo ? `${veiculo.nome} · ${veiculo.placa}` : "";
}

function ehVariosDias(reserva) {
  return reserva.data !== reserva.data_devolucao_prevista;
}

function horarioReserva(reserva) {
  const inicio = reserva.horario_inicio.slice(0, 5);
  const fim = reserva.horario_fim.slice(0, 5);

  if (!ehVariosDias(reserva)) return `${inicio}–${fim}`;
  return `${rotuloDiaCurto(reserva.data)} ${inicio} → ${rotuloDiaCurto(reserva.data_devolucao_prevista)} ${fim}`;
}

function segmentoNoDia(reserva, dia) {
  if (dia < reserva.data || dia > reserva.data_devolucao_prevista) return null;

  const inicio = dia === reserva.data ? horarioParaMinutos(reserva.horario_inicio) : 0;
  const fim = dia === reserva.data_devolucao_prevista
    ? horarioParaMinutos(reserva.horario_fim)
    : MINUTOS_DIA;

  let topo = Math.max(inicio, MINUTOS_INICIO);
  let base = Math.min(fim, MINUTOS_FIM);

  if (base <= topo) {
    const minutosMinimos = ALTURA_MINIMA * (60 / ALTURA_HORA);
    if (fim <= MINUTOS_INICIO) {
      topo = MINUTOS_INICIO;
      base = MINUTOS_INICIO + minutosMinimos;
    } else {
      topo = MINUTOS_FIM - minutosMinimos;
      base = MINUTOS_FIM;
    }
  }

  return {
    top: (topo - MINUTOS_INICIO) * (ALTURA_HORA / 60),
    altura: Math.max((base - topo) * (ALTURA_HORA / 60), ALTURA_MINIMA),
    continuaAntes: inicio < topo,
    continuaDepois: fim > base || dia < reserva.data_devolucao_prevista,
  };
}

function Toggle({ opcoes, valor, aoAlterar, ariaLabel }) {
  return (
    <div className="d-flex bg-light rounded-3 p-1 gap-1" role="group" aria-label={ariaLabel}>
      {opcoes.map(({ valor: valorOpcao, rotulo, Icone }) => (
        <button
          key={valorOpcao}
          type="button"
          aria-pressed={valor === valorOpcao}
          className={`btn btn-sm border-0 d-flex align-items-center gap-1 fw-semibold ${
            valor === valorOpcao ? "bg-white shadow-sm text-dark" : "text-secondary"
          }`}
          onClick={() => aoAlterar(valorOpcao)}
        >
          {Icone && <Icone size={13} />}
          {rotulo}
        </button>
      ))}
    </div>
  );
}

function CalendarioVeiculos() {
  const usuario = useUsuario();

  const [veiculos, setVeiculos] = useState([]);
  const [agora, setAgora] = useState(null);
  const [carregando, setCarregando] = useState(true);

  const [modo, setModo] = useState("todos");
  const [veiculoId, setVeiculoId] = useState("");
  const [data, setData] = useState("");
  const [visao, setVisao] = useState("dia");

  const [reservas, setReservas] = useState([]);
  const [recarregar, setRecarregar] = useState(0);

  const [reservaDetalhe, setReservaDetalhe] = useState(null);
  const [reservaEdicao, setReservaEdicao] = useState(null);
  const [novaReserva, setNovaReserva] = useState(null);
  const [recorrenciaGerenciada, setRecorrenciaGerenciada] = useState(null);

  const [aviso, setAviso] = useState("");
  const [erro, setErro] = useState("");

  const podeReservar = podeReservarVeiculo(usuario);

  useEffect(() => {
    async function carregarDados() {
      try {
        const [dadosVeiculos, dadosAgora] = await Promise.all([
          consultarTodasPaginas("/api/veiculos/"),
          buscarDataAtual(),
        ]);

        const ordenados = [...dadosVeiculos].sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
        const primeiroVeiculo = ordenados.find(veiculoDisponivel);

        setVeiculos(ordenados);
        setAgora(dadosAgora);
        setData(dadosAgora.data);
        setVeiculoId(String(primeiroVeiculo?.id ?? ""));
      } catch (falha) {
        console.error(falha);
        setErro("Não foi possível carregar o calendário de veículos.");
      } finally {
        setCarregando(false);
      }
    }

    carregarDados();
  }, []);

  useEffect(() => {
    if (!data) return;

    const dias = visao === "semana" ? diasDaSemana(data) : [data];
    let descartada = false;

    listarReservasVeiculosCalendario({ dataInicio: dias[0], dataFim: dias[dias.length - 1] })
      .then((lista) => {
        if (descartada) return;
        setReservas(lista);
        setErro("");
      })
      .catch((falha) => {
        if (!descartada) {
          setErro(mensagemDeErro(falha, "Não foi possível carregar as reservas do calendário."));
        }
      });

    return () => {
      descartada = true;
    };
  }, [data, visao, recarregar]);

  function alterarVisao(novaVisao) {
    setVisao(novaVisao);
    if (novaVisao === "semana") setModo("veiculo");
  }

  function alterarModo(novoModo) {
    setModo(novoModo);
    if (novoModo === "todos") setVisao("dia");
  }

  function navegarData(direcao) {
    setData((atual) => somarDias(atual, direcao * (visao === "semana" ? 7 : 1)));
  }

  // Veículo em manutenção ou inativo continua aparecendo enquanto tiver reservas no período,
  // para que elas possam ser consultadas e canceladas; só a criação fica bloqueada.
  const veiculosComReserva = new Set(reservas.map((reserva) => reserva.veiculo));
  const veiculosExibidos = veiculos.filter(
    (veiculo) =>
      veiculoDisponivel(veiculo) ||
      veiculosComReserva.has(veiculo.id) ||
      String(veiculo.id) === veiculoId
  );
  const opcoesVeiculo = veiculosExibidos.map((veiculo) => ({
    valor: veiculo.id,
    rotulo: rotuloVeiculo(veiculo),
  }));
  const veiculoSelecionado = veiculosExibidos.find((veiculo) => String(veiculo.id) === veiculoId);

  const colunas =
    visao === "semana"
      ? diasDaSemana(data).map((dia) => ({
          chave: dia,
          titulo: rotuloDiaSemana(dia),
          veiculo: veiculoSelecionado,
          data: dia,
        }))
      : (modo === "todos" ? veiculosExibidos : [veiculoSelecionado].filter(Boolean)).map(
          (veiculo) => ({
            chave: veiculo.id,
            titulo: veiculo.nome,
            veiculo,
            data,
          })
        );

  function reservasDaColuna(coluna) {
    return reservas
      .filter((reserva) => reserva.veiculo === coluna.veiculo?.id)
      .map((reserva) => ({ reserva, segmento: segmentoNoDia(reserva, coluna.data) }))
      .filter(({ segmento }) => segmento);
  }

  function slotLiberado(veiculo, dataSlot, hora) {
    if (!podeReservar || !veiculoDisponivel(veiculo)) return false;

    return `${dataSlot} ${rotuloHora(hora)}` > `${agora.data} ${agora.hora}`;
  }

  function ehResponsavelOuAdmin(reserva) {
    return String(reserva.usuario) === String(usuario?.id) || ehAdministrador(usuario);
  }

  function podeAlterar(reserva) {
    if (!ehResponsavelOuAdmin(reserva) || !STATUS_ALTERAVEIS.includes(reserva.status)) return false;
    if (ehAdministrador(usuario)) return true;

    const inicio = new Date(`${reserva.data}T${reserva.horario_inicio}`);
    return new Date() <= new Date(inicio.getTime() - 60 * 60 * 1000);
  }

  function motivoIndisponivel(reserva) {
    if (!ehResponsavelOuAdmin(reserva) || podeAlterar(reserva)) return undefined;
    if (!STATUS_ALTERAVEIS.includes(reserva.status)) {
      return "Esta reserva não pode mais ser alterada pelo calendário.";
    }
    return "O prazo para editar ou cancelar encerrou uma hora antes da retirada.";
  }

  function veiculoDaReserva(reserva) {
    return (
      veiculos.find((veiculo) => veiculo.id === reserva.veiculo) || reserva.veiculo_detalhe || null
    );
  }

  function atualizarGrade(mensagem) {
    setAviso(mensagem);
    setRecarregar((contador) => contador + 1);
  }

  async function cancelarDetalhe() {
    await cancelarReservaVeiculo(reservaDetalhe.id);

    setReservaDetalhe(null);
    atualizarGrade("Reserva cancelada.");
  }

  function abrirEdicao(reserva) {
    setReservaDetalhe(null);
    setReservaEdicao(reserva);
  }

  function abrirRecorrencia(reserva) {
    setReservaDetalhe(null);
    setRecorrenciaGerenciada(reserva.recorrencia.id);
  }

  if (carregando) {
    return (
      <SkeletonGrade
        comBarra
        linhas={10}
        rotulo="Carregando calendário de veículos..."
        className={`${styles.pagina} overflow-hidden`}
      />
    );
  }

  if (!agora) {
    return <AlertBanner tipo="erro" mensagem={erro} className="m-3 m-md-4" />;
  }

  return (
    <div className={styles.pagina}>
      <div className="d-flex flex-wrap align-items-center gap-2 bg-white border-bottom px-3 px-md-4 py-3 flex-shrink-0">
        <div className="d-flex align-items-center gap-1">
          <Tooltip texto={visao === "semana" ? "Semana anterior" : "Dia anterior"}>
            <button
              type="button"
              className={styles.botaoNavData}
              aria-label={visao === "semana" ? "Semana anterior" : "Dia anterior"}
              onClick={() => navegarData(-1)}
            >
              <ChevronLeft size={16} />
            </button>
          </Tooltip>

          <input
            type="date"
            className={styles.campoData}
            aria-label="Data"
            value={data}
            onChange={(evento) => evento.target.value && setData(evento.target.value)}
          />

          <Tooltip texto={visao === "semana" ? "Próxima semana" : "Próximo dia"}>
            <button
              type="button"
              className={styles.botaoNavData}
              aria-label={visao === "semana" ? "Próxima semana" : "Próximo dia"}
              onClick={() => navegarData(1)}
            >
              <ChevronRight size={16} />
            </button>
          </Tooltip>
        </div>

        <div className="flex-grow-1" />

        <Toggle
          opcoes={OPCOES_MODO}
          valor={modo}
          aoAlterar={alterarModo}
          ariaLabel="Modo de visualização"
        />

        {modo === "veiculo" && (
          <Select
            valor={veiculoId}
            aoAlterar={setVeiculoId}
            opcoes={opcoesVeiculo}
            ariaLabel="Veículo"
            filtro
          />
        )}

        <Toggle
          opcoes={OPCOES_VISAO}
          valor={visao}
          aoAlterar={alterarVisao}
          ariaLabel="Período"
        />
      </div>

      <div className="d-flex flex-wrap align-items-center column-gap-4 row-gap-1 bg-white border-bottom px-3 px-md-4 py-2 flex-shrink-0">
        <span className="d-flex align-items-center gap-2 small text-secondary fw-medium">
          <span className={styles.legendaCor} data-situacao="confirmada" />
          Reserva confirmada
        </span>
        <span className="d-flex align-items-center gap-2 small text-secondary fw-medium">
          <span className={styles.legendaCor} data-situacao="pendente" />
          Reserva pendente (aguardando aprovação ou termo)
        </span>
        {podeReservar && (
          <span className="small text-muted ms-auto d-none d-md-block">
            Clique em um horário vazio para solicitar uma reserva
          </span>
        )}
      </div>

      <AlertBanner mensagem={aviso} aoFechar={() => setAviso("")} className="mx-3 mx-md-4 my-3 flex-shrink-0" />

      <AlertBanner tipo="erro" mensagem={erro} className="mx-3 mx-md-4 my-3 flex-shrink-0" />

      <div className={styles.grade}>
        <div className={styles.conteudoGrade}>
          <div className={`${styles.linhaCabecalho} position-sticky top-0`} style={{ zIndex: 12 }}>
            <div className={styles.cantoHoras} />

            {colunas.map((coluna) => (
              <div key={coluna.chave} className={`${styles.coluna} ${styles.cabecalhoColuna}`}>
                <p className="fs-6 fw-bold text-secondary-emphasis text-capitalize mb-0">
                  {coluna.titulo}
                </p>
                {coluna.veiculo && (
                  <p className="small text-muted mb-0">
                    {coluna.veiculo.placa} · {coluna.veiculo.capacidade} lugares
                  </p>
                )}
                {coluna.veiculo && !veiculoDisponivel(coluna.veiculo) && (
                  <span className="badge rounded-pill bg-warning-subtle text-warning-emphasis mt-1">
                    {STATUS_RECURSO_LABEL[coluna.veiculo.status] || coluna.veiculo.status} · sem novas reservas
                  </span>
                )}
              </div>
            ))}

            {colunas.length === 0 && (
              <div className="small text-muted px-3 py-2">Nenhum veículo ativo.</div>
            )}
          </div>

          <div className={styles.corpo}>
            <div className={styles.colunaHoras}>
              {HORAS.map((hora) => (
                <div key={hora} className={styles.hora} style={{ height: ALTURA_HORA }}>
                  {rotuloHora(hora)}
                </div>
              ))}
            </div>

            {colunas.map((coluna) => {
              const { veiculo } = coluna;
              if (!veiculo) return null;

              return (
                <div
                  key={coluna.chave}
                  className={styles.coluna}
                  style={{ minHeight: (HORA_FIM - HORA_INICIO) * ALTURA_HORA }}
                >
                  {HORAS.map((hora, indice) => {
                    const liberado = slotLiberado(veiculo, coluna.data, hora);

                    return (
                      <button
                        key={hora}
                        type="button"
                        className={`${styles.slot} d-flex align-items-center justify-content-center`}
                        style={{ top: indice * ALTURA_HORA, height: ALTURA_HORA }}
                        disabled={!liberado}
                        aria-label={`Reservar ${veiculo.nome} em ${coluna.data} às ${rotuloHora(hora)}`}
                        onClick={() =>
                          setNovaReserva({ veiculo, data: coluna.data, horario: rotuloHora(hora) })
                        }
                      >
                        {liberado && <span className={styles.slotRotulo}>+ {rotuloHora(hora)}</span>}
                      </button>
                    );
                  })}

                  {reservasDaColuna(coluna).map(({ reserva, segmento }) => {
                    const { altura } = segmento;
                    const horario = horarioReserva(reserva);
                    const atributos = {
                      "data-situacao": SITUACAO_POR_STATUS[reserva.status] || "pendente",
                      "data-continua-antes": segmento.continuaAntes,
                      "data-continua-depois": segmento.continuaDepois,
                      style: { top: segmento.top + 1, height: altura - 2 },
                    };

                    // A API só manda os detalhes ao responsável e ao admin; para os demais é só ocupação.
                    if (!ehResponsavelOuAdmin(reserva)) {
                      return (
                        <div
                          key={`${reserva.id}-${coluna.data}`}
                          className={styles.reserva}
                          title={`Veículo reservado\n${horario}`}
                          {...atributos}
                        >
                          <span className={styles.reservaTitulo}>Veículo reservado</span>
                          {altura > 28 && <span className={styles.reservaDetalhe}>{horario}</span>}
                        </div>
                      );
                    }

                    const responsavel = reserva.usuario_detalhe?.nome;
                    const textoTooltip = [
                      reserva.nome,
                      horario,
                      responsavel,
                      reserva.destino && `Destino: ${reserva.destino}`,
                    ].filter(Boolean).join("\n");

                    return (
                      <button
                        key={`${reserva.id}-${coluna.data}`}
                        type="button"
                        className={`${styles.reserva} ${reserva.recorrencia ? styles.recorrente : ""}`}
                        title={textoTooltip}
                        onClick={() => setReservaDetalhe(reserva)}
                        {...atributos}
                      >
                        {reserva.recorrencia && (
                          <Tooltip texto="Reserva recorrente">
                            <span
                              className={styles.iconeRecorrencia}
                              role="img"
                              aria-label="Reserva recorrente"
                            >
                              <Repeat size={14} />
                            </span>
                          </Tooltip>
                        )}
                        <span className={styles.reservaTitulo}>{reserva.nome}</span>
                        {altura > 28 && <span className={styles.reservaDetalhe}>{horario}</span>}
                        {altura > 42 && responsavel && (
                          <span className={styles.reservaDetalhe} style={{ textTransform: "capitalize" }}>
                            {responsavel}
                          </span>
                        )}
                        {altura > 56 && reserva.destino && (
                          <span className={styles.reservaDetalhe}>{reserva.destino}</span>
                        )}
                      </button>
                    );
                  })}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {reservaDetalhe && (
        <ModalDetalheReserva
          reserva={reservaDetalhe}
          modalidade="Veículo"
          item={rotuloVeiculo(veiculoDaReserva(reservaDetalhe)) || `Veículo #${reservaDetalhe.veiculo}`}
          responsavel={reservaDetalhe.usuario_detalhe?.nome || "Não informado"}
          periodo={
            ehVariosDias(reservaDetalhe)
              ? `${dataFormatada(reservaDetalhe.data)} · ${reservaDetalhe.horario_inicio.slice(0, 5)} até ${dataFormatada(reservaDetalhe.data_devolucao_prevista)} · ${reservaDetalhe.horario_fim.slice(0, 5)}`
              : undefined
          }
          detalhes={[
            { rotulo: "Finalidade", valor: reservaDetalhe.finalidade, icone: Info },
            {
              rotulo: "Destino e ocupantes",
              valor: `${reservaDetalhe.destino} · ${reservaDetalhe.quantidade_passageiros} ocupante(s), incluindo motorista`,
              icone: UserRound,
            },
            { rotulo: "Observações", valor: reservaDetalhe.descricao || "Nenhuma" },
          ]}
          aoEditar={podeAlterar(reservaDetalhe) ? () => abrirEdicao(reservaDetalhe) : undefined}
          aoCancelar={podeAlterar(reservaDetalhe) ? cancelarDetalhe : undefined}
          aoGerenciarRecorrencia={
            podeAlterar(reservaDetalhe) && reservaDetalhe.recorrencia
              ? () => abrirRecorrencia(reservaDetalhe)
              : undefined
          }
          motivoAcoesIndisponiveis={motivoIndisponivel(reservaDetalhe)}
          aoFechar={() => setReservaDetalhe(null)}
        />
      )}

      {novaReserva && (
        <ReservaVeiculoModal
          aberto
          veiculoInicial={novaReserva.veiculo}
          dataInicial={novaReserva.data}
          horarioInicial={novaReserva.horario}
          aoFechar={() => setNovaReserva(null)}
          aoReservar={() => {
            setNovaReserva(null);
            atualizarGrade("Solicitação de reserva enviada. Ela aparece como pendente até a aprovação.");
          }}
        />
      )}

      {reservaEdicao && (
        <ReservaVeiculoModal
          aberto
          veiculoInicial={veiculoDaReserva(reservaEdicao)}
          reservaEdicao={reservaEdicao}
          aoFechar={() => setReservaEdicao(null)}
          aoReservar={() => {
            setReservaEdicao(null);
            atualizarGrade("Reserva atualizada.");
          }}
        />
      )}

      {recorrenciaGerenciada && (
        <GerenciarRecorrenciaVeiculoModal
          aberto
          recorrenciaId={recorrenciaGerenciada}
          aoFechar={() => setRecorrenciaGerenciada(null)}
          aoSalvar={() => {
            setRecorrenciaGerenciada(null);
            atualizarGrade("Recorrência atualizada.");
          }}
          aoCancelarRecorrencia={() => {
            setRecorrenciaGerenciada(null);
            atualizarGrade("Recorrência cancelada.");
          }}
        />
      )}
    </div>
  );
}

export default CalendarioVeiculos;
