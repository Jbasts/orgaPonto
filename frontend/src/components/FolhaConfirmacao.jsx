import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useLocalizacao } from "../hooks/useLocalizacao.js";
import { ICONE_TIPO, duracao } from "../formatos.js";
import Icone from "./Icone.jsx";
import Aviso from "./Aviso.jsx";

const RAIO_PX = 110;

function Mapa({ previa }) {
  // Mapa esquemático: cerca no centro e o celular na posição relativa (sem serviço externo de mapas).
  let x = 0, y = 0;
  if (previa?.dx_m != null && previa.raio_m) {
    x = Math.max(-170, Math.min(170, (previa.dx_m / previa.raio_m) * RAIO_PX));
    y = Math.max(-170, Math.min(170, (-previa.dy_m / previa.raio_m) * RAIO_PX));
  }
  return (
    <div className="mapa" aria-hidden="true">
      <div className="rua vertical" />
      <div className="rua horizontal" />
      <div className="cerca" style={{ width: RAIO_PX * 2, height: RAIO_PX * 2 }} />
      <div className="alfinete" />
      {previa?.dx_m != null && <div className="eu" style={{ transform: `translate(${x}px, ${y}px)` }} />}
    </div>
  );
}

// Tela 05: confirmação antes de cada marcação manual.
export default function FolhaConfirmacao({ tipo, rotulo, onFechar, onRegistrada }) {
  const navigate = useNavigate();
  const { estado, coords, pedir } = useLocalizacao();
  const [previa, setPrevia] = useState(null);
  const [erro, setErro] = useState(null);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    if (coords) api.post("/ponto/previa", coords).then(setPrevia).catch((e) => setErro(e.message));
  }, [coords]);

  useEffect(() => {
    const esc = (e) => e.key === "Escape" && onFechar();
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [onFechar]);

  async function confirmar() {
    setEnviando(true);
    setErro(null);
    try {
      const r = await api.post("/ponto/marcar", { tipo, ...coords });
      onRegistrada(r);
    } catch (e) {
      setErro(e.message);
      if (e.codigo === "FORA_DE_ORDEM" || e.codigo === "JA_EXISTIA") onRegistrada(null);
    } finally {
      setEnviando(false);
    }
  }

  const semGps = estado !== "ok" && estado !== "pedindo";
  const pode = previa?.dentro && previa.tipo === tipo && !enviando;

  return (
    <div className="sobreposicao" role="dialog" aria-modal="true" aria-labelledby="titulo-folha">
      <Mapa previa={previa} />
      <div className="folha">
        <div className="alca" />
        <div className="folha-topo">
          <div className="icone-tipo proximo"><Icone nome={ICONE_TIPO[tipo]} tamanho={26} /></div>
          <div style={{ flex: 1 }}>
            <div className="dica" style={{ fontSize: 13 }}>Confirmar marcação</div>
            <h2 id="titulo-folha" className="titulo-folha">{rotulo}</h2>
          </div>
          <div className="hora-folha">{previa?.horario || "--:--"}</div>
        </div>

        <div className="chips">
          {estado === "pedindo" && <span className="chip info"><Icone nome="pin" tamanho={14} /> Obtendo localização…</span>}
          {semGps && <span className="chip err"><Icone nome="pin-off" tamanho={14} /> Sem localização</span>}
          {previa && (
            <span className={`chip ${previa.dentro ? "ok" : "err"}`}>
              <Icone nome="pin" tamanho={14} />
              {previa.dentro ? "Dentro da área" : "Fora da área"}
              {previa.distancia_m != null && ` · ${previa.distancia_m} m`}
            </span>
          )}
          {previa?.intervalo_minutos != null && (
            <span className="chip info">Intervalo: {duracao(previa.intervalo_minutos)}</span>
          )}
        </div>

        {previa?.aviso && <Aviso tom="warn">{previa.aviso}</Aviso>}
        {previa && !previa.dentro && previa.mensagem && <Aviso tom="err">{previa.mensagem}</Aviso>}
        {semGps && (
          <Aviso tom="err" icone="pin-off">
            Ative a localização para marcar.{" "}
            <button className="link" style={{ color: "inherit", textDecoration: "underline" }}
              onClick={() => navigate("/localizacao", { state: { voltarPara: "/" } })}>Como ativar</button>
          </Aviso>
        )}
        {erro && <Aviso tom="err">{erro}</Aviso>}
        <Aviso tom="info">
          Após confirmar, o horário não pode ser alterado por você. Em caso de erro, envie uma
          justificativa ao administrador.
        </Aviso>

        {(semGps || (previa && !previa.dentro)) && (
          <div className="pilha">
            {previa?.motivo === "PRECISAO_BAIXA" && (
              <button className="btn btn-contorno" onClick={pedir}><Icone nome="refresh" /> Tentar de novo</button>
            )}
            <button className="link" style={{ color: "var(--navy)" }}
              onClick={() => navigate(`/justificativas/nova?categoria=SERVICO_EXTERNO&tipo=${tipo}`)}>
              Estou fora da empresa (serviço externo)
            </button>
          </div>
        )}

        <div className="folha-botoes">
          <button className="btn btn-contorno" onClick={onFechar}>Cancelar</button>
          <button className="btn btn-ouro" onClick={confirmar} disabled={!pode}>
            <Icone nome="check" /> {enviando ? "Registrando…" : "Confirmar"}
          </button>
        </div>
      </div>
    </div>
  );
}
