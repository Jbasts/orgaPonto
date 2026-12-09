import { useState } from "react";
import { api } from "../api.js";
import { useSessao } from "../sessao.jsx";
import Aviso from "../components/Aviso.jsx";

// Home do funcionário: provisória até o passo 7 (tela 04).
export default function Hoje() {
  const { usuario, sair } = useSessao();
  const [aviso, setAviso] = useState(null);

  async function reenviar() {
    try {
      const r = await api.post("/email/reenviar");
      setAviso({ tom: "ok", texto: r.mensagem });
    } catch (e) {
      setAviso({ tom: "err", texto: e.message });
    }
  }

  return (
    <main className="tela clara">
      <h1 className="titulo-tela">Olá, {usuario.primeiro_nome}</h1>
      <p className="dica espaco-m">A tela "Meu dia" chega no passo 7.</p>
      {!usuario.email_confirmado && (
        <div className="espaco-m pilha">
          <Aviso tom="warn" icone="mail">Confirme seu e-mail ({usuario.email}) pelo link que enviamos.</Aviso>
          <button className="btn btn-contorno" onClick={reenviar}>Reenviar link de confirmação</button>
        </div>
      )}
      {aviso && <div className="espaco-m"><Aviso tom={aviso.tom}>{aviso.texto}</Aviso></div>}
      <div className="empurra"><button className="btn btn-navy" onClick={sair}>Sair</button></div>
    </main>
  );
}
