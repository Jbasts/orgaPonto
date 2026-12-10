import { useEffect } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useSessao } from "../sessao.jsx";
import { useLocalizacao } from "../hooks/useLocalizacao.js";
import Icone from "../components/Icone.jsx";
import Aviso from "../components/Aviso.jsx";

const ehIphone = /iPhone|iPad|iPod/.test(navigator.userAgent);
const ehAndroid = /Android/.test(navigator.userAgent);

const mensagens = {
  negado: { tom: "err", texto: "A localização está bloqueada para este site. Siga os passos abaixo e toque em “Tentar novamente”." },
  indisponivel: { tom: "warn", texto: "Não conseguimos sua posição. Confira se o GPS do celular está ligado." },
  timeout: { tom: "warn", texto: "O GPS demorou para responder. Vá para perto de uma janela e tente de novo." },
  sem_suporte: { tom: "err", texto: "Este navegador não oferece localização. Use o Chrome (Android) ou o Safari (iPhone)." },
  inseguro: { tom: "err", texto: "O site precisa ser aberto em HTTPS para o celular liberar o GPS." },
};

function Passo({ titulo, destaque, children }) {
  return (
    <div className={`passo-ativar${destaque ? " destaque" : ""}`}>
      <Icone nome="phone" tamanho={18} />
      <span><b>{titulo}:</b> {children}</span>
    </div>
  );
}

// Tela 02: sem localização não registra.
export default function SemLocalizacao() {
  const navigate = useNavigate();
  const { state } = useLocation();
  const { usuario } = useSessao();
  const { estado, pedir } = useLocalizacao();
  const voltarPara = state?.voltarPara || (usuario ? "/" : "/login");

  useEffect(() => {
    if (estado === "ok") navigate(voltarPara, { replace: true });
  }, [estado, navigate, voltarPara]);

  function servicoExterno() {
    if (usuario) navigate("/justificativas/nova?categoria=SERVICO_EXTERNO");
    else navigate("/login?externo=1");
  }

  const aviso = mensagens[estado];
  return (
    <main className="tela clara centro">
      <div className="icone-redondo err" style={{ marginTop: "6vh" }}>
        <Icone nome="pin-off" tamanho={56} />
      </div>
      <h2 className="titulo-tela" style={{ marginTop: 28 }}>Ative sua localização</h2>
      <p className="texto-apoio">
        O registro de ponto só é liberado com a localização ligada. Ela é usada <b>apenas no momento
        da marcação</b> para confirmar que você está na empresa.
      </p>

      {aviso && <div className="espaco-m" style={{ textAlign: "left" }}><Aviso tom={aviso.tom}>{aviso.texto}</Aviso></div>}

      <div className="cartao espaco-m pilha" style={{ textAlign: "left" }}>
        <div className="rotulo-cartao">Como ativar</div>
        <Passo titulo="Android" destaque={ehAndroid}>
          puxe a barra de notificações e toque em “Local”. Depois, no Chrome, toque no cadeado ao lado
          do endereço › Permissões › Local › Permitir.
        </Passo>
        <Passo titulo="iPhone" destaque={ehIphone}>
          Ajustes › Privacidade › Serviços de Localização (ligado) › Safari › “Ao Usar o App”.
          Se ainda negar: Ajustes › Safari › Localização › Permitir.
        </Passo>
      </div>

      <div className="empurra pilha espaco-g">
        <button className="btn btn-navy" onClick={pedir} disabled={estado === "pedindo"}>
          <Icone nome="pin" tamanho={20} /> {estado === "pedindo" ? "Obtendo localização…" : "Tentar novamente"}
        </button>
        <button className="btn btn-contorno" onClick={servicoExterno}>
          Estou fora da empresa (serviço externo)
        </button>
      </div>
    </main>
  );
}
