import axios from 'axios';

export const removerUsuarioDosGrupos = async (usuarioId) => {
    await axios.delete(`/api/usuarios/${usuarioId}/grupos/`, { withCredentials: true });
};
