import { Navigate, Route, Routes } from "react-router-dom";
import { useSessao } from "./sessao.jsx";
import Login from "./pages/Login.jsx";
import ResultadoEntrada from "./pages/ResultadoEntrada.jsx";
import PrimeiroAcesso from "./pages/PrimeiroAcesso.jsx";
import ConfirmarEmail from "./pages/ConfirmarEmail.jsx";
import SemLocalizacao from "./pages/SemLocalizacao.jsx";
import Hoje from "./pages/Hoje.jsx";
import PainelAdmin from "./pages/admin/Painel.jsx";
import NovaJustificativa from "./pages/NovaJustificativa.jsx";
import Perfil from "./pages/Perfil.jsx";
import Historico from "./pages/Historico.jsx";
import Justificativas from "./pages/Justificativas.jsx";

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
      <Route path="/admin/*" element={<Protegida perfil="ADMIN"><PainelAdmin /></Protegida>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
