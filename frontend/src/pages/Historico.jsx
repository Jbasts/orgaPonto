import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { NOME_TIPO, dataBr, hhmm, horas } from "../formatos.js";
import Aviso from "../components/Aviso.jsx";
import BarraAbas from "../components/BarraAbas.jsx";

const MODOS = [["semana", "Semana"], ["mes", "Mês"], ["periodo", "Período"]];
const JUSTIFICAVEIS = ["INCOMPLETO", "FALTA", "ATRASO"];
const STATUS_JUST = { PENDENTE: "pendente", APROVADA: "aprovada", RECUSADA: "recusada" };

function Horarios({ dia }) {
  if (dia.marcacoes.every((m) => !m.horario)) {
    return <span className="dia-texto">{dia.ocorrencia || (dia.status === "FALTA" ? "Sem marcações" : "—")}</span>;
  }
  return (
    <span className="dia-horarios">
      {dia.marcacoes.map((m, i) => (
        <span key={m.tipo}>
          {i > 0 && " · "}
          {m.horario
            ? <span className={m.ajustada ? "hora-ajustada" : ""}>{m.horario}{m.ajustada && "*"}</span>
            : <span className={dia.status === "EM_ANDAMENTO" ? "hora-vazia" : "hora-falta"}>--:--</span>}
        </span>
      ))}
    </span>
  );
}

function DetalheDia({ dia, onJustificar }) {
  const ajustadas = dia.marcacoes.filter((m) => m.ajustada);
  return (
    <div className="dia-detalhe">
      <dl className="dia-grade">
        {dia.marcacoes.map((m) => (
          <div key={m.tipo}><dt>{NOME_TIPO[m.tipo]}</dt><dd>{m.horario ? `${m.horario}${m.ajustada ? "*" : ""}` : "--:--"}</dd></div>
        ))}
        <div><dt>Trabalhado</dt><dd>{horas(dia.trabalhado_minutos)}</dd></div>
        {dia.status !== "EM_ANDAMENTO" && (
          <div><dt>Saldo do dia</dt><dd className={dia.saldo_minutos < 0 ? "neg" : "pos"}>{hhmm(dia.saldo_minutos, { sinal: true })}</dd></div>
        )}
      </dl>
      {ajustadas.map((m) => (
        <Aviso key={m.tipo} tom="info">
          {NOME_TIPO[m.tipo]} ajustada pelo administrador. Motivo: {m.motivo_ajuste}.
          {m.observacao_ajuste && <> {m.observacao_ajuste}</>}
        </Aviso>
      ))}
      {dia.ocorrencia && <Aviso tom="info">{dia.ocorrencia}</Aviso>}
      {dia.justificativas.map((j) => (
        <Aviso key={j.id} tom={j.status === "RECUSADA" ? "err" : j.status === "APROVADA" ? "ok" : "warn"}>
          Justificativa {STATUS_JUST[j.status]} para este dia.
        </Aviso>
      ))}
      {JUSTIFICAVEIS.includes(dia.status) && (
        <button className="btn btn-contorno" onClick={onJustificar}>Justificar este dia</button>
      )}
    </div>
  );
}

// Tela 06: histórico.
export default function Historico() {
  const navigate = useNavigate();
  const [modo, setModo] = useState("semana");
  const [ref, setRef] = useState(null);
  const [intervalo, setIntervalo] = useState({ inicio: "", fim: "" });
  const [dados, setDados] = useState(null);
  const [aberto, setAberto] = useState(null);
  const [erro, setErro] = useState(null);
  const [carregando, setCarregando] = useState(false);

  const carregar = useCallback(async (consulta) => {
    setCarregando(true);
    setErro(null);
    try {
      setDados(await api.get(`/ponto/historico?${new URLSearchParams(consulta)}`));
      setAberto(null);
    } catch (e) {
      setErro(e.message);
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    if (modo !== "periodo") carregar(ref ? { modo, ref } : { modo });
  }, [modo, ref, carregar]);

  function trocarModo(novo) {
    setModo(novo);
    setRef(null);
    if (novo === "periodo") setDados(null);
  }

  function verPeriodo(e) {
    e.preventDefault();
    carregar({ modo: "periodo", ...intervalo });
  }

  function justificar(dia) {
    const consulta = new URLSearchParams({ data: dia.data });
    if (dia.faltando.length) consulta.set("tipo", dia.faltando[0]);
    if (dia.status === "ATRASO") consulta.set("categoria", "ATRASO");
    navigate(`/justificativas/nova?${consulta}`);
  }

  const t = dados?.totais;
  return (
    <div className="app-func">
      <main className="conteudo-func" style={{ paddingTop: 28 }}>
        <h1 className="titulo-tela grande">Histórico</h1>

        <div className="segmentos" role="tablist">
          {MODOS.map(([valor, rotulo]) => (
            <button key={valor} role="tab" aria-selected={modo === valor}
              className={`segmento${modo === valor ? " ativo" : ""}`} onClick={() => trocarModo(valor)}>
              {rotulo}
            </button>
          ))}
        </div>

        {modo === "periodo" ? (
          <form className="filtro-periodo" onSubmit={verPeriodo}>
            <label>De<input type="date" value={intervalo.inicio} required
              onChange={(e) => setIntervalo((i) => ({ ...i, inicio: e.target.value }))} /></label>
            <label>Até<input type="date" value={intervalo.fim} required
              onChange={(e) => setIntervalo((i) => ({ ...i, fim: e.target.value }))} /></label>
            <button className="btn btn-navy" disabled={carregando}>Ver</button>
          </form>
        ) : dados && (
          <div className="navegar-periodo">
            <button className="link" onClick={() => setRef(dados.anterior)}>‹ Anterior</button>
            <span>{modo === "mes" ? dados.titulo : `Semana de ${dataBr(dados.inicio).slice(0, 5)}`}</span>
            <button className="link" disabled={!dados.proximo} onClick={() => setRef(dados.proximo)}>Próxima ›</button>
          </div>
        )}

        {erro && <Aviso tom="err">{erro}</Aviso>}

        {t && (
          <div className="totais">
            <div className="total"><span>Trabalhado</span><b>{hhmm(t.trabalhado_minutos)}</b></div>
            <div className="total"><span>Previsto</span><b>{hhmm(t.previsto_minutos)}</b></div>
            <div className="total">
              <span>Saldo</span>
              <b className={t.saldo_minutos < 0 ? "neg" : "pos"}>{hhmm(t.saldo_minutos, { sinal: true })}</b>
            </div>
          </div>
        )}

        {dados && (
          <section className="cartao lista-dias" aria-busy={carregando}>
            <header className="lista-dias-topo">
              <h2>{dados.titulo}</h2>
              <span>Ent · Alm · Volta · Saída</span>
            </header>
            {dados.dias.length === 0 && <p className="dica" style={{ padding: 18 }}>Nenhum dia de trabalho neste período.</p>}
            <ul>
              {dados.dias.map((dia) => {
                const ehAberto = aberto === dia.data;
                return (
                  <li key={dia.data} className={`linha-dia${["INCOMPLETO", "FALTA"].includes(dia.status) ? " alerta" : ""}`}>
                    <button className="linha-dia-botao" aria-expanded={ehAberto}
                      onClick={() => setAberto(ehAberto ? null : dia.data)}>
                      <span className="dia-nome"><b>{dia.dia_semana}</b><small>{dia.dia}</small></span>
                      <Horarios dia={dia} />
                      <span className={`pilula ${dia.status_tom}`}>
                        {dia.status === "OK" ? horas(dia.trabalhado_minutos) : dia.status_rotulo}
                      </span>
                    </button>
                    {ehAberto && <DetalheDia dia={dia} onJustificar={() => justificar(dia)} />}
                  </li>
                );
              })}
            </ul>
          </section>
        )}

        <p className="dica" style={{ fontSize: 14 }}>
          * horário ajustado pelo administrador. Toque no dia para ver o motivo.
        </p>
      </main>
      <BarraAbas />
    </div>
  );
}
