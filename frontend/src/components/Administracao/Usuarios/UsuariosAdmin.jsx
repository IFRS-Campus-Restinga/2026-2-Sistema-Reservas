import { useState } from 'react';
import { Eye } from 'lucide-react';
import useListaPaginada from '../../../hooks/useListaPaginada';
import Paginacao from '../Paginacao/Paginacao';
import TabelaAdministracao from '../TabelaAdmin/TabelaAdmin';
import CampoBusca from '../CampoBusca/CampoBusca';
import BarraFiltros from '../../BarraFiltros/BarraFiltros';
import Select from '../../Select/Select';
import AlertBanner from '../../AlertBanner/AlertBanner';
import Tooltip from '../../Tooltip/Tooltip';
import UsuarioModal from './ModalUsuario/UsuarioModal';
import { PAPEL_USUARIO_LABEL } from '../../../utils/usuario';
import { formatarDataHoraAuditoria } from '../../../utils/auditoria';
import styles from './UsuariosAdmin.module.css';

const OPCOES_PAPEL = Object.entries(PAPEL_USUARIO_LABEL).map(([valor, rotulo]) => ({ valor, rotulo }));

function UsuariosAdmin() {
    const [busca, setBusca] = useState('');
    const [filtroPapel, setFiltroPapel] = useState('todos');
    const [filtroSetor, setFiltroSetor] = useState('todos');
    const [incluirInativos, setIncluirInativos] = useState(false);
    const [usuarioAberto, setUsuarioAberto] = useState(null);

    const { itens: usuarios, carregando, erro, paginacao, recarregar } = useListaPaginada('/api/usuarios/', {
        busca,
        papel: filtroPapel,
        setor: filtroSetor,
        incluir_inativos: incluirInativos,
    });
    const filtrandoAdmins = filtroPapel === 'admin';
    const { itens: setores } = useListaPaginada('/api/setores/', { page_size: 100 }, filtrandoAdmins);
    const opcoesSetor = [
        { valor: 'geral', rotulo: 'Admin geral' },
        ...setores.map((setor) => ({ valor: String(setor.id), rotulo: setor.nome })),
    ];
    const filtrando = Boolean(busca.trim()) || filtroPapel !== 'todos';

    function alterarPapel(papel) {
        setFiltroPapel(papel);
        setFiltroSetor('todos');
    }

    const colunas = [
        { chave: 'nome', titulo: 'Nome', renderizar: (usuario) => usuario.nome || '-' },
        { chave: 'email', titulo: 'E-mail', campo: 'email' },
        { chave: 'papel', titulo: 'Papel', renderizar: (usuario) => PAPEL_USUARIO_LABEL[usuario.papel] ?? usuario.papel },
        {
            chave: 'situacao',
            titulo: 'Situação',
            renderizar: (usuario) => (
                <span className={styles.situacao} data-ativo={usuario.is_active}>
                    {usuario.is_active ? 'Ativo' : 'Inativo'}
                </span>
            ),
        },
        { chave: 'acesso', titulo: 'Último acesso', renderizar: (usuario) => formatarDataHoraAuditoria(usuario.sincronizado_em) },
        {
            chave: 'acao',
            titulo: 'Ação',
            renderizar: (usuario) => (
                <Tooltip texto="Ver detalhes">
                    <button type="button" className={styles.ver} onClick={() => setUsuarioAberto(usuario)}
                        aria-label={`Ver detalhes de ${usuario.nome || usuario.email}`}>
                        <Eye size={13} />
                    </button>
                </Tooltip>
            ),
        },
    ];

    return (
        <div className={styles.usuarios}>
            <BarraFiltros>
                <CampoBusca valor={busca} aoAlterar={setBusca} placeholder="Buscar por nome ou e-mail..." />
                <Select
                    valor={filtroPapel}
                    aoAlterar={alterarPapel}
                    opcoes={OPCOES_PAPEL}
                    valorTodos="todos"
                    rotuloTodos="Todos os papéis"
                    ariaLabel="Filtrar usuários por papel"
                />
                {filtrandoAdmins && (
                    <Select
                        valor={filtroSetor}
                        aoAlterar={setFiltroSetor}
                        opcoes={opcoesSetor}
                        valorTodos="todos"
                        rotuloTodos="Todos os setores"
                        ariaLabel="Filtrar administradores por setor"
                    />
                )}
                <label className={styles.inativos}>
                    <input type="checkbox" checked={incluirInativos} onChange={(evento) => setIncluirInativos(evento.target.checked)} />
                    Mostrar inativos
                </label>
            </BarraFiltros>

            <AlertBanner tipo="erro" mensagem={erro} />

            <TabelaAdministracao
                carregando={carregando}
                rotuloCarregando="Carregando usuários..."
                colunas={colunas}
                dados={usuarios}
                mensagemVazia={filtrando
                    ? 'Nenhum usuário encontrado para os filtros aplicados.'
                    : 'Nenhum usuário encontrado.'}
            />

            <Paginacao {...paginacao} />

            {usuarioAberto && (
                <UsuarioModal
                    usuario={usuarioAberto}
                    aoFechar={() => setUsuarioAberto(null)}
                    aoAlterar={(atualizado) => { setUsuarioAberto(atualizado); recarregar(); }}
                />
            )}
        </div>
    );
}

export default UsuariosAdmin;
