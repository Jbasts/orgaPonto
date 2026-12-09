import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSessao } from "../sessao.jsx";
import { useLocalizacao } from "../hooks/useLocalizacao.js";
import Icone from "../components/Icone.jsx";
import Aviso from "../components/Aviso.jsx";

function CampoSenha({ id, rotulo, valor, onChange, autoComplete }) {
  const [ver, setVer] = useState(false);
  return (
    <div className="campo">
      <label htmlFor={id}>{rotulo}</label>
      <div className="entrada">
        <Icone nome="lock" />
        <input id={id} type={ver ? "text" : "password"} value={valor} autoComplete={autoComplete}
          onChange={(e) => onChange(e.target.value)} />
        <button type="button" className="botao-icone" onClick={() => setVer((v) => !v)}
          aria-label={ver ? "Esconder senha" : "Mostrar senha"}>
          <Icone nome={ver ? "eye-off" : "eye"} />
        </button>
      </div>
    </div>
  );
}

export default function PrimeiroAcesso() {
  const navigate = useNavigate();
  const { usuario, setUsuario, sair } = useSessao();
  const ehAdmin = usuario?.perfil === "ADMIN";
  const { coords } = useLocalizacao({ automatico: !ehAdmin });
  const [senhaAtual, setSenhaAtual] = useState("");
  const [nova, setNova] = useState("");
  const [confirmacao, setConfirmacao] = useState("");
  const [aceite, setAceite] = useState(false);
  const [erros, setErros] = useState([]);
  const [enviando, setEnviando] = useState(false);

  if (!usuario?.pendencias.length) return <Navigate to={ehAdmin ? "/admin" : "/"} replace />;
  const trocarSenha = usuario.pendencias.includes("TROCAR_SENHA");
  const aceitar = usuario.pendencias.includes("ACEITE_LGPD");

  async function concluir(e) {
    e.preventDefault();
    setErros([]);
    setEnviando(true);
    try {
      const dados = await api.post("/primeiro-acesso", {
        senha_atual: senhaAtual, nova_senha: nova, confirmacao, aceite_lgpd: aceite, ...(coords || {}),
      });
      setUsuario(dados.usuario);
      if (ehAdmin) navigate("/admin", { replace: true });
      else navigate("/entrada", { replace: true, state: { entrada: dados.entrada, emailEnviado: dados.email_enviado } });
    } catch (erro) {
      setErros(erro.dados.erros || [erro.message]);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="tela clara">
      <h1 className="titulo-tela">Primeiro acesso</h1>
      <p className="dica" style={{ marginTop: 6, fontSize: 14 }}>
        Olá, {usuario.primeiro_nome}! Antes de começar, {trocarSenha ? "crie sua senha pessoal" : ""}
        {trocarSenha && aceitar ? " e " : ""}{aceitar ? "leia o termo de uso da localização" : ""}.
      </p>

      <form className="form espaco-m" onSubmit={concluir} noValidate>
        {trocarSenha && (
          <div className="cartao form">
            <CampoSenha id="atual" rotulo="Senha atual (a que você recebeu)" valor={senhaAtual}
              onChange={setSenhaAtual} autoComplete="current-password" />
            <CampoSenha id="nova" rotulo="Nova senha" valor={nova} onChange={setNova} autoComplete="new-password" />
            <CampoSenha id="confirmacao" rotulo="Confirmar nova senha" valor={confirmacao}
              onChange={setConfirmacao} autoComplete="new-password" />
            <p className="dica">Mínimo de 8 caracteres, com letras e números.</p>
          </div>
        )}

        {aceitar && (
          <div className="cartao form">
            <h3 style={{ color: "var(--navy)", display: "flex", gap: 8, alignItems: "center" }}>
              <Icone nome="shield" /> Uso da sua localização (LGPD)
            </h3>
            <div className="texto-termo">
              <p>O Orga Ponto usa a localização do seu celular <b>somente no momento em que você registra o ponto</b> (entrada, almoço e saída) e na tela de login, para confirmar que você está na área da empresa.</p>
              <p>Não acompanhamos sua localização fora desses momentos. Guardamos as coordenadas, a precisão do GPS, a distância até a empresa, o IP e o aparelho de cada marcação, para cumprir a legislação trabalhista e evitar fraudes.</p>
              <p>Esses dados são vistos apenas pelo RH/administração da Orga Tecnologia. Você pode pedir acesso ou correção dos seus dados ao RH a qualquer momento.</p>
            </div>
            <label className="checagem">
              <input type="checkbox" checked={aceite} onChange={(e) => setAceite(e.target.checked)} />
              Li e concordo com o uso da minha localização no registro do ponto.
            </label>
          </div>
        )}

        {erros.length > 0 && (
          <Aviso tom="err">
            {erros.length === 1 ? erros[0] : <ul className="lista-erros">{erros.map((x) => <li key={x}>{x}</li>)}</ul>}
          </Aviso>
        )}

        <button className="btn btn-navy" disabled={enviando}>
          {enviando ? "Salvando…" : ehAdmin ? "Concluir" : "Concluir e registrar entrada"}
        </button>
        <button type="button" className="btn btn-contorno" onClick={sair}>Sair</button>
      </form>
    </main>
  );
}
