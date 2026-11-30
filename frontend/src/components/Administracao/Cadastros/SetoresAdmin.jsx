import { useState } from 'react';
import CadastroSimples from './CadastroSimples/CadastroSimples';
import Modal from '../Modal/Modal';
import Botao from '../../Botao/Botao';
import { criarSetor, atualizarSetor, excluirSetor } from '../../../services';
import styles from './SetoresAdmin.module.css';

const CAMPOS = [
    { nome: 'nome', rotulo: 'Nome', tipo: 'texto', obrigatorio: true, maxLength: 50, placeholder: 'Ex.: Biblioteca' },
];

function SetoresAdmin() {
    const [setorAberto, setSetorAberto] = useState(null);

    const colunas = [
        { chave: 'nome', titulo: 'Nome', campo: 'nome' },
        {
            chave: 'administradores',
            titulo: 'Admins do setor',
            renderizar: (setor) => (setor.administradores.length === 0 ? 0 : (
                <button
                    type="button"
                    className={styles.total}
                    onClick={() => setSetorAberto(setor)}
                    aria-label={`Ver os admins de ${setor.nome}`}
                >
                    {setor.administradores.length}
                </button>
            )),
        },
    ];

    return (
        <>
            <CadastroSimples
                url="/api/setores/"
                titulo="setor"
                campos={CAMPOS}
                colunas={colunas}
                servico={{ criar: criarSetor, atualizar: atualizarSetor, excluir: excluirSetor }}
                descreverItem={(setor) => setor.nome}
                placeholderBusca="Buscar setor..."
            />

            {setorAberto && (
                <Modal
                    aberto
                    titulo={`Admins de ${setorAberto.nome}`}
                    aoFechar={() => setSetorAberto(null)}
                    rodape={<Botao titulo="Fechar" aoClicar={() => setSetorAberto(null)} />}
                >
                    <ul className={styles.lista}>
                        {setorAberto.administradores.map((administrador) => (
                            <li key={administrador.email}>
                                {administrador.nome && <strong>{administrador.nome}</strong>}
                                <span>{administrador.email}</span>
                            </li>
                        ))}
                    </ul>
                </Modal>
            )}
        </>
    );
}

export default SetoresAdmin;
