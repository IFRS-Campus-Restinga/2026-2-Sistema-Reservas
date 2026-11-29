import axios from 'axios';

export const removerUsuarioDosGrupos = async (usuarioId) => {
    await axios.delete(`/api/usuarios/${usuarioId}/grupos/`, { withCredentials: true });
};

export const definirAdministrador = async (usuarioId, setor) =>
    (await axios.put(`/api/usuarios/${usuarioId}/administrador/`, { setor: setor || null }, { withCredentials: true })).data;

export const removerAdministrador = async (usuarioId) =>
    (await axios.delete(`/api/usuarios/${usuarioId}/administrador/`, { withCredentials: true })).data;
