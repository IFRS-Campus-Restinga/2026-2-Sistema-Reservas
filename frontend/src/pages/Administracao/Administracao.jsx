import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { Shield } from "lucide-react";
import styles from "./Administracao.module.css";

import AbasAdmin from "../../components/Administracao/AbasAdmin/AbasAdmin";
import VeiculosAdmin from "../../components/Administracao/Veiculos/VeiculosAdmin";
import ReservasAdmin from "../../components/Administracao/Reservas/ReservasAdmin";
import RecursosAdmin from "../../components/Administracao/Recursos/RecursosAdmin";
import BlocosAdmin from "../../components/Administracao/Blocos/BlocosAdmin";
import AreasAdmin from "../../components/Administracao/Areas/AreasAdmin";
import TimetableAdmin from "../../components/Administracao/Timetable/TimetableAdmin";
import GruposGerenciador from "../../components/Grupos/GruposGerenciador/GruposGerenciador";
import AuditoriaAdmin from "../../components/Administracao/Auditoria/AuditoriaAdmin";
import SolicitacoesAdmin from "../../components/Administracao/Solicitacoes/SolicitacoesAdmin";
import CadastrosAdmin from "../../components/Administracao/Cadastros/CadastrosAdmin";
import UsuariosAdmin from "../../components/Administracao/Usuarios/UsuariosAdmin";

const abas = [
  { 
    id: "solicitacoes", 
    rotulo: "Solicitações" 
  },
  {
    id: "reservas",
    rotulo: "Reservas",
  },
  {
    id: "recursos",
    rotulo: "Recursos",
  },
  {
    id: "veiculos",
    rotulo: "Veículos",
  },
  {
    id: "blocos",
    rotulo: "Blocos",
  },
  {
    id: "areas",
    rotulo: "Áreas",
  },
  {
    id: "grupos",
    rotulo: "Grupos",
  },
  {
    id: "usuarios",
    rotulo: "Usuários",
  },
  {
    id: "cadastros",
    rotulo: "Cadastros",
  },
  {
    id: "timetable",
    rotulo: "Timetable",
  },
  {
    id: "auditoria",
    rotulo: "Auditoria",
  }
];

function Administracao() {
  const location = useLocation();

  const [abaAtiva, setAbaAtiva] = useState(
    location.state?.aba || "solicitacoes"
  );

  useEffect(() => {
    if (location.state?.aba) {
      setAbaAtiva(location.state.aba);
    }
  }, [location.state]);

  return (
    <div className={styles.pagina}>
      <div className={styles.faixaAdministrativa}>
        <Shield size={14} aria-hidden="true" />
        <span>Painel administrativo · acesso restrito</span>
      </div>

      <AbasAdmin
        abas={abas}
        abaAtiva={abaAtiva}
        aoSelecionar={setAbaAtiva}
      />

      <div className={styles.conteudo}>
        {abaAtiva === "solicitacoes" && (<SolicitacoesAdmin solicitacaoInicial={location.state?.solicitacaoInicial}/>)}

        {abaAtiva === "reservas" && (
                  <ReservasAdmin />
                )}

        {abaAtiva === "recursos" && (
          <RecursosAdmin />
        )}

        {abaAtiva === "veiculos" && (
          <VeiculosAdmin />
        )}

        {abaAtiva === "blocos" && (
          <BlocosAdmin />
        )}

        {abaAtiva === "areas" && (
          <AreasAdmin />
        )}

        {abaAtiva === "grupos" && (
          <GruposGerenciador />
        )}

        {abaAtiva === "usuarios" && (
          <UsuariosAdmin />
        )}

        {abaAtiva === "cadastros" && (
          <CadastrosAdmin />
        )}
        
        {abaAtiva === "timetable" && (
          <TimetableAdmin />)}

        {abaAtiva === "auditoria" && (
          <AuditoriaAdmin />
        )}
      </div>
    </div>
  );
}

export default Administracao;
