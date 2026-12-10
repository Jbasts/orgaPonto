// Formatação de minutos e ícones por tipo de marcação.
export function hhmm(minutos, { sinal = false } = {}) {
  const neg = minutos < 0;
  const total = Math.abs(Math.round(minutos));
  const texto = `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
  if (!sinal) return (neg ? "-" : "") + texto;
  return (neg ? "-" : "+") + texto;
}

export function duracao(minutos) {
  const total = Math.abs(Math.round(minutos));
  return `${Math.floor(total / 60)}h${String(total % 60).padStart(2, "0")}`;
}

// 524 → "8:44" (horas do dia, sem zero à esquerda)
export function horas(minutos) {
  const total = Math.abs(Math.round(minutos));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

// "2026-12-03" → "03/12/2026"
export function dataBr(iso) {
  const [a, m, d] = iso.split("-");
  return `${d}/${m}/${a}`;
}

export const ICONE_TIPO = {
  ENTRADA: "in",
  SAIDA_ALMOCO: "food",
  VOLTA_ALMOCO: "back",
  SAIDA: "out",
};

export const NOME_TIPO = {
  ENTRADA: "Entrada",
  SAIDA_ALMOCO: "Saída do almoço",
  VOLTA_ALMOCO: "Volta do almoço",
  SAIDA: "Saída",
};

export const ACAO_TIPO = {
  ENTRADA: "Registrar entrada",
  SAIDA_ALMOCO: "Registrar saída do almoço",
  VOLTA_ALMOCO: "Registrar volta do almoço",
  SAIDA: "Registrar saída",
};

export function iniciais(nome = "") {
  const partes = nome.trim().split(/\s+/);
  return ((partes[0]?.[0] || "") + (partes.length > 1 ? partes[partes.length - 1][0] : "")).toUpperCase();
}

export function nomeCurto(nome = "") {
  return nome.trim().split(/\s+/).slice(0, 2).join(" ");
}
