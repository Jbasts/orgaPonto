import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSessao } from "../sessao.jsx";
import { useLocalizacao } from "../hooks/useLocalizacao.js";
import { useRelogioServidor } from "../hooks/useRelogioServidor.js";
import { ACAO_TIPO, ICONE_TIPO, NOME_TIPO, duracao, hhmm, iniciais, nomeCurto } from "../formatos.js";
import Icone from "../components/Icone.jsx";
import Aviso from "../components/Aviso.jsx";
import BarraAbas from "../components/BarraAbas.jsx";
import FolhaConfirmacao from "../components/FolhaConfirmacao.jsx";

function SituacaoLocal({ estado, area }) {
  if (estado === "pedindo") return <span className="local-pill">Localizando…</span>;
  if (estado !== "ok") return <span className="local-pill err"><Icone nome="pin-off" tamanho={15} /> Sem localização</span>;
  if (!area) return <span className="local-pill"><Icone nome="pin" tamanho={15} /> …</span>;
  return area.dentro
    ? <span className="local-pill"><Icone nome="pin" tamanho={15} /> Na empresa</span>
    : <span className="local-pill err"><Icone nome="pin" tamanho={15} /> Fora da área</span>;
}

function LinhaMarcacao({ item }) {
  const classe = item.estado === "feito" ? "feito" : item.estado === "proximo" ? "proximo" : "pendente";
  let direita = null;
  if (item.estado === "feito" && item.situacao) {
    const tom = item.situacao.tom;
    direita = <span className={`pilula ${tom}`}>{tom === "ok" ? "OK" : item.situacao.texto}</span>;
  } else if (item.estado === "pendente") {
    direita = <span className="dica" style={{ fontSize: 14 }}>
      {item.tipo === "VOLTA_ALMOCO" ? "mín. 1h" : `prev. ${item.previsto}`}
    </span>;
  }
  return (
    <li className="marcacao-linha">
      <div className={`icone-tipo ${classe}`}><Icone nome={ICONE_TIPO[item.tipo]} tamanho={22} /></div>
      <div style={{ flex: 1, minWidth: 0 }}>
        <div className="marcacao-rotulo">
          {item.rotulo}
          {item.automatica && <span className="etiqueta">automática</span>}
          {item.ajustada && <span className="etiqueta ajustada" title={item.motivo_ajuste || ""}>ajustada *</span>}
        </div>
        <div className={`marcacao-hora ${classe}`}>
          {item.horario || (item.estado === "proximo" ? "agora" : "--:--")}
        </div>
      </div>
      {direita}
    </li>
  );
}

// Tela 04: "Meu dia".
export default function Hoje() {
  const navigate = useNavigate();
  const { usuario } = useSessao();
  const relogio = useRelogioServidor();
  const { estado: estadoGps, coords } = useLocalizacao();
  const [dia, setDia] = useState(null);
  const [carregadoEm, setCarregadoEm] = useState(Date.now());
  const [, setTique] = useState(0);
  const [area, setArea] = useState(null);
  const [folha, setFolha] = useState(null);
  const [avisoTopo, setAvisoTopo] = useState(null);
  const [verAvisos, setVerAvisos] = useState(false);
  const [erro, setErro] = useState(null);

  const carregar = useCallback(async () => {
    try {
      setDia(await api.get("/ponto/hoje"));
      setCarregadoEm(Date.now());
      setErro(null);
    } catch (e) {
      setErro(e.message);
    }
  }, []);

  useEffect(() => {
    carregar();
    const aoVoltar = () => document.visibilityState === "visible" && carregar();
    document.addEventListener("visibilitychange", aoVoltar);
    const relogioMinuto = setInterval(() => setTique((t) => t + 1), 30000);
    return () => {
      document.removeEventListener("visibilitychange", aoVoltar);
      clearInterval(relogioMinuto);
    };
  }, [carregar]);

  useEffect(() => {
    if (coords) api.post("/ponto/previa", coords).then(setArea).catch(() => {});
  }, [coords]);

  function registrada(r) {
    setFolha(null);
    if (r) {
      const avisos = r.avisos?.length ? ` ${r.avisos.join(" ")}` : "";
      setAvisoTopo({ tom: r.avisos?.length ? "warn" : "ok", texto: `${NOME_TIPO[r.tipo]} registrada às ${r.horario}.${avisos}` });
    }
    carregar();
  }

  if (!dia) {
    return (
      <div className="app-func">
        <main className="conteudo-func">{erro ? <Aviso tom="err">{erro}</Aviso> : <p className="dica">Carregando…</p>}</main>
        <BarraAbas />
      </div>
    );
  }

  const decorrido = dia.contando ? Math.floor((Date.now() - carregadoEm) / 60000) : 0;
  const trabalhado = dia.trabalhado_minutos + decorrido;
  const progresso = Math.min(100, (trabalhado / (dia.jornada.meta_minutos || 1)) * 100);
  const proxima = dia.proxima;
  const avisos = [
    ...dia.avisos,
    ...(!usuario.email_confirmado ? [{ tipo: "EMAIL", texto: `Confirme seu e-mail (${usuario.email}) pelo link que enviamos. Reenvie em Perfil.` }] : []),
  ];

  return (
    <div className="app-func">
      <header className="topo-func">
        <div className="topo-linha">
          <div className="avatar-grande">{iniciais(usuario.nome)}</div>
          <div style={{ flex: 1 }}>
            <div className="ola">Olá,</div>
            <div className="nome-topo">{nomeCurto(usuario.nome)}</div>
          </div>
          <button className="sino" aria-label={`Avisos (${avisos.length})`} onClick={() => setVerAvisos((v) => !v)}>
            <Icone nome="bell" tamanho={26} />
            {avisos.length > 0 && <span className="sino-badge">{avisos.length}</span>}
          </button>
        </div>

        <div className="topo-numeros">
          <div>
            <div className="rotulo-topo">Trabalhado hoje</div>
            <div className="numero-grande">{hhmm(trabalhado)}</div>
          </div>
          <div style={{ textAlign: "right" }}>
            <div className="rotulo-topo">Banco de horas</div>
            <div className={`numero-banco${dia.banco_minutos < 0 ? " negativo" : ""}`}>
              {hhmm(dia.banco_minutos, { sinal: true })}
            </div>
          </div>
        </div>
        <div className="barra-progresso"><i style={{ width: `${progresso}%` }} /></div>
        <div className="legenda-progresso">
          <span>{dia.jornada.entrada}</span><span>Meta {duracao(dia.jornada.meta_minutos)}</span><span>{dia.jornada.saida}</span>
        </div>
      </header>

      <main className="conteudo-func">
        {verAvisos && (
          <div className="cartao pilha">
            <div className="rotulo-cartao">Avisos</div>
            {avisos.length === 0 && <p className="dica">Nenhum aviso.</p>}
            {avisos.map((a, i) => <Aviso key={i} tom={a.tipo === "AJUSTE" ? "info" : "warn"}>{a.texto}</Aviso>)}
          </div>
        )}
        {avisoTopo && <Aviso tom={avisoTopo.tom}>{avisoTopo.texto}</Aviso>}
        {erro && <Aviso tom="err">{erro}</Aviso>}
        {!dia.dia_util && proxima && (
          <Aviso tom="info">Hoje não é dia de jornada. As marcações contam como hora extra.</Aviso>
        )}

        {proxima ? (
          <section className="cartao-proxima">
            <div className="proxima-topo">
              <span className="pilula-ouro"><span className="ponto" /> Próxima marcação</span>
              <SituacaoLocal estado={estadoGps} area={area} />
            </div>
            <h2 className="proxima-titulo">{proxima.rotulo}</h2>
            <button className="btn btn-navy btn-marcar" onClick={() => setFolha(proxima)}>
              <Icone nome={ICONE_TIPO[proxima.tipo]} tamanho={22} />
              {ACAO_TIPO[proxima.tipo]} · {relogio.hora}
            </button>
          </section>
        ) : (
          <section className="cartao-proxima concluido">
            <h2 className="proxima-titulo">Dia completo ✓</h2>
            <p className="dica" style={{ fontSize: 14 }}>Todas as marcações de hoje foram feitas. Bom descanso!</p>
          </section>
        )}

        <ul className="cartao linha-tempo">
          {dia.linha_do_tempo.map((item) => <LinhaMarcacao key={item.tipo} item={item} />)}
        </ul>

        <button className="btn btn-claro" onClick={() => navigate("/justificativas/nova")}>
          <Icone nome="msg" tamanho={20} /> Justificar um ponto
        </button>
      </main>

      <BarraAbas />

      {folha && (
        <FolhaConfirmacao tipo={folha.tipo} rotulo={folha.rotulo}
          onFechar={() => setFolha(null)} onRegistrada={registrada} />
      )}
    </div>
  );
}
