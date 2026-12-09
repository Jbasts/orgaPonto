"""Regras de validação do cadastro de funcionário e admin."""
import re
from dataclasses import dataclass
from datetime import date

from app.utils import cpf as cpf_util

IDADE_MINIMA = 14  # jovem aprendiz
SENHA_MIN = 8
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
UFS = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
}


@dataclass
class DadosCadastro:
    nome: str
    cpf: str
    data_nascimento: date | None
    email: str
    senha: str
    senha_confirmacao: str
    email_confirmacao: str
    cep: str | None = None
    logradouro: str | None = None
    numero: str | None = None
    complemento: str | None = None
    bairro: str | None = None
    cidade: str | None = None
    uf: str | None = None


def calcular_idade(nascimento: date, hoje: date) -> int:
    """Idade em anos completos."""
    return hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))


def validar_senha(senha: str, confirmacao: str) -> list[str]:
    """Senha com 8+ caracteres, letra e número, e igual à confirmação."""
    erros: list[str] = []
    if len(senha) < SENHA_MIN:
        erros.append(f"A senha precisa ter pelo menos {SENHA_MIN} caracteres.")
    if not re.search(r"[A-Za-z]", senha) or not re.search(r"\d", senha):
        erros.append("A senha precisa ter letras e números.")
    if senha != confirmacao:
        erros.append("A confirmação de senha não confere.")
    return erros


def validar_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(email.strip()))


def _validar_endereco(d: DadosCadastro) -> list[str]:
    erros: list[str] = []
    if d.cep and len(cpf_util.limpar(d.cep)) != 8:
        erros.append("CEP inválido.")
    if d.uf and d.uf.strip().upper() not in UFS:
        erros.append("UF inválida.")
    return erros


def validar_cadastro(d: DadosCadastro, hoje: date) -> list[str]:
    """Devolve a lista de erros do cadastro (vazia = válido). Endereço e foto são opcionais."""
    erros: list[str] = []
    if len(d.nome.strip().split()) < 2:
        erros.append("Informe o nome completo.")
    if not cpf_util.validar(d.cpf):
        erros.append("CPF inválido.")
    if not validar_email(d.email):
        erros.append("E-mail inválido.")
    elif d.email.strip().lower() != d.email_confirmacao.strip().lower():
        erros.append("A confirmação de e-mail não confere.")
    if d.data_nascimento is None:
        erros.append("Informe a data de nascimento.")
    elif d.data_nascimento > hoje or d.data_nascimento.year < 1900:
        erros.append("Data de nascimento inválida.")
    elif calcular_idade(d.data_nascimento, hoje) < IDADE_MINIMA:
        erros.append(f"Idade mínima: {IDADE_MINIMA} anos.")
    erros += validar_senha(d.senha, d.senha_confirmacao)
    erros += _validar_endereco(d)
    return erros
