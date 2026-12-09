from dataclasses import replace
from datetime import date

import pytest

from app.services.cadastro_service import DadosCadastro, calcular_idade, validar_cadastro
from app.utils import cpf

HOJE = date(2026, 12, 9)
VALIDO = DadosCadastro(
    nome="Maria da Silva", cpf="529.982.247-25", data_nascimento=date(1990, 5, 20),
    email="maria@exemplo.com.br", email_confirmacao="Maria@Exemplo.com.br ",
    senha="Segura123", senha_confirmacao="Segura123",
)


@pytest.mark.parametrize("valor", ["529.982.247-25", "52998224725", "184.629.907-18"])
def test_cpf_valido(valor: str) -> None:
    assert cpf.validar(valor)


@pytest.mark.parametrize("valor", ["529.982.247-24", "111.111.111-11", "123", "", None])
def test_cpf_invalido(valor: str | None) -> None:
    assert not cpf.validar(valor)


def test_cpf_mascarado() -> None:
    assert cpf.mascarar("123.456.789-09") == "***.456.789-**"


def test_cadastro_valido_sem_endereco_nem_foto() -> None:
    assert validar_cadastro(VALIDO, HOJE) == []


def test_cadastro_valido_com_endereco() -> None:
    d = replace(VALIDO, cep="25600-000", logradouro="Rua X", numero="10",
                bairro="Centro", cidade="Petrópolis", uf="rj")
    assert validar_cadastro(d, HOJE) == []


@pytest.mark.parametrize("campo,valor,trecho", [
    ("cpf", "123.456.789-00", "CPF"),
    ("nome", "Maria", "nome completo"),
    ("email", "maria@", "E-mail"),
    ("email_confirmacao", "maria@outro.com", "confirmação de e-mail"),
    ("data_nascimento", None, "nascimento"),
    ("data_nascimento", date(2027, 1, 1), "nascimento"),
    ("data_nascimento", date(2015, 1, 1), "Idade mínima"),
    ("senha_confirmacao", "Outra123", "confirmação"),
    ("uf", "XX", "UF"),
    ("cep", "123", "CEP"),
])
def test_cadastro_invalido(campo: str, valor: object, trecho: str) -> None:
    erros = validar_cadastro(replace(VALIDO, **{campo: valor}), HOJE)
    assert any(trecho in e for e in erros)


def test_senha_fraca() -> None:
    d = replace(VALIDO, senha="abc", senha_confirmacao="abc")
    erros = validar_cadastro(d, HOJE)
    assert len(erros) == 2  # curta e sem número


def test_idade_antes_e_depois_do_aniversario() -> None:
    assert calcular_idade(date(2000, 12, 10), HOJE) == 25
    assert calcular_idade(date(2000, 12, 9), HOJE) == 26
