import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Overlay, Popover } from 'react-bootstrap';
import { X } from 'lucide-react';
import Botao from '../Botao/Botao';
import { GUIAS } from '../../config/guias';
import { useGuiasStore } from '../../store/guiasStore';
import { useUsuario } from '../../hooks/useUsuario';
import styles from './Guia.module.css';

const CONFIG_POPPER = {
  strategy: 'fixed',
  modifiers: [
    { name: 'offset', options: { offset: [0, 12] } },
    // altAxis + tether false: com elementos muito grandes (ex.: a agenda do calendário),
    // o balão fica dentro da tela por cima do elemento em vez de ser cortado.
    { name: 'preventOverflow', options: { boundary: 'viewport', padding: 8, altAxis: true, tether: false } },
  ],
};

function elementoVisivel(alvo) {
  const seletores = Array.isArray(alvo) ? alvo : [alvo];
  for (const seletor of seletores) {
    let elementos;
    try {
      elementos = [...document.querySelectorAll(seletor)];
    } catch {
      // Navegador antigo sem suporte ao seletor (ex.: :has): tenta o próximo da lista.
      continue;
    }
    const elemento = elementos.find((item) => item.getClientRects().length > 0);
    if (elemento) return elemento;
  }
  return null;
}

// Procura, a partir de "inicio", o próximo passo (direcao 1) ou o anterior (direcao -1)
// cujo elemento está na tela. Passos sem elemento visível são pulados.
function localizarPasso(passos, inicio, direcao) {
  const disponiveis = passos
    .map((passo, indice) => ({ ...passo, indice, elemento: elementoVisivel(passo.alvo) }))
    .filter((passo) => passo.elemento);

  const encontrado = direcao > 0
    ? disponiveis.find((passo) => passo.indice >= inicio)
    : disponiveis.findLast((passo) => passo.indice <= inicio);

  if (!encontrado) return null;

  return {
    ...encontrado,
    numero: disponiveis.indexOf(encontrado) + 1,
    total: disponiveis.length,
  };
}

/*
 * Guia de uso (tour) da tela: balões que apontam para cada parte da tela, um de cada vez.
 * Fica montado uma vez no MainLayout e mostra o guia ativo do guiasStore.
 * Os passos ficam em config/guias.js.
 */
function Guia() {
  const usuario = useUsuario();
  const ativo = useGuiasStore((estado) => estado.ativo);
  const concluirGuia = useGuiasStore((estado) => estado.concluir);
  // Guia que já estava salvo no backend (reaberto pelo "?") não precisa ser registrado de novo.
  const jaRegistrado = Boolean(usuario?.guias_vistos?.includes(ativo));
  const concluir = useCallback(() => concluirGuia(jaRegistrado), [concluirGuia, jaRegistrado]);
  const [passo, setPasso] = useState(null);
  const [ativoAnterior, setAtivoAnterior] = useState(ativo);
  const [elementoVisivel, setElementoVisivel] = useState(true);
  const [retangulo, setRetangulo] = useState(null);
  const conteudoRef = useRef(null);
  const tituloId = useId();

  // Trocou o guia (ou reabriu o mesmo): descarta o passo anterior (padrão do React para resetar estado por prop).
  if (ativo !== ativoAnterior) {
    setAtivoAnterior(ativo);
    setPasso(null);
  }

  const passos = GUIAS[ativo] || [];

  // Ao abrir um guia, espera o próximo quadro para a tela estar desenhada e vai para o 1º passo.
  useEffect(() => {
    if (!ativo) return;
    const quadro = requestAnimationFrame(() => {
      const primeiro = localizarPasso(GUIAS[ativo] || [], 0, 1);
      if (primeiro) setPasso({ ...primeiro, guia: ativo });
      else concluir();
    });
    return () => cancelAnimationFrame(quadro);
  }, [ativo, concluir]);

  const passoAtual = passo?.guia === ativo ? passo : null;
  const elemento = passoAtual?.elemento;

  // Destaca o elemento do passo, rola até ele e leva o foco para o balão.
  // O ResizeObserver avisa se o elemento sumir da tela (ex.: o modal mostrou a
  // confirmação "Deseja mesmo sair?"), para o balão não ficar flutuando por cima.
  // A posição do elemento é medida de novo ao rolar ou redimensionar, para o recorte acompanhar.
  useEffect(() => {
    if (!elemento) return;

    function medir() {
      const { top, left, width, height } = elemento.getBoundingClientRect();
      setRetangulo({ top, left, width, height });
    }

    elemento.setAttribute('data-guia-destaque', '');
    elemento.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    const quadro = requestAnimationFrame(() => {
      [...(conteudoRef.current?.querySelectorAll('button') || [])].at(-1)?.focus({ preventScroll: true });
    });
    const observador = new ResizeObserver(() => {
      setElementoVisivel(elemento.isConnected && elemento.getClientRects().length > 0);
      medir();
    });
    observador.observe(elemento);
    window.addEventListener('scroll', medir, true);
    window.addEventListener('resize', medir);
    return () => {
      cancelAnimationFrame(quadro);
      observador.disconnect();
      window.removeEventListener('scroll', medir, true);
      window.removeEventListener('resize', medir);
      elemento.removeAttribute('data-guia-destaque');
    };
  }, [elemento]);

  const guiaNaTela = Boolean(passoAtual && elementoVisivel);

  // Enquanto o guia está na tela, o teclado fica com ele: Esc fecha só o guia (não o modal
  // por baixo) e o Tab não sai dos botões do balão. Escuta na captura da window para agir
  // antes dos outros atalhos (modal, cabeçalho).
  useEffect(() => {
    if (!guiaNaTela) return;

    function aoPressionar(evento) {
      if (evento.key === 'Escape') {
        evento.preventDefault();
        evento.stopPropagation();
        concluir();
        return;
      }

      if (evento.key !== 'Tab') return;
      evento.preventDefault();
      evento.stopPropagation();
      const botoes = [...(conteudoRef.current?.querySelectorAll('button') || [])];
      if (!botoes.length) return;
      const atual = botoes.indexOf(document.activeElement);
      const proximo = atual === -1
        ? 0
        : (atual + (evento.shiftKey ? -1 : 1) + botoes.length) % botoes.length;
      botoes[proximo].focus();
    }

    window.addEventListener('keydown', aoPressionar, true);
    return () => window.removeEventListener('keydown', aoPressionar, true);
  }, [guiaNaTela, concluir]);

  if (!passoAtual || !elementoVisivel) return null;

  const ultimo = passoAtual.numero === passoAtual.total;

  function avancar() {
    const proximo = localizarPasso(passos, passoAtual.indice + 1, 1);
    if (proximo) setPasso({ ...proximo, guia: ativo });
    else concluir();
  }

  function voltar() {
    const anterior = localizarPasso(passos, passoAtual.indice - 1, -1);
    if (anterior) setPasso({ ...anterior, guia: ativo });
  }

  const container = elemento.closest('[role="dialog"]') || document.body;
  const folga = 6;

  return (
    <>
      {/* Trava a tela (só o balão recebe cliques), escurece e deixa o elemento do passo em destaque. */}
      {retangulo && createPortal(
        <>
          {/* preventDefault no mousedown: clicar fora não tira o foco do balão */}
          <div className={styles.bloqueio} onMouseDown={(evento) => evento.preventDefault()} aria-hidden="true" />
          <div
            className={styles.recorte}
            style={{
              top: retangulo.top - folga,
              left: retangulo.left - folga,
              width: retangulo.width + folga * 2,
              height: retangulo.height + folga * 2,
            }}
            aria-hidden="true"
          />
        </>,
        container
      )}

      <Overlay
        show
        target={elemento}
        placement={passoAtual.posicao || 'bottom'}
        container={container}
        popperConfig={CONFIG_POPPER}
        flip
        transition={false}
      >
        <Popover
          id={`guia-${ativo}`}
          className={styles.balao}
          role="dialog"
          aria-labelledby={tituloId}
        >
          <Popover.Body className={styles.corpo}>
            <div ref={conteudoRef}>
              <div className={styles.topo}>
                <span className={styles.contador}>
                  Passo {passoAtual.numero} de {passoAtual.total}
                </span>
                <button
                  type="button"
                  className={styles.fechar}
                  onClick={concluir}
                  aria-label="Fechar guia"
                >
                  <X size={14} aria-hidden="true" />
                </button>
              </div>

              <h3 id={tituloId} className={styles.titulo}>{passoAtual.titulo}</h3>
              <p className={styles.texto}>{passoAtual.texto}</p>

              <div className={styles.acoes}>
                {!ultimo && (
                  <button type="button" className={styles.pular} onClick={concluir}>
                    Pular guia
                  </button>
                )}

                <div className={styles.navegacao}>
                  {passoAtual.numero > 1 && (
                    <Botao titulo="Voltar" estilo="secundario" tamanhoFonte="13px" aoClicar={voltar} />
                  )}
                  <Botao titulo={ultimo ? 'Concluir' : 'Próximo'} tamanhoFonte="13px" aoClicar={avancar} />
                </div>
              </div>
            </div>
          </Popover.Body>
        </Popover>
      </Overlay>
    </>
  );
}

export default Guia;
