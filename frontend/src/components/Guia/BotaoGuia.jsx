import { CircleHelp } from 'lucide-react';
import Tooltip from '../Tooltip/Tooltip';
import { useGuiasStore } from '../../store/guiasStore';
import styles from './Guia.module.css';

/*
 * Abre o guia de uso de uma tela.
 * - guia: id do guia (config/guias.js)
 * - rotulo: texto do botão (com comTexto) ou da dica no hover (só ícone)
 * - comTexto: mostra o rótulo ao lado do ícone, em vez de só o ícone (usado dentro dos modais)
 */
function BotaoGuia({ guia, rotulo = 'Ver guia desta tela', comTexto = false }) {
  const abrir = useGuiasStore((estado) => estado.abrir);

  if (comTexto) {
    return (
      <button type="button" className={styles.botaoTexto} onClick={() => abrir(guia)} data-guia="ajuda">
        <CircleHelp size={14} aria-hidden="true" />
        {rotulo}
      </button>
    );
  }

  return (
    <Tooltip texto={rotulo} posicao="bottom">
      <button
        type="button"
        className={styles.botaoIcone}
        onClick={() => abrir(guia)}
        aria-label={rotulo}
        data-guia="ajuda"
      >
        <CircleHelp size={18} aria-hidden="true" />
      </button>
    </Tooltip>
  );
}

export default BotaoGuia;
