import { formatarValidadeMembro } from '../gruposUtils';
import styles from './CampoValidadeMembro.module.css';

function CampoValidadeMembro({ membro, grupo, rotulo, aoAlterar }) {
    return (
        <div className={styles.campo}>
            <input
                type="date"
                className={styles.input}
                defaultValue={membro.data_fim_validade ?? ''}
                min={grupo.data_inicio_validade}
                max={grupo.data_fim_validade ?? undefined}
                onChange={aoAlterar}
                aria-label={rotulo}
            />
            <span className={styles.dica}>{formatarValidadeMembro(membro, grupo)}</span>
        </div>
    );
}

export default CampoValidadeMembro;
