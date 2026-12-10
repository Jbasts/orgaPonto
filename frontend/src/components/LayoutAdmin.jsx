import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { api } from "../api.js";
import { useSessao } from "../sessao.jsx";
import { iniciais } from "../formatos.js";
import Icone from "./Icone.jsx";

const ATUALIZAR_MS = 60_000;

const MENU = [
  { itens: [
    { para: "/admin", icone: "grid", rotulo: "Painel", fim: true },
    { para: "/admin/espelho", icone: "clock", rotulo: "Espelho de ponto" },
    { para: "/admin/justificativas", icone: "msg", rotulo: "Justificativas", badge: "justificativas_pendentes" },
    { para: "/admin/banco-de-horas", icone: "hourglass", rotulo: "Banco de horas" },
    { para: "/admin/relatorios", icone: "chart", rotulo: "Relatórios" },
  ] },
  { titulo: "Cadastros", itens: [
    { para: "/admin/funcionarios", icone: "users", rotulo: "Funcionários" },
    { para: "/admin/jornadas", icone: "cal", rotulo: "Jornadas e feriados" },
    { para: "/admin/locais", icone: "pin", rotulo: "Locais (cerca virtual)" },
  ] },
  { titulo: "Segurança", itens: [
    { para: "/admin/log", icone: "shield", rotulo: "Log de acessos" },
    { para: "/admin/backup", icone: "db", rotulo: "Backup" },
    { para: "/admin/configuracoes", icone: "gear", rotulo: "Configurações" },
  ] },
];

// Layout do admin (desktop): sidebar da tela 08 + conteúdo da página.
export default function LayoutAdmin() {
  const { usuario, sair } = useSessao();
  const [contadores, setContadores] = useState({});

  useEffect(() => {
    let ativo = true;
    const carregar = () => api.get("/admin/contadores").then((c) => ativo && setContadores(c)).catch(() => {});
    carregar();
    const id = setInterval(carregar, ATUALIZAR_MS);
    return () => { ativo = false; clearInterval(id); };
  }, []);

  return (
    <div className="adm">
      <aside className="adm-lateral">
        <div className="logo adm-logo">
          <div className="logo-marca"><b>OT</b></div>
          <div className="logo-txt">Orga Ponto<small>Administração</small></div>
        </div>
        <nav>
          {MENU.map((grupo, i) => (
            <div key={i}>
              {grupo.titulo && <div className="adm-grupo">{grupo.titulo}</div>}
              {grupo.itens.map((item) => (
                <NavLink key={item.para} to={item.para} end={item.fim}
                  className={({ isActive }) => `adm-nav${isActive ? " ativo" : ""}`}>
                  <Icone nome={item.icone} />
                  {item.rotulo}
                  {item.badge && contadores[item.badge] > 0 && (
                    <span className="adm-badge">{contadores[item.badge]}</span>
                  )}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="adm-rodape">
          <div className="adm-avatar ouro">{iniciais(usuario.nome)}</div>
          <div className="adm-quem">
            <b>{usuario.primeiro_nome}</b>
            <span>{usuario.email}</span>
          </div>
          <button className="botao-icone" title="Sair" aria-label="Sair" onClick={sair}>
            <Icone nome="out" />
          </button>
        </div>
      </aside>
      <div className="adm-principal">
        <Outlet context={{ setContadores }} />
      </div>
    </div>
  );
}

export function TopoAdmin({ subtitulo, titulo, children }) {
  return (
    <header className="adm-topo">
      <div>
        {subtitulo && <div className="adm-subtitulo">{subtitulo}</div>}
        <h1>{titulo}</h1>
      </div>
      <div className="adm-topo-dir">{children}</div>
    </header>
  );
}
