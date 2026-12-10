import { Navigate, Route, Routes } from "react-router-dom";
import { useSessao } from "./sessao.jsx";
import Login from "./pages/Login.jsx";
import ResultadoEntrada from "./pages/ResultadoEntrada.jsx";
import PrimeiroAcesso from "./pages/PrimeiroAcesso.jsx";
import ConfirmarEmail from "./pages/ConfirmarEmail.jsx";
import SemLocalizacao from "./pages/SemLocalizacao.jsx";
import Hoje from "./pages/Hoje.jsx";
import PainelAdmin from "./pages/admin/Painel.jsx";
import EmBreve from "./pages/admin/EmBreve.jsx";
import LayoutAdmin from "./components/LayoutAdmin.jsx";
import NovaJustificativa from "./pages/NovaJustificativa.jsx";
import Perfil from "./pages/Perfil.jsx";
import Historico from "./pages/Historico.jsx";
import Justificativas from "./pages/Justificativas.jsx";

// Itens da sidebar do admin que chegam nos próximos passos: [caminho, título, passo]
const EM_BREVE = [
  ["espelho", "Espelho de ponto", 10],
  ["justificativas", "Justificativas", 11],
  ["banco-de-horas", "Banco de horas", 10],
  ["relatorios", "Relatórios", 10],
  ["funcionarios", "Funcionários", 13],
  ["jornadas", "Jornadas e feriados", 13],
  ["locais", "Locais (cerca virtual)", 13],
  ["log", "Log de acessos", 13],
  ["backup", "Backup", 12],
  ["configuracoes", "Configurações", 13],
];

function destinoInicial(usuario) {
  if (!usuario) return "/login";
  if (usuario.pendencias.length) return "/primeiro-acesso";
  return usuario.perfil === "ADMIN" ? "/admin" : "/";
}

// perfil: "FUNCIONARIO" | "ADMIN" | undefined (qualquer logado)
function Protegida({ perfil, permitirPendencias = false, children }) {
  const { usuario, carregando } = useSessao();
  if (carregando) return <div className="carregando" aria-busy="true" />;
  if (!usuario) return <Navigate to="/login" replace />;
  if (usuario.pendencias.length && !permitirPendencias) return <Navigate to="/primeiro-acesso" replace />;
  if (perfil && usuario.perfil !== perfil) return <Navigate to={destinoInicial(usuario)} replace />;
  return children;
}

function SomenteDeslogado({ children }) {
  const { usuario, carregando } = useSessao();
  if (carregando) return <div className="carregando" aria-busy="true" />;
  return usuario ? <Navigate to={destinoInicial(usuario)} replace /> : children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<SomenteDeslogado><Login /></SomenteDeslogado>} />
      <Route path="/localizacao" element={<SemLocalizacao />} />
      <Route path="/confirmar-email" element={<ConfirmarEmail />} />
      <Route
        path="/primeiro-acesso"
        element={<Protegida permitirPendencias><PrimeiroAcesso /></Protegida>}
      />
      <Route path="/entrada" element={<Protegida perfil="FUNCIONARIO"><ResultadoEntrada /></Protegida>} />
      <Route path="/" element={<Protegida perfil="FUNCIONARIO"><Hoje /></Protegida>} />
      <Route path="/perfil" element={<Protegida perfil="FUNCIONARIO"><Perfil /></Protegida>} />
      <Route path="/historico" element={<Protegida perfil="FUNCIONARIO"><Historico /></Protegida>} />
      <Route path="/justificativas" element={<Protegida perfil="FUNCIONARIO"><Justificativas /></Protegida>} />
      <Route
        path="/justificativas/nova"
        element={<Protegida perfil="FUNCIONARIO"><NovaJustificativa /></Protegida>}
      />
      <Route path="/admin" element={<Protegida perfil="ADMIN"><LayoutAdmin /></Protegida>}>
        <Route index element={<PainelAdmin />} />
        {EM_BREVE.map(([caminho, titulo, passo]) => (
          <Route key={caminho} path={caminho} element={<EmBreve titulo={titulo} passo={passo} />} />
        ))}
        <Route path="*" element={<Navigate to="/admin" replace />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
