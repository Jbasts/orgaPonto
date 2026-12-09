import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { useSessao } from "../sessao.jsx";
import Icone from "../components/Icone.jsx";
import Logo from "../components/Logo.jsx";

// Destino do link enviado por e-mail.
export default function ConfirmarEmail() {
  const [params] = useSearchParams();
  const { recarregar } = useSessao();
  const [estado, setEstado] = useState({ status: "enviando" });
  const enviado = useRef(false);

  useEffect(() => {
    if (enviado.current) return; // StrictMode chama o efeito duas vezes em dev
    enviado.current = true;
    api.get("/sessao") // pega o token CSRF antes do POST
      .then(() => api.post("/email/confirmar", { token: params.get("token") || "" }))
      .then((r) => { setEstado({ status: "ok", mensagem: r.mensagem }); recarregar(); })
      .catch((e) => setEstado({ status: "erro", mensagem: e.message }));
  }, [params, recarregar]);

  const ok = estado.status === "ok";
  return (
    <main className="tela escura-lisa">
      <Logo />
      <div style={{ marginTop: "14vh" }}>
        <div className={`selo ${estado.status === "erro" ? "err" : "ok"}`}>
          <i><Icone nome={estado.status === "erro" ? "x" : "mail"} tamanho={40} espessura={2.4} /></i>
        </div>
        <div className="rotulo-ouro espaco-g">
          {estado.status === "enviando" ? "Confirmando…" : ok ? "E-mail confirmado" : "Não foi possível confirmar"}
        </div>
        {estado.mensagem && <p className="saudacao">{estado.mensagem}</p>}
      </div>
      <div className="empurra espaco-g">
        <Link to="/" className="btn btn-ouro" style={{ textDecoration: "none" }}>Abrir o Orga Ponto</Link>
      </div>
    </main>
  );
}
