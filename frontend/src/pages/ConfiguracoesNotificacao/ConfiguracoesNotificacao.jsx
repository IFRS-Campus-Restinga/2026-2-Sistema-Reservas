import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Form } from 'react-bootstrap';
import { ArrowLeft } from 'lucide-react';
import AlertBanner from '../../components/AlertBanner/AlertBanner';
import Botao from '../../components/Botao/Botao';
import SkeletonListaItens from '../../components/Skeleton/SkeletonListaItens';
import {
  buscarPreferenciasNotificacao,
  salvarPreferenciasNotificacao,
} from '../../services/preferenciasNotificacao';
import styles from './ConfiguracoesNotificacao.module.css';

// Junta os tipos por categoria, mantendo a ordem que vem da API.
function agruparPorCategoria(preferencias) {
  const grupos = [];
  for (const preferencia of preferencias) {
    let grupo = grupos.find((item) => item.categoria === preferencia.categoria);
    if (!grupo) {
      grupo = { categoria: preferencia.categoria, itens: [] };
      grupos.push(grupo);
    }
    grupo.itens.push(preferencia);
  }
  return grupos;
}

// Explica por que um interruptor não pode ser desligado.
function textoObrigatoria(item) {
  if (item.obrigatoria && item.email_obrigatorio) return 'Obrigatória no sistema e por e-mail: envolve a sua reserva.';
  if (item.obrigatoria) return 'Obrigatória no sistema: envolve prazos da sua reserva.';
  if (item.email_obrigatorio) return 'E-mail obrigatório: envolve a sua reserva.';
  return '';
}

function mudou(original, atual) {
  return original.no_sistema !== atual.no_sistema || original.por_email !== atual.por_email;
}

function ConfiguracoesNotificacao() {
  const [salvas, setSalvas] = useState([]);
  const [editadas, setEditadas] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [envioEmailDisponivel, setEnvioEmailDisponivel] = useState(false);

  function aplicarResposta(dados) {
    setSalvas(dados.preferencias);
    setEditadas(dados.preferencias);
    setEnvioEmailDisponivel(Boolean(dados.envio_email_disponivel));
  }

  useEffect(() => {
    const controle = new AbortController();
    buscarPreferenciasNotificacao(controle.signal)
      .then(aplicarResposta)
      .catch((falha) => {
        if (falha.name !== 'AbortError') setErro(falha.message);
      })
      .finally(() => {
        if (!controle.signal.aborted) setCarregando(false);
      });
    return () => controle.abort();
  }, []);

  const alteradas = editadas.filter((atual, indice) => salvas[indice] && mudou(salvas[indice], atual));

  function alternar(tipo, campo, valor) {
    setSucesso('');
    setEditadas((atuais) => atuais.map((item) => (item.tipo === tipo ? { ...item, [campo]: valor } : item)));
  }

  async function salvar() {
    setSalvando(true);
    setErro('');
    setSucesso('');
    try {
      const dados = await salvarPreferenciasNotificacao(
        alteradas.map(({ tipo, no_sistema, por_email }) => ({ tipo, no_sistema, por_email }))
      );
      aplicarResposta(dados);
      setSucesso('Configurações salvas. Elas valem para as próximas notificações.');
    } catch (falha) {
      setErro(falha.message);
    } finally {
      setSalvando(false);
    }
  }

  return (
    <section className={styles.pagina}>
      <div className={styles.container}>
        <Link to="/notificacoes" className={styles.voltar}>
          <ArrowLeft size={15} aria-hidden="true" />
          Voltar para notificações
        </Link>

        <header className={styles.cabecalho}>
          <h2>Configurar notificações</h2>
          <p>
            Escolha quais avisos você quer receber. Desligar um tipo vale para as próximas
            notificações: as que você já recebeu continuam na lista.
          </p>
        </header>

        {!carregando && !envioEmailDisponivel && (
          <p className={styles.avisoEmail}>
            O envio por e-mail está desativado no momento. Por enquanto, os avisos chegam só aqui no sistema.
          </p>
        )}

        <AlertBanner tipo="erro" mensagem={erro} aoFechar={() => setErro('')} className="mb-3" />
        <AlertBanner mensagem={sucesso} aoFechar={() => setSucesso('')} className="mb-3" />

        {carregando ? (
          <SkeletonListaItens variante="notificacao" espaco={9} rotulo="Carregando configurações..." />
        ) : (
          agruparPorCategoria(editadas).map((grupo) => (
            <section key={grupo.categoria} className={styles.grupo} aria-label={grupo.categoria}>
              <div className={styles.cabecalhoGrupo}>
                <h3>{grupo.categoria}</h3>
                <span>No sistema</span>
                <span>E-mail</span>
              </div>

              {grupo.itens.map((item) => (
                <div key={item.tipo} className={styles.linha}>
                  <div className={styles.texto}>
                    <strong>{item.rotulo}</strong>
                    <span>{item.descricao}</span>
                    {textoObrigatoria(item) && (
                      <span className={styles.obrigatoria}>{textoObrigatoria(item)}</span>
                    )}
                  </div>
                  <Form.Check
                    type="switch"
                    id={`${item.tipo}-sistema`}
                    className={styles.alternador}
                    checked={item.no_sistema}
                    onChange={(evento) => alternar(item.tipo, 'no_sistema', evento.target.checked)}
                    aria-label={`${item.rotulo}: receber no sistema`}
                    disabled={salvando || item.obrigatoria}
                  />
                  <Form.Check
                    type="switch"
                    id={`${item.tipo}-email`}
                    className={styles.alternador}
                    checked={item.por_email}
                    onChange={(evento) => alternar(item.tipo, 'por_email', evento.target.checked)}
                    aria-label={`${item.rotulo}: receber por e-mail`}
                    title={envioEmailDisponivel ? undefined : 'Envio de e-mail desativado'}
                    disabled={salvando || !envioEmailDisponivel || item.email_obrigatorio}
                  />
                </div>
              ))}
            </section>
          ))
        )}

        {!carregando && editadas.length > 0 && (
          <div className={styles.rodape}>
            <Botao
              titulo="Descartar alterações"
              estilo="secundario"
              aoClicar={() => setEditadas(salvas)}
              desabilitado={!alteradas.length || salvando}
            />
            <Botao
              titulo={salvando ? 'Salvando...' : 'Salvar'}
              aoClicar={salvar}
              desabilitado={!alteradas.length || salvando}
            />
          </div>
        )}
      </div>
    </section>
  );
}

export default ConfiguracoesNotificacao;
