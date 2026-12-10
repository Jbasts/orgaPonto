import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { useLocalizacao } from "../hooks/useLocalizacao.js";
import Icone from "../components/Icone.jsx";
import Aviso from "../components/Aviso.jsx";

export const CATEGORIAS = [
  ["ESQUECIMENTO", "Esqueci de marcar"],
  ["ATESTADO", "Atestado médico"],
  ["SERVICO_EXTERNO", "Serviço externo"],
  ["PROBLEMA_APP", "Problema no app"],
  ["ATRASO", "Atraso"],
  ["OUTRO", "Outro"],
];

export const MARCACOES = [
  ["ENTRADA", "Entrada"],
  ["SAIDA_ALMOCO", "Saída almoço"],
  ["VOLTA_ALMOCO", "Volta almoço"],
  ["SAIDA", "Saída"],
];

// Tela 07 (o anexo de foto/PDF entra no passo 8).
export default function NovaJustificativa() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const categoriaInicial = params.get("categoria") || "ESQUECIMENTO";
  const externo = categoriaInicial === "SERVICO_EXTERNO";
  // No serviço externo a localização (se houver) vai junto, só para o log.
  const { coords } = useLocalizacao({ automatico: externo });

  const [form, setForm] = useState({
    data_referencia: "", categoria: categoriaInicial, tipo_marcacao: "", horario_sugerido: "", descricao: "",
  });
  const [maxData, setMaxData] = useState("");
  const [erros, setErros] = useState([]);
  const [enviando, setEnviando] = useState(false);
  const [enviada, setEnviada] = useState(null);

  useEffect(() => {
    api.get("/justificativas/sugestao").then((s) => {
      setMaxData(s.data);
      setForm((f) => ({
        ...f,
        data_referencia: params.get("data") || s.data,
        tipo_marcacao: params.get("tipo") || s.tipo_marcacao || "",
        horario_sugerido: externo ? s.horario : "",
      }));
    }).catch(() => {});
  }, [params, externo]);

  const alterar = (campo) => (e) => setForm((f) => ({ ...f, [campo]: e.target ? e.target.value : e }));

  async function enviar(e) {
    e.preventDefault();
    setErros([]);
    setEnviando(true);
    try {
      const r = await api.post("/justificativas", { ...form, ...(coords || {}) });
      setEnviada(r.mensagem);
    } catch (erro) {
      setErros(erro.dados.erros || [erro.message]);
    } finally {
      setEnviando(false);
    }
  }

  if (enviada) {
    return (
      <main className="tela clara centro">
        <div className="icone-redondo ok" style={{ marginTop: "12vh" }}><Icone nome="check" tamanho={52} /></div>
        <h2 className="titulo-tela" style={{ marginTop: 28 }}>Justificativa enviada</h2>
        <p className="texto-apoio">{enviada} Você acompanha a resposta em “Justificativas”.</p>
        {externo && (
          <p className="texto-apoio">O ponto <b>não</b> foi marcado: o administrador lança o horário se aprovar.</p>
        )}
        <div className="empurra espaco-g">
          <button className="btn btn-ouro" onClick={() => navigate("/", { replace: true })}>Ir para o meu ponto</button>
        </div>
      </main>
    );
  }

  return (
    <main className="tela clara">
      <header className="cabecalho-tela">
        <button className="botao-icone escuro" onClick={() => navigate(-1)} aria-label="Voltar">
          <Icone nome="in" tamanho={26} style={{ transform: "scaleX(-1)" }} />
        </button>
        <h1 className="titulo-tela">Nova justificativa</h1>
      </header>

      <form className="form espaco-m" onSubmit={enviar} noValidate>
        <div className="campo">
          <label htmlFor="dia">Dia</label>
          <div className="entrada">
            <Icone nome="cal" />
            <input id="dia" type="date" max={maxData} value={form.data_referencia}
              onChange={alterar("data_referencia")} />
          </div>
        </div>

        <fieldset className="campo">
          <legend>Tipo</legend>
          <div className="grade-opcoes">
            {CATEGORIAS.map(([valor, rotulo]) => (
              <button type="button" key={valor} aria-pressed={form.categoria === valor}
                className={`opcao${form.categoria === valor ? " marcada" : ""}`}
                onClick={() => alterar("categoria")(valor)}>
                {rotulo}
              </button>
            ))}
          </div>
        </fieldset>

        <div className="campo">
          <label htmlFor="marcacao">Horário correto (sugestão)</label>
          <div className="duas-colunas">
            <div className="entrada">
              <select id="marcacao" value={form.tipo_marcacao} onChange={alterar("tipo_marcacao")}>
                <option value="">Dia inteiro</option>
                {MARCACOES.map(([v, r]) => <option key={v} value={v}>{r}</option>)}
              </select>
            </div>
            <div className="entrada">
              <Icone nome="clock" />
              <input type="time" aria-label="Horário" value={form.horario_sugerido}
                onChange={alterar("horario_sugerido")} disabled={!form.tipo_marcacao} />
            </div>
          </div>
        </div>

        <div className="campo">
          <label htmlFor="descricao">Descrição</label>
          <textarea id="descricao" className="area-texto" rows={4} maxLength={1000}
            placeholder={externo ? "Ex.: visita técnica no cliente X, das 8h às 12h." : "Conte o que aconteceu."}
            value={form.descricao} onChange={alterar("descricao")} />
        </div>

        {erros.length > 0 && (
          <Aviso tom="err">
            {erros.length === 1 ? erros[0] : <ul className="lista-erros">{erros.map((x) => <li key={x}>{x}</li>)}</ul>}
          </Aviso>
        )}

        <button className="btn btn-ouro espaco-m" disabled={enviando}>
          {enviando ? "Enviando…" : "Enviar para o administrador"}
        </button>
      </form>
    </main>
  );
}
