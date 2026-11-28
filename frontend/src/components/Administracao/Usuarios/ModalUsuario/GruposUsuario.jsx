import { useState } from 'react';
import { Plus, X } from 'lucide-react';
import useListaPaginada from '../../../../hooks/useListaPaginada';
import TabelaAdministracao from '../../TabelaAdmin/TabelaAdmin';
import AlertBanner from '../../../AlertBanner/AlertBanner';
import Tooltip from '../../../Tooltip/Tooltip';
import ModalConfirmacao from '../../ModalConfirmacao/ModalConfirmacao';
import CampoValidadeMembro from '../../../Grupos/CampoValidadeMembro/CampoValidadeMembro';
import { adicionarMembros, atualizarMembro, removerMembro, removerUsuarioDosGrupos } from '../../../../services';
import { extrairMensagemErro, formatarVigenciaGrupo } from '../../../Grupos/gruposUtils';
import { dataParaISO } from '../../../../utils/data';
import styles from './UsuarioModal.module.css';

function GruposUsuario({ usuario }) {
    const [aviso, setAviso] = useState(null);
    const [grupoNovo, setGrupoNovo] = useState('');
    const [validadeNova, setValidadeNova] = useState('');
    const [removendo, setRemovendo] = useState(null);
    const podeTerGrupos = usuario.papel === 'aluno' || usuario.papel === 'servidor';
    const membros = useListaPaginada(`/api/usuarios/${usuario.id}/grupos/`, { page_size: 100 }, podeTerGrupos);
    const grupos = useListaPaginada('/api/grupos/', { tipo_membro: usuario.papel, page_size: 100 }, podeTerGrupos);

    const hoje = dataParaISO(new Date());
    const disponiveis = grupos.itens.filter((grupo) =>
        !membros.itens.some((membro) => membro.grupo.id === grupo.id)
        && (!grupo.data_fim_validade || grupo.data_fim_validade >= hoje));

    async function executar(acao, mensagemSucesso) {
        try {
            setAviso(null);
            await acao();
            setAviso({ tipo: 'sucesso', mensagem: mensagemSucesso });
            membros.recarregar();
        } catch (erro) {
            const dados = erro.response?.data;
            const falha = Array.isArray(dados) ? { response: { data: dados[0] } } : erro;
            setAviso({ tipo: 'erro', mensagem: extrairMensagemErro(falha, 'Não foi possível concluir a ação.') });
        }
    }

    function adicionar(evento) {
        evento.preventDefault();
        executar(async () => {
            await adicionarMembros(grupoNovo, [{ usuario: usuario.id, data_fim_validade: validadeNova || null }]);
            setGrupoNovo('');
            setValidadeNova('');
        }, 'Usuário adicionado ao grupo.');
    }

    function alterarValidade(membro, evento) {
        if (!evento.target.validity.valid) return;
        executar(() => atualizarMembro(membro.grupo.id, membro.id, { data_fim_validade: evento.target.value || null }),
            'Validade atualizada.');
    }

    function confirmarRemocao() {
        const alvo = removendo;
        setRemovendo(null);
        if (alvo === 'todos') {
            executar(() => removerUsuarioDosGrupos(usuario.id), 'Usuário removido de todos os grupos.');
        } else {
            executar(() => removerMembro(alvo.grupo.id, alvo.id), 'Usuário removido do grupo.');
        }
    }

    if (!podeTerGrupos) {
        return (
            <p className={styles.semGrupos}>
                {usuario.papel === 'admin' ? 'Administradores não precisam de grupos.' : 'Convidados não participam de grupos.'}
            </p>
        );
    }

    const colunas = [
        {
            chave: 'grupo',
            titulo: 'Grupo',
            renderizar: (membro) => (
                <div className={styles.grupo}>
                    <strong>{membro.grupo.nome}</strong>
                    <span>{formatarVigenciaGrupo(membro.grupo)}</span>
                </div>
            ),
        },
        {
            chave: 'validade',
            titulo: 'Validade',
            renderizar: (membro) => (
                <CampoValidadeMembro
                    key={membro.data_fim_validade ?? ''}
                    membro={membro}
                    grupo={membro.grupo}
                    rotulo={`Validade em ${membro.grupo.nome}`}
                    aoAlterar={(evento) => alterarValidade(membro, evento)}
                />
            ),
        },
        {
            chave: 'acao',
            titulo: 'Ação',
            renderizar: (membro) => (
                <Tooltip texto="Remover do grupo">
                    <button type="button" className={styles.remover} onClick={() => setRemovendo(membro)}
                        aria-label={`Remover de ${membro.grupo.nome}`}>
                        <X size={14} />
                    </button>
                </Tooltip>
            ),
        },
    ];

    return (
        <section className={styles.grupos}>
            <div className={styles.cabecalhoGrupos}>
                <h3>Grupos ({membros.itens.length})</h3>
                {membros.itens.length > 0 && (
                    <button type="button" className={styles.removerTodos} onClick={() => setRemovendo('todos')}>
                        Remover de todos
                    </button>
                )}
            </div>

            <AlertBanner tipo={aviso?.tipo} mensagem={aviso?.mensagem} aoFechar={() => setAviso(null)} />

            <TabelaAdministracao
                carregando={membros.carregando}
                rotuloCarregando="Carregando grupos..."
                colunas={colunas}
                dados={membros.itens}
                mensagemVazia="Não participa de nenhum grupo."
            />

            <form className={styles.adicionar} onSubmit={adicionar}>
                <select value={grupoNovo} onChange={(evento) => setGrupoNovo(evento.target.value)} required
                    aria-label="Grupo para adicionar">
                    <option value="">{disponiveis.length ? 'Adicionar a um grupo...' : 'Nenhum grupo disponível'}</option>
                    {disponiveis.map((grupo) => <option key={grupo.id} value={grupo.id}>{grupo.nome}</option>)}
                </select>
                <Tooltip texto="Deixe em branco para seguir a validade do grupo.">
                    <input type="date" value={validadeNova} onChange={(evento) => setValidadeNova(evento.target.value)}
                        aria-label="Válido até (opcional)" />
                </Tooltip>
                <button type="submit" className={styles.botaoAdicionar} disabled={!grupoNovo}>
                    <Plus size={16} /> Adicionar
                </button>
            </form>

            <ModalConfirmacao
                aberto={Boolean(removendo)}
                titulo="Remover do grupo?"
                mensagem={removendo === 'todos'
                    ? `Remover ${usuario.nome || usuario.email} de ${membros.itens.length} grupo(s)?`
                    : `Remover ${usuario.nome || usuario.email} de ${removendo?.grupo.nome}?`}
                textoConfirmar="Remover"
                aoCancelar={() => setRemovendo(null)}
                aoConfirmar={confirmarRemocao}
            />
        </section>
    );
}

export default GruposUsuario;
