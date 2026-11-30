import { useEffect, useState } from "react";
import Paginacao from '../../components/Administracao/Paginacao/Paginacao';
import { Link, useNavigate } from "react-router-dom";
import { useUsuario } from "../../hooks/useUsuario";
import {
  configuracaoNotificacao,
  notificacaoAbreSolicitacao,
} from "../../utils/notificacoes";
import { Check, Settings } from "lucide-react";
import { podeConfigurarNotificacoes } from "../../utils/permissoes";

import ModalNotificacao from "../../components/Notificacoes/ModalNotificacao";
import AlertBanner from "../../components/AlertBanner/AlertBanner";
import Select from "../../components/Select/Select";

import styles from "./Notificacoes.module.css";

import { useNotificacoes } from "../../hooks/useNotificacoes";
import SkeletonListaItens from "../../components/Skeleton/SkeletonListaItens";

const OPCOES_LEITURA = [
  { valor: "false", rotulo: "Não lidas" },
  { valor: "true", rotulo: "Lidas" },
];

function formatarTempo(dataHora) {
  if (!dataHora) return "";

  const data = new Date(dataHora);
  const agora = new Date();

  const minutos = Math.max(
    0,
    Math.floor((agora - data) / 60000)
  );

  if (minutos < 1) {
    return "Agora";
  }

  if (minutos < 60) {
    return `${minutos} min atrás`;
  }

  const horas = Math.floor(minutos / 60);

  if (horas < 24) {
    return `${horas} ${
      horas === 1 ? "hora" : "horas"
    } atrás`;
  }

  const dias = Math.floor(horas / 24);

  if (dias < 30) {
    return `${dias} ${
      dias === 1 ? "dia" : "dias"
    } atrás`;
  }

  return data.toLocaleDateString("pt-BR");
}

function Notificacoes() {
  const navigate = useNavigate();
  const usuario = useUsuario();

  const [selecionada, setSelecionada] =
    useState(null);

  const {
    notificacoes,
    naoLidas,
    carregando,
    erro,
    marcarComoLida,
    marcarTodasComoLidas,
    filtroLida,
    mudarFiltroLida,
    limparFiltroLida,
    paginacao,
  } = useNotificacoes();

  useEffect(() => limparFiltroLida, [limparFiltroLida]);

  const [erroMarcarTodas, setErroMarcarTodas] = useState('');

  async function marcarTodas() {
    try {
      setErroMarcarTodas('');
      await marcarTodasComoLidas();
    } catch (falha) {
      console.error(falha);
      setErroMarcarTodas('Não foi possível marcar as notificações como lidas.');
    }
  }

  async function abrirNotificacao(notificacao) {
    let atualizada = notificacao;

    if (!notificacao.lida) {
      try {
        atualizada =
          await marcarComoLida(
            notificacao.id
          );
      } catch (falha) {
        console.error(falha);
      }
    }

  if (
    notificacaoAbreSolicitacao(
      atualizada,
      usuario
    )
  ) {
    navigate("/admin", {
      state: {
        aba: "solicitacoes",
        solicitacaoInicial: {
          id: atualizada.reserva.id,
          modalidade:
            atualizada.reserva.modalidade,
          termo_tipo:
            atualizada.termo_tipo ||
            "responsabilidade",
        },
      },
    });

    return;
  }

    setSelecionada(atualizada);
  }

  return (
    <section className={styles.pagina}>
      <div className={styles.container}>
        <header className={styles.cabecalho}>
          <div>
            <h2>Notificações</h2>

            <span>
              {naoLidas}{" "}
              {naoLidas === 1
                ? "não lida"
                : "não lidas"}
            </span>
          </div>

          <div className={styles.acoesCabecalho}>
            {naoLidas > 0 && (
              <button
                type="button"
                className={styles.marcarTodas}
                onClick={marcarTodas}
              >
                <Check size={15} />

                Marcar todas como lidas
              </button>
            )}

            {podeConfigurarNotificacoes(usuario) && (
              <Link to="/notificacoes/configuracoes" className={styles.marcarTodas}>
                <Settings size={15} aria-hidden="true" />
                Configurar
              </Link>
            )}
          </div>
        </header>

        <div className={styles.filtros}>
          <Select
            valor={filtroLida}
            aoAlterar={mudarFiltroLida}
            opcoes={OPCOES_LEITURA}
            valorTodos=""
            rotuloTodos="Todas"
            ariaLabel="Filtrar notificações por leitura"
          />
        </div>

        <AlertBanner tipo="erro" mensagem={erroMarcarTodas} aoFechar={() => setErroMarcarTodas('')} />

        <AlertBanner tipo="erro" mensagem={erro} />


        {carregando ? (
          <SkeletonListaItens variante="notificacao" espaco={9} rotulo="Carregando notificações..." />
        ) : notificacoes.length === 0 ? (
          <p className={styles.estado}>
            {filtroLida
              ? "Nenhuma notificação encontrada para o filtro selecionado."
              : "Nenhuma notificação por enquanto."}
          </p>
        ) : (
          <div className={styles.lista}>
            {notificacoes.map((notificacao) => {
              const { Icone, classe } =
                configuracaoNotificacao(
                  notificacao.tipo
                );

              return (
                <button
                  key={notificacao.id}
                  type="button"
                  className={`${styles.card} ${
                    !notificacao.lida
                      ? styles.naoLida
                      : ""
                  }`}
                  onClick={() =>
                    abrirNotificacao(notificacao)
                  }
                >
                  <span
                    className={`${styles.icone} ${styles[classe]}`}
                  >
                    <Icone size={17} />
                  </span>

                  <span className={styles.conteudo}>
                    <strong>
                      {notificacao.titulo}
                    </strong>

                    <span>
                      {notificacao.mensagem}
                    </span>

                    <small>
                      {formatarTempo(
                        notificacao.criada_em
                      )}
                    </small>
                  </span>

                  {!notificacao.lida && (
                    <span
                      className={styles.indicador}
                    />
                  )}
                </button>
              );
            })}
          </div>
        )}
      </div>


      <Paginacao {...paginacao} />
      <ModalNotificacao
        notificacao={selecionada}
        aoFechar={() => setSelecionada(null)}
      />
    </section>
  );
}


export default Notificacoes;
