const URL = '/api/notificacoes/preferencias/';

async function tratarResposta(resposta, mensagemPadrao) {
  const dados = await resposta.json().catch(() => ({}));

  if (!resposta.ok) {
    throw new Error(dados.detail || dados.tipo || mensagemPadrao);
  }

  return dados;
}

// Retorna { envio_email_disponivel, preferencias: [{ tipo, rotulo, categoria, descricao, no_sistema, por_email }] }
export async function buscarPreferenciasNotificacao(signal) {
  const resposta = await fetch(URL, { signal, credentials: 'include' });
  return tratarResposta(resposta, 'Não foi possível carregar as configurações de notificação.');
}

// preferencias: [{ tipo, no_sistema, por_email }] (só as que mudaram)
export async function salvarPreferenciasNotificacao(preferencias) {
  const resposta = await fetch(URL, {
    method: 'PUT',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(preferencias),
  });
  return tratarResposta(resposta, 'Não foi possível salvar as configurações de notificação.');
}
