import { useEffect } from 'react';
import { useUsuario } from './useUsuario';
import { useGuiasStore } from '../store/guiasStore';

// Registra o guia da tela enquanto ela estiver aberta, para o botão "?" do cabeçalho.
// Use só em telas (não em modais: com o modal aberto, o cabeçalho fica por baixo).
// guia vazio (null) não registra nada: útil quando o componente só às vezes é a tela com guia.
export function useGuiaDaTela(guia) {
  const definirGuiaDaTela = useGuiasStore((estado) => estado.definirGuiaDaTela);
  const limparGuiaDaTela = useGuiasStore((estado) => estado.limparGuiaDaTela);

  useEffect(() => {
    if (!guia) return;
    definirGuiaDaTela(guia);
    return () => limparGuiaDaTela(guia);
  }, [guia, definirGuiaDaTela, limparGuiaDaTela]);
}

// Abre o guia sozinho na primeira vez que o usuário chega na tela.
// "habilitado" permite atrasar a abertura (ex.: só quando o modal estiver aberto).
export function useGuiaAutomatico(guia, habilitado = true) {
  const usuario = useUsuario();
  const vistosNaSessao = useGuiasStore((estado) => estado.vistosNaSessao);
  const abrir = useGuiasStore((estado) => estado.abrir);
  const interromper = useGuiasStore((estado) => estado.interromper);

  const jaViu = !usuario
    || Boolean(usuario.guias_vistos?.includes(guia))
    || vistosNaSessao.includes(guia);

  useEffect(() => {
    if (!habilitado || jaViu) return;
    // Pequena espera para a tela terminar de montar antes de apontar para os elementos.
    const espera = setTimeout(() => abrir(guia), 400);
    return () => clearTimeout(espera);
  }, [guia, habilitado, jaViu, abrir]);

  // Saiu da tela (ou fechou o modal) com o guia aberto: fecha sem marcar como visto.
  useEffect(() => {
    if (!habilitado) return;
    return () => interromper(guia);
  }, [guia, habilitado, interromper]);
}
