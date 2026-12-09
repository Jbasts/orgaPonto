import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useLocalizacao } from "../hooks/useLocalizacao.js";
import Icone from "../components/Icone.jsx";
import Aviso from "../components/Aviso.jsx";

// Tela 02 (versão inicial; o passo 6 completa com instruções e serviço externo).
export default function SemLocalizacao() {
  const navigate = useNavigate();
  const { estado, pedir } = useLocalizacao();

  useEffect(() => {
    if (estado === "ok") navigate(-1);
  }, [estado, navigate]);

  return (
    <main className="tela clara centro">
      <div style={{ marginTop: "8vh" }}>
        <div className="selo err"><i><Icone nome="pin-off" tamanho={40} /></i></div>
      </div>
      <h2 className="titulo-tela espaco-m">Ative sua localização</h2>
      <p className="dica espaco-m" style={{ fontSize: 15, lineHeight: 1.5 }}>
        O ponto só é registrado com a localização ligada e dentro da área da empresa.
      </p>
      <div className="espaco-m" style={{ textAlign: "left" }}>
        {estado === "inseguro" && <Aviso tom="warn">O site precisa estar em HTTPS para o celular liberar o GPS.</Aviso>}
        {estado === "negado" && <Aviso tom="err">Você bloqueou a localização para este site. Libere nas configurações do navegador.</Aviso>}
        {estado === "timeout" && <Aviso tom="warn">O GPS demorou para responder. Tente de novo perto de uma janela.</Aviso>}
        {estado === "indisponivel" && <Aviso tom="warn">Localização indisponível. Ligue o GPS do celular.</Aviso>}
      </div>
      <div className="empurra pilha espaco-g">
        <button className="btn btn-navy" onClick={pedir} disabled={estado === "pedindo"}>
          <Icone nome="refresh" /> {estado === "pedindo" ? "Obtendo…" : "Tentar novamente"}
        </button>
        <button className="btn btn-contorno" onClick={() => navigate(-1)}>Voltar</button>
      </div>
    </main>
  );
}
