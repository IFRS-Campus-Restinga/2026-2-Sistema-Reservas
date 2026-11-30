import { create } from 'zustand';
import { marcarGuiaComoVisto } from '../services/guias';

// Controla qual guia de uso (tour) está aberto. Só um guia fica ativo por vez.
// "vistosNaSessao" evita reabrir um guia que o usuário acabou de concluir,
// já que o usuário carregado no MainLayout não é recarregado durante a sessão.
export const useGuiasStore = create((set, get) => ({
  ativo: null,
  vistosNaSessao: [],
  // Guia da tela aberta agora: é o que o botão "?" do cabeçalho abre.
  guiaDaTela: null,

  definirGuiaDaTela: (guia) => set({ guiaDaTela: guia }),

  limparGuiaDaTela: (guia) => {
    if (get().guiaDaTela === guia) set({ guiaDaTela: null });
  },

  abrir: (guia) => set({ ativo: guia }),

  // Fecha sem marcar como visto (ex.: o usuário fechou o modal ou saiu da tela no meio do guia).
  interromper: (guia) => {
    if (get().ativo === guia) set({ ativo: null });
  },

  // Concluir ou pular: fecha e registra no backend que o guia já foi visto.
  // jaRegistrado: o guia já estava salvo no usuário (foi reaberto pelo botão "?").
  concluir: (jaRegistrado = false) => {
    const { ativo, vistosNaSessao } = get();
    if (!ativo) return;

    if (jaRegistrado || vistosNaSessao.includes(ativo)) {
      set({ ativo: null });
      return;
    }

    set({ ativo: null, vistosNaSessao: [...vistosNaSessao, ativo] });
    // Se falhar, o guia só volta a abrir sozinho no próximo acesso: não precisa avisar o usuário.
    marcarGuiaComoVisto(ativo).catch((erro) => console.error(erro));
  },
}));
