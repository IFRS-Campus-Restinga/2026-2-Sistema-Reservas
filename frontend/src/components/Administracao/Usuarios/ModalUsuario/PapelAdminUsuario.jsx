import { useState } from 'react';
import SelectRemoto from '../../../SelectRemoto/SelectRemoto';
import AlertBanner from '../../../AlertBanner/AlertBanner';
import Botao from '../../../Botao/Botao';
import ModalConfirmacao from '../../ModalConfirmacao/ModalConfirmacao';
import { definirAdministrador, removerAdministrador } from '../../../../services';
import { mensagemDeErro } from '../../../../utils/erros';
import styles from './UsuarioModal.module.css';

function PapelAdminUsuario({ usuario, aoAlterar }) {
    const ehAdmin = usuario.papel === 'admin';
    const [editando, setEditando] = useState(false);
    const [setor, setSetor] = useState(usuario.administrador?.setor_id ?? '');
    const [aviso, setAviso] = useState(null);
    const [confirmandoRemocao, setConfirmandoRemocao] = useState(false);

    async function executar(acao, mensagemSucesso) {
        try {
            setAviso(null);
            aoAlterar(await acao());
            setEditando(false);
            setAviso({ tipo: 'sucesso', mensagem: mensagemSucesso });
        } catch (erro) {
            setAviso({ tipo: 'erro', mensagem: mensagemDeErro(erro, 'Não foi possível alterar o papel de admin.') });
        }
    }

    function salvar(evento) {
        evento.preventDefault();
        executar(() => definirAdministrador(usuario.id, setor), ehAdmin ? 'Setor atualizado.' : 'Usuário agora é administrador.');
    }

    function cancelar() {
        setSetor(usuario.administrador?.setor_id ?? '');
        setEditando(false);
    }

    function remover() {
        setConfirmandoRemocao(false);
        executar(() => removerAdministrador(usuario.id), 'Papel de admin removido.');
    }

    let conteudo;
    if (usuario.administrador?.master) {
        conteudo = <p className={styles.semGrupos}>Admin master. Só pode ser alterado pelo arquivo de administradores.</p>;
    } else if (usuario.papel !== 'servidor' && !ehAdmin) {
        conteudo = <p className={styles.semGrupos}>Só servidores podem ser administradores.</p>;
    } else if (editando) {
        conteudo = (
            <form className={styles.adicionar} onSubmit={salvar}>
                <SelectRemoto id="setor-admin" url="/api/setores/" filtros={{ page_size: 100 }} mostrarBusca={false}
                    ariaLabel="Setor do administrador" rotuloTodos="Admin geral (sem setor)" valor={setor} aoAlterar={setSetor} />
                <Botao tipo="submit" titulo={ehAdmin ? 'Salvar' : 'Confirmar'} />
                <Botao estilo="secundario" titulo="Cancelar" aoClicar={cancelar} />
            </form>
        );
    } else {
        conteudo = (
            <div className={styles.adicionar}>
                <Botao estilo="secundario" titulo={ehAdmin ? 'Alterar setor' : 'Tornar administrador'} aoClicar={() => setEditando(true)} />
                {ehAdmin && <Botao estilo="perigo" titulo="Remover papel de admin" aoClicar={() => setConfirmandoRemocao(true)} />}
            </div>
        );
    }

    return (
        <section className={styles.grupos}>
            <h3 className={styles.tituloSecao}>Papel de admin</h3>
            <AlertBanner tipo={aviso?.tipo} mensagem={aviso?.mensagem} aoFechar={() => setAviso(null)} />
            {conteudo}
            <ModalConfirmacao
                aberto={confirmandoRemocao}
                titulo="Remover papel de admin?"
                mensagem={`${usuario.nome || usuario.email} deixará de ser administrador e voltará a ser servidor.`}
                textoConfirmar="Remover"
                aoCancelar={() => setConfirmandoRemocao(false)}
                aoConfirmar={remover}
            />
        </section>
    );
}

export default PapelAdminUsuario;
