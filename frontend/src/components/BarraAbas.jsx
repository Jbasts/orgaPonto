import { NavLink } from "react-router-dom";
import Icone from "./Icone.jsx";

const ABAS = [
  ["/", "home", "Hoje"],
  ["/historico", "list", "Histórico"],
  ["/justificativas", "msg", "Justificativas"],
  ["/perfil", "user", "Perfil"],
];

export default function BarraAbas() {
  return (
    <nav className="barra-abas" aria-label="Navegação">
      {ABAS.map(([para, icone, rotulo]) => (
        <NavLink key={para} to={para} end className={({ isActive }) => `aba${isActive ? " ativa" : ""}`}>
          <Icone nome={icone} tamanho={24} />
          {rotulo}
        </NavLink>
      ))}
    </nav>
  );
}
