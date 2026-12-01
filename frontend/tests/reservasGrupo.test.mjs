import { after, before, describe, test } from 'node:test';
import assert from 'node:assert/strict';
import path from 'node:path';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

const RAIZ_FRONTEND = path.resolve(import.meta.dirname, '..');

describe('Visualização somente leitura de reservas do grupo e bloqueio de cancelamento (Frontend)', () => {
  let vite;
  let CardGrupo;
  let ModalDetalheReserva;

  before(async () => {
    vite = await createServer({
      root: RAIZ_FRONTEND,
      server: { middlewareMode: true },
      appType: 'custom',
      logLevel: 'silent',
    });

    ({ default: CardGrupo } = await vite.ssrLoadModule('/src/components/Grupos/CardGrupo/CardGrupo.jsx'));
    ({ default: ModalDetalheReserva } = await vite.ssrLoadModule(
      '/src/components/ModalDetalheReserva/ModalDetalheReserva.jsx'
    ));
  });

  after(async () => {
    await vite?.close();
  });

  test('unitário: CardGrupo exibe o botão "Ver reservas do grupo" apenas para grupos de alunos', () => {
    const grupoAlunos = {
      id: 1,
      nome: 'Monitoria de Programação',
      tipo_membro_permitido: 'aluno',
      quantidade_membros: 5,
      criador_nome: 'Prof. Silva',
      data_inicio_validade: '2026-03-01',
      data_fim_validade: '2026-12-31',
      tipos_recurso_autorizados: ['area'],
    };

    const htmlAlunos = renderToStaticMarkup(
      React.createElement(CardGrupo, { grupo: grupoAlunos })
    );

    assert.match(htmlAlunos, /Gerenciar membros/);
    assert.match(htmlAlunos, /Ver reservas do grupo/);

    const grupoServidores = {
      id: 2,
      nome: 'Coordenação de Curso',
      tipo_membro_permitido: 'servidor',
      quantidade_membros: 3,
      criador_nome: 'Admin',
      data_inicio_validade: '2026-03-01',
      data_fim_validade: null,
      tipos_recurso_autorizados: ['area'],
    };

    const htmlServidores = renderToStaticMarkup(
      React.createElement(CardGrupo, { grupo: grupoServidores })
    );

    assert.match(htmlServidores, /Gerenciar membros/);
    assert.doesNotMatch(htmlServidores, /Ver reservas do grupo/);
  });

  test('unitário: ModalReservasGrupo carrega sem erros', async () => {
    const { default: ModalReservasGrupo } = await vite.ssrLoadModule(
      '/src/components/Grupos/ModalReservasGrupo/ModalReservasGrupo.jsx'
    );
    assert.equal(typeof ModalReservasGrupo, 'function');
  });

  test('unitário: ModalDetalheReserva em modo somenteLeitura oculta botões Editar e Cancelar', () => {
    const reserva = {
      id: 10,
      nome: 'Estudo de Redes',
      status: 'CONFIRMADA',
      tipo_reserva: 'INTERNA',
      data: '2026-12-10',
      horario_inicio: '14:00:00',
      horario_fim: '16:00:00',
    };

    const htmlSomenteLeitura = renderToStaticMarkup(
      React.createElement(ModalDetalheReserva, {
        reserva,
        modalidade: 'Área',
        item: 'Lab 101',
        responsavel: 'João Aluno',
        somenteLeitura: true,
        aoFechar: () => {},
      })
    );

    assert.doesNotMatch(htmlSomenteLeitura, /> Editar</);
    assert.doesNotMatch(htmlSomenteLeitura, /> Cancelar</);
  });

  test('unitário: ModalDetalheReserva desabilita Editar e Cancelar quando aluno perdeu vigência do grupo', () => {
    const reserva = {
      id: 11,
      nome: 'Estudo Antigo',
      status: 'CONFIRMADA',
      tipo_reserva: 'INTERNA',
      data: '2026-12-10',
      horario_inicio: '14:00:00',
      horario_fim: '16:00:00',
    };

    const htmlBloqueado = renderToStaticMarkup(
      React.createElement(ModalDetalheReserva, {
        reserva,
        modalidade: 'Área',
        item: 'Lab 101',
        responsavel: 'João Aluno',
        motivoAcoesIndisponiveis: 'Você não possui mais autorização vigente para editar ou cancelar esta reserva.',
        aoFechar: () => {},
      })
    );

    assert.match(htmlBloqueado, /Você não possui mais autorização vigente para editar ou cancelar esta reserva\./);
    assert.match(htmlBloqueado, /<button type="button" disabled="">.*Editar<\/button>/);
    assert.match(htmlBloqueado, /<button type="button" class="[^"]*" disabled="">.*Cancelar<\/button>/);
  });
});
