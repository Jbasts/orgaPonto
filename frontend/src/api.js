// Única porta de acesso à API. Envia o cookie de sessão e o token CSRF.
let csrfToken = null;

export function definirCsrf(token) {
  if (token) csrfToken = token;
}

export class ErroApi extends Error {
  constructor(status, dados) {
    super(dados?.mensagem || "Não foi possível falar com o servidor.");
    this.status = status;
    this.codigo = dados?.erro;
    this.dados = dados || {};
  }
}

async function requisitar(metodo, caminho, corpo) {
  const opcoes = {
    method: metodo,
    credentials: "same-origin",
    headers: { Accept: "application/json" },
  };
  if (metodo !== "GET") {
    opcoes.headers["Content-Type"] = "application/json";
    if (csrfToken) opcoes.headers["X-CSRFToken"] = csrfToken;
    opcoes.body = JSON.stringify(corpo ?? {});
  }
  let resposta;
  try {
    resposta = await fetch(`/api${caminho}`, opcoes);
  } catch {
    throw new ErroApi(0, { erro: "OFFLINE", mensagem: "Sem conexão com a internet." });
  }
  const dados = await resposta.json().catch(() => ({}));
  definirCsrf(dados.csrf_token);
  if (!resposta.ok) throw new ErroApi(resposta.status, dados);
  return dados;
}

export const api = {
  get: (caminho) => requisitar("GET", caminho),
  post: (caminho, corpo) => requisitar("POST", caminho, corpo),
};
