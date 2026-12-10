import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { useSessao } from "../sessao.jsx";
import { useLocalizacao } from "../hooks/useLocalizacao.js";
import { useRelogioServidor } from "../hooks/useRelogioServidor.js";
import Logo from "../components/Logo.jsx";
import Icone from "../components/Icone.jsx";
import Aviso from "../components/Aviso.jsx";

export function mascararCpf(valor) {
  const d = valor.replace(/\D/g, "").slice(0, 11);
  return d
    .replace(/^(\d{3})(\d)/, "$1.$2")
    .replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3")
    .replace(/\.(\d{3})(\d)/, ".$1-$2");
}

function StatusLocalizacao({ estado, area, onTentar }) {
  if (estado === "pedindo") return <Aviso tom="info" icone="pin">Obtendo sua localização…</Aviso>;
  if (estado !== "ok") {
    return (
      <Aviso tom="err" icone="pin-off">
        Localização desativada.{" "}
        <Link to="/localizacao" className="link" style={{ color: "inherit", textDecoration: "underline" }}>
          Como ativar
        </Link>
      </Aviso>
    );
  }
  if (!area) return <Aviso tom="info" icone="pin">Localização ativa · conferindo a área…</Aviso>;
  if (area.dentro) return <Aviso tom="ok" icone="pin">Localização ativa · Dentro da área da empresa</Aviso>;
  if (area.motivo === "PRECISAO_BAIXA") {
    return (
      <Aviso tom="warn" icone="pin">
        Sinal de GPS fraco.{" "}
        <button type="button" className="link" style={{ color: "inherit", textDecoration: "underline" }} onClick={onTentar}>
          Tentar de novo
        </button>
      </Aviso>
    );
  }
  return (
    <Aviso tom="warn" icone="pin">
      Fora da área da empresa{area.distancia_m != null ? ` (${area.distancia_m} m)` : ""}. A entrada não será registrada.
    </Aviso>
  );
}

export default function Login() {
  const navigate = useNavigate();
  const { setUsuario } = useSessao();
  const { estado, coords, pedir } = useLocalizacao();
  const relogio = useRelogioServidor();
  const [cpf, setCpf] = useState("");
  const [senha, setSenha] = useState("");
  const [verSenha, setVerSenha] = useState(false);
  const [area, setArea] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState(null);
  const [ajudaSenha, setAjudaSenha] = useState(false);
  const [params, setParams] = useSearchParams();
  const externo = params.get("externo") === "1";

  useEffect(() => {
    setArea(null);
    if (coords) api.post("/publico/localizacao", coords).then(setArea).catch(() => {});
  }, [coords]);

  async function entrar(evento, { semLocalizacao = false } = {}) {
    evento?.preventDefault();
    if (!coords && !semLocalizacao && !externo) {
      navigate("/localizacao", { state: { voltarPara: "/login" } });
      return;
    }
    setErro(null);
    setEnviando(true);
    try {
      const dados = await api.post("/login", { cpf, senha, servico_externo: externo, ...(coords || {}) });
      setUsuario(dados.usuario);
      if (dados.usuario.pendencias.length) navigate("/primeiro-acesso", { replace: true });
      else if (dados.usuario.perfil === "ADMIN") navigate("/admin", { replace: true });
      else if (externo) navigate("/justificativas/nova?categoria=SERVICO_EXTERNO", { replace: true });
      else if (dados.entrada?.status === "JA_EXISTIA") navigate("/", { replace: true });
      else navigate("/entrada", { replace: true, state: { entrada: dados.entrada } });
    } catch (e) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  const podeEnviar = cpf.replace(/\D/g, "").length === 11 && senha.length > 0 && !enviando;

  return (
    <main className="tela escura">
      <Logo />

      <section style={{ marginTop: 56 }}>
        <div className="data-longa">{relogio.dataLonga}</div>
        <div className="relogio">
          {relogio.hora}<span>:{relogio.segundos}</span>
        </div>
        {relogio.jornada && <div className="subtexto">Jornada de hoje: {relogio.jornada}</div>}
      </section>

      <form className="form espaco-g" onSubmit={entrar} noValidate>
        <div className="campo">
          <label htmlFor="cpf">CPF</label>
          <div className="entrada">
            <Icone nome="user" />
            <input
              id="cpf" inputMode="numeric" autoComplete="username" placeholder="000.000.000-00"
              value={cpf} onChange={(e) => setCpf(mascararCpf(e.target.value))}
            />
          </div>
        </div>
        <div className="campo">
          <label htmlFor="senha">Senha</label>
          <div className="entrada">
            <Icone nome="lock" />
            <input
              id="senha" type={verSenha ? "text" : "password"} autoComplete="current-password"
              placeholder="Sua senha" value={senha} onChange={(e) => setSenha(e.target.value)}
            />
            <button
              type="button" className="botao-icone" onClick={() => setVerSenha((v) => !v)}
              aria-label={verSenha ? "Esconder senha" : "Mostrar senha"}
            >
              <Icone nome={verSenha ? "eye-off" : "eye"} />
            </button>
          </div>
        </div>

        {externo ? (
          <Aviso tom="info" icone="info">
            Serviço externo: entre para enviar a justificativa. O ponto não será marcado agora.{" "}
            <button type="button" className="link" style={{ color: "inherit", textDecoration: "underline" }}
              onClick={() => setParams({})}>
              Cancelar
            </button>
          </Aviso>
        ) : (
          <StatusLocalizacao estado={estado} area={area} onTentar={pedir} />
        )}
        {erro && <Aviso tom="err">{erro}</Aviso>}
        {ajudaSenha && (
          <Aviso tom="info">Para redefinir a senha, fale com o RH ou com o administrador do sistema.</Aviso>
        )}
      </form>

      <div className="empurra pilha espaco-g">
        <button className="btn btn-ouro" onClick={entrar} disabled={!podeEnviar}>
          <Icone nome="in" tamanho={20} />
          {enviando ? "Entrando…" : externo ? "Entrar e justificar" : "Entrar e registrar entrada"}
        </button>
        <div className="rodape-links">
          <button type="button" className="link" onClick={() => setAjudaSenha((v) => !v)}>
            Esqueci minha senha
          </button>
          {" · "}
          <button
            type="button" className="link" disabled={!podeEnviar}
            onClick={(e) => entrar(e, { semLocalizacao: true })}
          >
            Acesso do administrador
          </button>
        </div>
      </div>
    </main>
  );
}
