const URL = '/api/guias/';

export async function marcarGuiaComoVisto(guia) {
  const resposta = await fetch(`${URL}${guia}/visto/`, {
    method: 'PATCH',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  const dados = await resposta.json().catch(() => ({}));

  if (!resposta.ok) {
    throw new Error(dados.detail || 'Não foi possível registrar o guia como visto.');
  }

  return dados;
}
