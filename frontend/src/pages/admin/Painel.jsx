import { useSessao } from "../../sessao.jsx";

// Painel do admin: provisório até o passo 9 (tela 08).
export default function Painel() {
  const { usuario, sair } = useSessao();
  return (
    <main className="tela clara" style={{ maxWidth: 960 }}>
      <h1 className="titulo-tela">Painel do administrador</h1>
      <p className="dica espaco-m">Olá, {usuario.primeiro_nome}. O painel completo chega no passo 9.</p>
      <div className="empurra" style={{ maxWidth: 240 }}>
        <button className="btn btn-navy" onClick={sair}>Sair</button>
      </div>
    </main>
  );
}
