// Passos dos guias de uso (tour) de cada tela.
//
// O id de cada guia precisa existir em backend/api/enumerations/guia.py.
// "alvo" é um seletor CSS (ou uma lista deles, usando o primeiro que estiver na tela).
// Passos cujo alvo não está visível são pulados: assim o mesmo guia serve para
// usuários com permissões diferentes e para campos que só aparecem em alguns casos.
// "posicao" segue o placement do react-bootstrap (top, bottom, left, right...).

export const GUIA = {
  HOME: 'home',
  RESERVA_RECURSO_GERAL: 'reserva_recurso_geral',
  MINHAS_RESERVAS: 'minhas_reservas',
  RESERVA_AREA: 'reserva_area',
  SOLICITACOES: 'solicitacoes',
  CALENDARIO: 'calendario',
  GRUPOS: 'grupos',
  RESERVA_VEICULO: 'reserva_veiculo',
};

const PASSO_AJUDA = {
  alvo: '[data-guia="ajuda"]',
  titulo: 'Quer ver de novo?',
  texto: 'Sempre que precisar, clique no ponto de interrogação para rever o guia desta tela.',
  posicao: 'bottom',
};

export const GUIAS = {
  [GUIA.HOME]: [
    {
      alvo: '[data-guia="menu-lateral"]',
      titulo: 'Menu',
      texto: 'Por aqui você navega pelo sistema: calendário, áreas, veículos, recursos, suas reservas e notificações.',
      posicao: 'right',
    },
    {
      alvo: '[aria-label="Nova reserva"]',
      titulo: 'Nova reserva',
      texto: 'De qualquer tela, clique aqui para reservar uma área, um veículo ou um recurso, como um projetor ou notebook.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="notificacoes"]',
      titulo: 'Notificações',
      texto: 'O sino avisa quando uma reserva sua é confirmada, rejeitada, cancelada ou alterada, e quando um termo é aprovado ou rejeitado.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="home-proximas"]',
      titulo: 'Suas próximas reservas',
      texto: 'Aqui aparecem as suas próximas reservas. Em "Ver todas" você abre a lista completa, em Minhas Reservas.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="home-semana"]',
      titulo: 'Esta semana',
      texto: 'Os dias marcados com um ponto têm alguma reserva sua.',
      posicao: 'left',
    },
    PASSO_AJUDA,
  ],

  [GUIA.RESERVA_RECURSO_GERAL]: [
    {
      alvo: '[data-guia="rg-tipo"]',
      titulo: 'Tipo de recurso',
      texto: 'Comece escolhendo o tipo de recurso que você precisa.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="rg-item"]',
      titulo: 'Item específico',
      texto: 'Depois escolha o item. Itens de curto prazo são retirados e devolvidos no mesmo dia. Itens de longo prazo ficam com você por mais tempo, até a data de devolução que você informar.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="rg-calendario"]',
      titulo: 'Escolha o dia',
      texto: 'O calendário só deixa marcar os dias em que o item está disponível.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="rg-horarios"]',
      titulo: 'Retirada e devolução',
      texto: 'Escolha o horário em que vai buscar e o horário em que vai devolver o item. Só aparecem horários livres.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="rg-quantidade"]',
      titulo: 'Quantidade',
      texto: 'Informe quantas unidades precisa. Embaixo aparece quantas estão livres no período. Se mudar a quantidade, escolha o dia e os horários de novo.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="rg-devolucao"]',
      titulo: 'Data de devolução',
      texto: 'Este item é de longo prazo: informe até que dia vai ficar com ele.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="rg-recorrencia"]',
      titulo: 'Reserva recorrente',
      texto: 'Vai precisar do item várias vezes? Ative a recorrência, escolha a frequência e até quando a reserva se repete.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="rg-termo"]',
      titulo: 'Termo de responsabilidade',
      texto: 'Este item exige termo. Depois de confirmar, abra a reserva em Minhas Reservas para enviar o termo assinado.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="rg-acoes"]',
      titulo: 'Confirmar',
      texto: 'Ao confirmar, o sistema confere se tudo ainda está disponível. Se o item exigir termo, a reserva fica aguardando o envio dele em Minhas Reservas.',
      posicao: 'top',
    },
  ],

  [GUIA.MINHAS_RESERVAS]: [
    {
      alvo: '[aria-label="Buscar por título ou item..."]',
      titulo: 'Buscar',
      texto: 'Procure uma reserva pelo título ou pelo nome do item reservado.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Filtrar por tipo"]',
      titulo: 'Tipo',
      texto: 'Mostre só reservas de áreas, de veículos ou de recursos gerais.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Filtrar por situação da reserva"]',
      titulo: 'Situação',
      texto: 'Filtre pela situação, por exemplo as que estão aguardando confirmação ou aguardando o envio do termo.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Filtrar por período"]',
      titulo: 'Período',
      texto: 'Veja só as reservas entre duas datas.',
      posicao: 'bottom',
    },
    {
      alvo: ['[data-guia="minhas-reservas-lista"] > div', '[data-guia="minhas-reservas-lista"]'],
      titulo: 'Suas reservas',
      texto: 'Clique numa reserva para ver os detalhes. É lá que você envia o termo, edita, cancela ou gerencia uma recorrência. Reservas recorrentes aparecem agrupadas: abra o grupo para ver cada data.',
      posicao: 'bottom',
    },
    PASSO_AJUDA,
  ],

  [GUIA.RESERVA_AREA]: [
    {
      alvo: '[data-guia="area-bloco"]',
      titulo: 'Bloco',
      texto: 'Comece escolhendo o bloco onde fica a área.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="area-area"]',
      titulo: 'Área',
      texto: 'Depois escolha a área. Aparecem só as áreas disponíveis do bloco escolhido.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="area-calendario"]',
      titulo: 'Escolha o dia',
      texto: 'O calendário só deixa marcar os dias em que a área tem horário livre.',
      posicao: 'top',
    },
    {
      alvo: ['div:has(> #aula)', '#aula'],
      titulo: 'Reserva de aula',
      texto: 'Se for aula, marque aqui. Em vez de escolher o horário livremente, você escolhe o turno e os períodos de aula.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="area-horarios"]',
      titulo: 'Início e término',
      texto: 'Escolha o horário de início e de término. Só aparecem horários livres no dia escolhido.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="area-turno"]',
      titulo: 'Turno',
      texto: 'Escolha o turno da aula: manhã, tarde ou noite.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="area-periodos"]',
      titulo: 'Períodos',
      texto: 'Marque os períodos da aula. Escolha o dia antes: períodos já ocupados ficam desativados.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="area-recorrencia"]',
      titulo: 'Reserva recorrente',
      texto: 'Tem aula ou reunião toda semana? Ative a recorrência, escolha a frequência e até quando a reserva se repete.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="area-acoes"]',
      titulo: 'Confirmar',
      texto: 'Ao confirmar, o sistema confere se a área ainda está livre. Depois a reserva aparece em Minhas Reservas.',
      posicao: 'top',
    },
  ],

  [GUIA.SOLICITACOES]: [
    {
      alvo: '[aria-label="Seções da administração"]',
      titulo: 'Painel de administração',
      texto: 'Cada aba cuida de uma parte do sistema. A aba Solicitações mostra um número quando há pedidos esperando análise.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Tipo de documento"]',
      titulo: 'Termos e reservas',
      texto: 'Filtre pelo tipo de documento: termo de responsabilidade, retirada ou devolução de veículo.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Tipo de solicitação"]',
      titulo: 'Tipo',
      texto: 'Mostre só solicitações de áreas, de veículos ou de recursos gerais.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Situação da reserva"]',
      titulo: 'Situação',
      texto: 'Filtre pela situação, por exemplo as que aguardam confirmação ou as que estão com termo em análise.',
      posicao: 'bottom',
    },
    {
      alvo: ['[data-guia="solicitacoes-lista"] > article', '[data-guia="solicitacoes-vazio"]'],
      titulo: 'Solicitações',
      texto: 'Aqui aparecem os pedidos que precisam de você, com o item, a data, quem pediu e a situação.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="solicitacoes-lista"] [data-guia="solicitacao-acoes"]',
      titulo: 'O que fazer com cada pedido',
      texto: 'Detalhes abre a reserva completa. Confirmar reserva aprova um pedido que aguarda confirmação. Ver termo abre o documento enviado e, quando o termo está em análise, você pode validar ou recusar.',
      posicao: 'left',
    },
    PASSO_AJUDA,
  ],

  [GUIA.CALENDARIO]: [
    {
      alvo: '[data-guia="cal-data"]',
      titulo: 'Data',
      texto: 'Use as setas para ir para o dia (ou a semana) anterior ou seguinte, ou escolha uma data direto.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Modo de visualização"]',
      titulo: 'Bloco ou área',
      texto: 'Veja todas as áreas de um bloco lado a lado, ou só uma área.',
      posicao: 'bottom',
    },
    {
      alvo: ['[aria-label="Bloco"]', '[aria-label="Área"]'],
      titulo: 'O que ver',
      texto: 'Escolha qual bloco ou qual área aparece no calendário.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Período"]',
      titulo: 'Dia ou semana',
      texto: 'Alterne entre ver um dia ou a semana inteira. Na semana, o calendário mostra uma área por vez.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="cal-legenda"]',
      titulo: 'Cores',
      texto: 'A cor mostra o tipo de reserva: interna (aluno ou servidor), aula da grade horária ou externa (convidado ou visitante).',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="cal-grade"]',
      titulo: 'Agenda',
      texto: 'Clique numa reserva para ver os detalhes. Se você pode reservar áreas, clique num horário vazio para reservar já com a área, o dia e o horário escolhidos.',
      posicao: 'top',
    },
    PASSO_AJUDA,
  ],

  [GUIA.GRUPOS]: [
    {
      alvo: '[data-guia="grupos-novo"]',
      titulo: 'Novo grupo',
      texto: 'Crie um grupo para autorizar alunos ou servidores a reservar áreas, veículos ou recursos durante um período.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Buscar grupo por nome..."]',
      titulo: 'Buscar',
      texto: 'Procure um grupo pelo nome.',
      posicao: 'bottom',
    },
    {
      alvo: '[aria-label="Filtrar por recurso"]',
      titulo: 'Recurso',
      texto: 'Mostre só os grupos que autorizam áreas, veículos ou recursos gerais.',
      posicao: 'bottom',
    },
    {
      alvo: ['[data-guia="grupo-card"]', '[data-guia="grupos-vazio"]'],
      titulo: 'Seus grupos',
      texto: 'Cada grupo mostra o que autoriza, a vigência (até quando vale) e quantos membros tem. Pelos ícones no canto você copia, edita ou exclui o grupo.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="grupo-acoes"]',
      titulo: 'Membros e reservas',
      texto: 'Em "Gerenciar membros" você adiciona ou remove pessoas do grupo. Em grupos de alunos, "Ver reservas do grupo" mostra o que os membros reservaram.',
      posicao: 'top',
    },
    PASSO_AJUDA,
  ],

  [GUIA.RESERVA_VEICULO]: [
    {
      alvo: '[data-guia="vei-veiculo"]',
      titulo: 'Veículo',
      texto: 'Comece escolhendo o veículo.',
      posicao: 'bottom',
    },
    {
      alvo: '[data-guia="vei-periodo"]',
      titulo: 'Período',
      texto: 'Clique no dia da retirada. Se for voltar em outro dia, clique depois na data de retorno; se não, o retorno fica no mesmo dia.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="vei-horarios"]',
      titulo: 'Retirada e retorno',
      texto: 'Escolha o horário em que vai sair e o horário em que vai voltar. Só aparecem horários livres.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="vei-recorrencia"]',
      titulo: 'Reserva recorrente',
      texto: 'Vai precisar do veículo várias vezes? Ative a recorrência, escolha a frequência e até quando a reserva se repete.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="vei-ocupantes"]',
      titulo: 'Viagem',
      texto: 'Preencha destino, finalidade e quantas pessoas vão, contando o motorista. O número não pode passar da capacidade do veículo.',
      posicao: 'top',
    },
    {
      alvo: '[data-guia="vei-acoes"]',
      titulo: 'Confirmar',
      texto: 'A reserva de veículo fica aguardando a aprovação do administrador. Depois de aprovada, em Minhas Reservas você envia o termo de retirada, a partir de 1 hora antes da saída, e o de devolução na volta.',
      posicao: 'top',
    },
  ],
};
