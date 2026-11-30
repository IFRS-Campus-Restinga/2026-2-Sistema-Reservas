import Modal from '../../Modal/Modal';
import Botao from '../../../Botao/Botao';
import GruposUsuario from './GruposUsuario';
import PapelAdminUsuario from './PapelAdminUsuario';
import { useUsuario } from '../../../../hooks/useUsuario';
import { ehAdministradorMaster } from '../../../../utils/permissoes';
import { PAPEL_USUARIO_LABEL } from '../../../../utils/usuario';
import { formatarDataHoraAuditoria } from '../../../../utils/auditoria';
import styles from './UsuarioModal.module.css';

function UsuarioModal({ usuario, aoFechar, aoAlterar }) {
    const master = ehAdministradorMaster(useUsuario());
    const informacoes = [
        ['Perfil no HUB', PAPEL_USUARIO_LABEL[usuario.perfil_acesso] ?? (usuario.perfil_acesso || '-')],
        ['Papel no sistema', PAPEL_USUARIO_LABEL[usuario.papel] ?? usuario.papel],
        ...(usuario.papel === 'admin' ? [['Setor', usuario.administrador?.master ? 'Admin geral (master)' : usuario.administrador?.setor ?? 'Admin geral']] : []),
        ['Situação', usuario.is_active ? 'Ativo' : 'Inativo'],
        ['Último acesso', formatarDataHoraAuditoria(usuario.sincronizado_em)],
    ];

    return (
        <Modal
            aberto
            titulo="Usuário"
            aoFechar={aoFechar}
            variante="largo"
            rodape={<Botao titulo="Fechar" aoClicar={aoFechar} />}
        >
            <div className={styles.usuario}>
                <div className={styles.identificacao}>
                    <strong>{usuario.nome || usuario.email}</strong>
                    {usuario.nome && <span>{usuario.email}</span>}
                </div>

                <dl className={styles.informacoes}>
                    {informacoes.map(([rotulo, valor]) => (
                        <div key={rotulo}>
                            <dt>{rotulo}</dt>
                            <dd>{valor}</dd>
                        </div>
                    ))}
                </dl>

                {master && <PapelAdminUsuario key={usuario.papel} usuario={usuario} aoAlterar={aoAlterar} />}

                <GruposUsuario usuario={usuario} />
            </div>
        </Modal>
    );
}

export default UsuarioModal;
