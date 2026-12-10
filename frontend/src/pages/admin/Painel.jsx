import { useCallback, useEffect, useRef, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { api } from "../../api.js";
import { iniciais } from "../../formatos.js";
import Icone from "../../components/Icone.jsx";
import Aviso from "../../components/Aviso.jsx";
import MapaPainel from "../../components/MapaPainel.jsx";
import { TopoAdmin } from "../../components/LayoutAdmin.jsx";

const ATUALIZAR_MS = 60_000;
const COLUNAS = ["Entrada", "Saída alm.", "Volta alm.", "Saída"];

function Kpi({ rotulo, valor, total, texto, cor, aoVivo }) {
  return (
    <div className="adm-kpi">
      <div className="adm-kpi-rotulo">
        {rotulo}
        {aoVivo && <span className="pilula ok"><i className="bolinha" />ao vivo</span>}
      </div>
      <div className={`adm-kpi-valor ${cor || ""}`}>
        {valor}{total != null && <small> / {total}</small>}
      </div>
      <div className={`adm-kpi-texto ${cor || ""}`}>{texto}</div>
    </div>
  );
}

function Horario({ m, semEntrada }) {
  if (!m.horario) return <td className={`adm-hora vazio${semEntrada ? " falta" : ""}`}>--:--</td>;
  return (
    <td className={`adm-hora${m.ajustada ? " ajustada" : ""}`} title={m.ajustada ? "Ajustado pelo administrador" : undefined}>
      {m.horario}{m.ajustada && "*"}
    </td>
  );
}

function Linha({ l }) {
  const s = l.situacao;
  const semEntrada = s.codigo === "SEM_ENTRADA";
  return (
    <tr>
      <td>
        <div className="adm-quem-linha">
          <div className="adm-avatar">{iniciais(l.nome)}</div>
          <div><b>{l.nome}</b><span>{l.setor || "—"}</span></div>
        </div>
      </td>
      {l.observacao
        ? <td colSpan={4} className="adm-obs">{l.observacao}</td>
        : l.marcacoes.map((m) => <Horario key={m.tipo} m={m} semEntrada={semEntrada && m.tipo === "ENTRADA"} />)}
      <td>
        <span className={`pilula ${s.tom}`}>
          {s.icone ? <Icone nome={s.icone} tamanho={12} /> : s.tom !== "neutro" && <i className="bolinha" />}
          {s.texto}
        </span>
      </td>
    </tr>
  );
}

function Alerta({ a }) {
  return (
    <li className="adm-alerta">
      <Icone nome={a.icone} className={`tom-${a.tom}`} />
      <span>
        {a.partes.map((p, i) => (p.destaque ? <b key={i}>{p.texto}</b> : <span key={i}>{p.texto}</span>))}
      </span>
    </li>
  );
}

export default function Painel() {
  const { setContadores } = useOutletContext();
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState("");
  const [setor, setSetor] = useState("");
  const [busca, setBusca] = useState("");
  const [buscaAplicada, setBuscaAplicada] = useState("");
  const alertasRef = useRef(null);

  const parametros = new URLSearchParams();
  if (setor) parametros.set("setor", setor);
  if (buscaAplicada) parametros.set("busca", buscaAplicada);
  const consulta = parametros.toString();

  const carregar = useCallback(async () => {
    try {
      const d = await api.get(`/admin/resumo-dia${consulta ? `?${consulta}` : ""}`);
      setDados(d);
      setErro("");
      setContadores({ justificativas_pendentes: d.kpis.justificativas_pendentes });
    } catch (e) {
      setErro(e.message);
    }
  }, [consulta, setContadores]);

  useEffect(() => {
    carregar();
    const id = setInterval(carregar, ATUALIZAR_MS);
    return () => clearInterval(id);
  }, [carregar]);

  useEffect(() => {
    const id = setTimeout(() => setBuscaAplicada(busca.trim()), 300);
    return () => clearTimeout(id);
  }, [busca]);

  const k = dados?.kpis;
  const importantes = dados ? dados.alertas.filter((a) => a.tom !== "info").length : 0;

  return (
    <>
      <TopoAdmin subtitulo={dados?.data_extenso} titulo="Painel do dia">
        <label className="adm-busca">
          <Icone nome="search" tamanho={16} />
          <input type="search" placeholder="Buscar funcionário ou CPF…" value={busca}
            onChange={(e) => setBusca(e.target.value)} aria-label="Buscar funcionário ou CPF" />
        </label>
        <button className="sino escuro" aria-label={`Alertas: ${importantes}`}
          onClick={() => alertasRef.current?.scrollIntoView({ behavior: "smooth" })}>
          <Icone nome="bell" tamanho={22} />
          {importantes > 0 && <span className="sino-badge">{importantes}</span>}
        </button>
      </TopoAdmin>

      <main className="adm-conteudo">
        {erro && <Aviso tom="err">{erro}</Aviso>}
        {!dados ? <div className="adm-vazio">Carregando…</div> : (
          <>
            <section className="adm-kpis">
              <Kpi rotulo="Presentes agora" aoVivo valor={k.presentes} total={k.equipe}
                texto={`${k.percentual}% da equipe`} />
              <Kpi rotulo="No almoço" valor={k.no_almoco} texto={k.no_almoco_texto} />
              <Kpi rotulo="Atrasos hoje" valor={k.atrasos} texto={k.atrasos_texto} cor="warn" />
              <Kpi rotulo="Sem marcação" valor={k.sem_entrada} texto="não registraram entrada" cor="err" />
              <Kpi rotulo="Justificativas" valor={k.justificativas_pendentes} texto="aguardando análise" cor="ouro" />
            </section>

            <div className="adm-grade">
              <section className="adm-painel">
                <div className="adm-painel-topo">
                  <h3>Marcações de hoje</h3>
                  <div className="adm-acoes">
                    <label className="adm-chip">
                      <Icone nome="filter" tamanho={15} />
                      <select value={setor} onChange={(e) => setSetor(e.target.value)} aria-label="Setor">
                        <option value="">Todos os setores</option>
                        {dados.setores.map((s) => <option key={s} value={s}>{s}</option>)}
                      </select>
                    </label>
                    <a className="adm-chip" href={`/api/admin/resumo-dia.csv${consulta ? `?${consulta}` : ""}`} download>
                      <Icone nome="dl" tamanho={15} />Exportar
                    </a>
                  </div>
                </div>
                <div className="adm-tabela-rolagem">
                  <table className="adm-tabela">
                    <thead>
                      <tr><th>Funcionário</th>{COLUNAS.map((c) => <th key={c}>{c}</th>)}<th>Situação</th></tr>
                    </thead>
                    <tbody>
                      {dados.linhas.map((l) => <Linha key={l.funcionario_id} l={l} />)}
                    </tbody>
                  </table>
                  {dados.linhas.length === 0 && (
                    <div className="adm-vazio">
                      {setor || buscaAplicada ? "Ninguém encontrado com esse filtro." : "Nenhum funcionário ativo."}
                    </div>
                  )}
                </div>
                <div className="adm-rodape-painel">
                  <span>* horário ajustado pelo administrador</span>
                  <span>Atualizado às {dados.atualizado_em} · a cada 60 s</span>
                </div>
              </section>

              <div className="adm-coluna">
                <section className="adm-painel">
                  <div className="adm-painel-topo">
                    <h3>Onde marcaram</h3>
                    {dados.mapa.local && (
                      <span className="adm-dica">{dados.mapa.local.nome} · raio {dados.mapa.local.raio_m} m</span>
                    )}
                  </div>
                  <div className="adm-mapa-caixa"><MapaPainel mapa={dados.mapa} /></div>
                  <div className="adm-legenda">
                    <span><i style={{ background: "var(--ok)" }} />Dentro da área</span>
                    <span><i style={{ background: "var(--err)" }} />Tentativa bloqueada</span>
                  </div>
                </section>

                <section className="adm-painel" ref={alertasRef}>
                  <div className="adm-painel-topo"><h3>Alertas</h3></div>
                  <ul className="adm-alertas">
                    {dados.alertas.map((a, i) => <Alerta key={i} a={a} />)}
                  </ul>
                </section>
              </div>
            </div>
          </>
        )}
      </main>
    </>
  );
}
