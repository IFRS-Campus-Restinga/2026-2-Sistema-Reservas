/**
 * Modal de visualização das reservas feitas pelos alunos vinculados a um grupo.
 */
import { useState } from 'react';
import useListaPaginada from '../../../hooks/useListaPaginada';
import Modal from '../../Administracao/Modal/Modal';
import CampoBusca from '../../Administracao/CampoBusca/CampoBusca';
import Select from '../../Select/Select';
import Paginacao from '../../Administracao/Paginacao/Paginacao';
import CartaoReserva from '../../CartaoReserva/CartaoReserva';
import ModalDetalheReserva from '../../ModalDetalheReserva/ModalDetalheReserva';
import AlertBanner from '../../AlertBanner/AlertBanner';
import SkeletonListaItens from '../../Skeleton/SkeletonListaItens';
import Botao from '../../Botao/Botao';
import { SITUACAO_RESERVA_LABEL } from '../../../utils/reserva';
import styles from './ModalReservasGrupo.module.css';

const OPCOES_SITUACAO = Object.entries(SITUACAO_RESERVA_LABEL).map(([valor, rotulo]) => ({
  valor,
  rotulo,
}));

const MODALIDADES_LABEL = {
  area: 'Área',
  recurso_geral: 'Recurso geral',
};

function formatarDataBR(data) {
  if (!data) return '';
  return new Date(`${data}T12:00:00`).toLocaleDateString('pt-BR');
}

function nomeItem(reserva) {
  if (reserva.modalidade === 'area') {
    return reserva.area_detalhe?.nome || `Área #${reserva.area}`;
  }
  if (reserva.modalidade === 'recurso_geral') {
    return reserva.recurso_detalhe?.nome || `Recurso #${reserva.recurso_geral}`;
  }
  return reserva.nome;
}

function detalhesDaReserva(reserva) {
  if (!reserva) return [];
  const detalhes = [];

  detalhes.push({
    rotulo: 'Aluno',
    valor: reserva.usuario_detalhe?.nome || 'Não informado',
  });

  if (reserva.modalidade === 'area') {
    detalhes.push({
      rotulo: 'Local',
      valor: reserva.area_detalhe?.bloco_nome
        ? `${reserva.area_detalhe.nome} (${reserva.area_detalhe.bloco_nome})`
        : reserva.area_detalhe?.nome,
    });
    detalhes.push({
      rotulo: 'Finalidade',
      valor: reserva.aula ? 'Aula regular' : 'Atividade Acadêmica',
    });
  } else if (reserva.modalidade === 'recurso_geral') {
    detalhes.push({
      rotulo: 'Recurso',
      valor: reserva.recurso_detalhe?.nome,
    });
    detalhes.push({
      rotulo: 'Quantidade',
      valor: `${reserva.quantidades || 1} unidade(s)`,
    });
    if (reserva.data_devolucao_prevista) {
      detalhes.push({
        rotulo: 'Devolução prevista',
        valor: formatarDataBR(reserva.data_devolucao_prevista),
      });
    }
  }

  if (reserva.descricao) {
    detalhes.push({ rotulo: 'Observações', valor: reserva.descricao });
  }

  return detalhes;
}

function ModalReservasGrupo({ grupo, aoFechar }) {
  const [busca, setBusca] = useState('');
  const [situacao, setSituacao] = useState('todos');
  const [selecionada, setSelecionada] = useState(null);

  const {
    itens: reservas,
    carregando,
    erro: erroCarregamento,
    paginacao,
  } = useListaPaginada(`/api/grupos/${grupo.id}/reservas/`, {
    busca: busca.trim(),
    situacao: situacao === 'todos' ? undefined : situacao,
    page_size: 10,
  });

  return (
    <Modal
      aberto
      titulo={`Reservas do Grupo: ${grupo.nome}`}
      aoFechar={aoFechar}
      variante="largo"
      rodape={
        <div className={styles.rodape}>
          <Botao titulo="Fechar" estilo="secundario" aoClicar={aoFechar} />
        </div>
      }
    >
      <div className={styles.modalCorpo}>
        <p className={styles.cabecalhoInfo}>
          Acompanhe as reservas realizadas pelos alunos deste grupo no âmbito das autorizações concedidas.
        </p>

        {erroCarregamento && <AlertBanner tipo="erro" mensagem={erroCarregamento} />}

        <div className={styles.barraFiltros}>
          <CampoBusca
            valor={busca}
            aoAlterar={setBusca}
            placeholder="Buscar por reserva ou aluno..."
          />
          <Select
            opcoes={OPCOES_SITUACAO}
            valor={situacao}
            aoAlterar={setSituacao}
            valorTodos="todos"
            rotuloTodos="Todas as situações"
            ariaLabel="Filtrar por situação da reserva"
          />
        </div>

        {carregando ? (
          <SkeletonListaItens quantidade={3} />
        ) : reservas.length === 0 ? (
          <div className={styles.vazio}>
            <p>Nenhuma reserva encontrada para os alunos deste grupo.</p>
          </div>
        ) : (
          <div className={styles.lista}>
            {reservas.map((reserva) => (
              <CartaoReserva
                key={`${reserva.modalidade}-${reserva.id}`}
                reserva={{
                  ...reserva,
                  descricao: `${nomeItem(reserva)} · ${reserva.usuario_detalhe?.nome || 'Aluno'}`,
                }}
                modalidade={MODALIDADES_LABEL[reserva.modalidade] || reserva.modalidade}
                aoClicar={() => setSelecionada(reserva)}
              />
            ))}
          </div>
        )}

        <Paginacao {...paginacao} />
      </div>

      {selecionada && (
        <ModalDetalheReserva
          reserva={selecionada}
          modalidade={MODALIDADES_LABEL[selecionada.modalidade] || 'Reserva'}
          item={nomeItem(selecionada)}
          responsavel={selecionada.usuario_detalhe?.nome || 'Aluno'}
          detalhes={detalhesDaReserva(selecionada)}
          somenteLeitura
          aoFechar={() => setSelecionada(null)}
        />
      )}
    </Modal>
  );
}

export default ModalReservasGrupo;
