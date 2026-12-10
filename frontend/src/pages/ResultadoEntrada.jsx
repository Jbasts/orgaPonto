import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useSessao } from "../sessao.jsx";
import Icone from "../components/Icone.jsx";

// Tela 03: entrada registrada (ou bloqueada pela localização).
export default function ResultadoEntrada() {
  const { state } = useLocation();
  const navigate = useNavigate();
  const { usuario } = useSessao();
  const entrada = state?.entrada;
  if (!entrada || entrada.status === "JA_EXISTIA") return <Navigate to="/" replace />;

  const registrada = entrada.status === "REGISTRADA";
  const bloqueio = entrada.bloqueio;

  return (
    <main className="tela escura-lisa">
      <div style={{ marginTop: "12vh" }}>
        <div className={`selo ${registrada ? "ok" : "err"}`}>
          <i><Icone nome={registrada ? "check" : "pin-off"} tamanho={44} espessura={2.6} /></i>
        </div>
      </div>

      {registrada ? (
        <>
          <div className="rotulo-ouro espaco-g">Entrada registrada</div>
          <div className="hora-grande">{entrada.horario}</div>
          <p className="saudacao">
            {entrada.saudacao}, <b>{usuario?.primeiro_nome}</b>! Bom trabalho.
          </p>
          <dl className="detalhes">
            <div><dt>Local</dt><dd>{entrada.local} · {entrada.distancia_m} m</dd></div>
            <div><dt>Aparelho</dt><dd>{entrada.aparelho}</dd></div>
            <div>
              <dt>Situação</dt>
              <dd className={`tom-${entrada.situacao.tom}`}>{entrada.situacao.texto}</dd>
            </div>
          </dl>
        </>
      ) : (
        <>
          <div className="rotulo-ouro espaco-g">Entrada não registrada</div>
          <p className="saudacao" style={{ fontSize: 17 }}>{bloqueio?.mensagem}</p>
          {bloqueio?.distancia_m != null && (
            <dl className="detalhes">
              <div><dt>Local</dt><dd>{entrada.local}</dd></div>
              <div><dt>Sua distância</dt><dd>{bloqueio.distancia_m} m</dd></div>
              <div><dt>Raio permitido</dt><dd>{bloqueio.raio_m} m</dd></div>
            </dl>
          )}
          <p className="saudacao" style={{ fontSize: 14 }}>
            A tentativa foi registrada. Você pode tentar de novo pela tela do seu ponto.
          </p>
        </>
      )}

      <div className="empurra espaco-g pilha">
        <button className="btn btn-ouro" onClick={() => navigate("/", { replace: true })}>
          Ir para o meu ponto
        </button>
        {!registrada && bloqueio?.motivo === "SEM_LOCALIZACAO" && (
          <button className="btn btn-contorno" onClick={() => navigate("/localizacao", { state: { voltarPara: "/" } })}>
            Como ativar a localização
          </button>
        )}
        {!registrada && (
          <button className="btn btn-contorno"
            onClick={() => navigate("/justificativas/nova?categoria=SERVICO_EXTERNO", { replace: true })}>
            Estou fora da empresa (serviço externo)
          </button>
        )}
      </div>
    </main>
  );
}
