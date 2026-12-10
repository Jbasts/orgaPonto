import { useState } from "react";
import { api } from "../api.js";
import { useSessao } from "../sessao.jsx";
import { iniciais } from "../formatos.js";
import Aviso from "../components/Aviso.jsx";
import BarraAbas from "../components/BarraAbas.jsx";

export default function Perfil() {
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
    <div className="app-func">
      <main className="conteudo-func" style={{ paddingTop: 28 }}>
        <div className="cabecalho-tela">
          <div className="avatar-grande claro">{iniciais(usuario.nome)}</div>
          <div>
            <h1 className="titulo-tela" style={{ fontSize: 22 }}>{usuario.nome}</h1>
            <div className="dica" style={{ fontSize: 14 }}>{usuario.email}</div>
          </div>
        </div>
        <div className="cartao pilha">
          <div className="rotulo-cartao">E-mail</div>
          {usuario.email_confirmado
            ? <Aviso tom="ok">E-mail confirmado.</Aviso>
            : <>
                <Aviso tom="warn" icone="mail">E-mail ainda não confirmado.</Aviso>
                <button className="btn btn-contorno" onClick={reenviar}>Reenviar link de confirmação</button>
              </>}
          {aviso && <Aviso tom={aviso.tom}>{aviso.texto}</Aviso>}
        </div>
        <p className="dica">Para corrigir nome, e-mail ou endereço, fale com o RH.</p>
        <button className="btn btn-navy" onClick={sair}>Sair</button>
      </main>
      <BarraAbas />
    </div>
  );
}
