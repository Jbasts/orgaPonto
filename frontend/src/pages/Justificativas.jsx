import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { dataBr } from "../formatos.js";
import Icone from "../components/Icone.jsx";
import Aviso from "../components/Aviso.jsx";
import BarraAbas from "../components/BarraAbas.jsx";

const TOM = { PENDENTE: "warn", APROVADA: "ok", RECUSADA: "err" };

function CartaoJustificativa({ j }) {
  return (
    <li className="cartao pilha cartao-just">
      <div className="cartao-just-topo">
        <b>{j.dia_semana}, {dataBr(j.data_referencia)}</b>
        <span className={`pilula ${TOM[j.status]}`}>{j.status_rotulo}</span>
      </div>
      <div className="cartao-just-linha">
        {j.categoria_rotulo} · {j.tipo_rotulo}{j.horario_sugerido && ` · ${j.horario_sugerido}`}
      </div>
      <p className="cartao-just-texto">{j.descricao}</p>
      {j.resposta_admin && (
        <Aviso tom={TOM[j.status] === "err" ? "err" : "info"}>
          <b>Resposta do administrador:</b> {j.resposta_admin}
        </Aviso>
      )}
      <div className="cartao-just-rodape">
        <span>Enviada em {j.criado_em}{j.analisado_em && ` · analisada em ${j.analisado_em}`}</span>
        {j.anexo && (
          <a className="link" href={`/api/justificativas/${j.id}/anexo`} target="_blank" rel="noopener noreferrer">
            <Icone nome="doc" tamanho={16} /> {j.anexo === "image" ? "Ver foto" : "Ver PDF"}
          </a>
        )}
      </div>
    </li>
  );
}

// "Minhas justificativas" (aba Justificativas).
export default function Justificativas() {
  const navigate = useNavigate();
  const [lista, setLista] = useState(null);
  const [erro, setErro] = useState(null);

  useEffect(() => {
    api.get("/justificativas").then((r) => setLista(r.justificativas)).catch((e) => setErro(e.message));
  }, []);

  return (
    <div className="app-func">
      <main className="conteudo-func" style={{ paddingTop: 28 }}>
        <h1 className="titulo-tela grande">Justificativas</h1>
        <button className="btn btn-ouro" onClick={() => navigate("/justificativas/nova")}>
          <Icone nome="msg" tamanho={20} /> Nova justificativa
        </button>
        {erro && <Aviso tom="err">{erro}</Aviso>}
        {lista === null && !erro && <p className="dica">Carregando…</p>}
        {lista?.length === 0 && (
          <div className="cartao pilha">
            <p>Você ainda não enviou nenhuma justificativa.</p>
            <p className="dica" style={{ fontSize: 14 }}>
              Esqueceu de marcar ou estava em serviço externo? Envie uma justificativa e o administrador ajusta o
              horário se aprovar. Você também pode justificar direto pelo <Link className="link" to="/historico">histórico</Link>.
            </p>
          </div>
        )}
        {lista?.length > 0 && <ul className="lista-just">{lista.map((j) => <CartaoJustificativa key={j.id} j={j} />)}</ul>}
      </main>
      <BarraAbas />
    </div>
  );
}
