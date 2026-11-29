import axios from 'axios';

const SETORES_URL = '/api/setores/';
const config = { withCredentials: true };

export const criarSetor = async (dados) => (await axios.post(SETORES_URL, dados, config)).data;

export const atualizarSetor = async (id, dados) => (await axios.put(`${SETORES_URL}${id}/`, dados, config)).data;

export const excluirSetor = async (id) => {
    await axios.delete(`${SETORES_URL}${id}/`, config);
};
