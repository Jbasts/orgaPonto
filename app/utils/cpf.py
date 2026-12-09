"""Funções de CPF: limpar, validar e mascarar."""
import re


def limpar(cpf: str | None) -> str:
    """Mantém só os dígitos."""
    return re.sub(r"\D", "", cpf or "")


def _digito(base: str) -> int:
    peso_inicial = len(base) + 1
    soma = sum(int(d) * (peso_inicial - i) for i, d in enumerate(base))
    resto = soma % 11
    return 0 if resto < 2 else 11 - resto


def validar(cpf: str | None) -> bool:
    """True se o CPF tiver 11 dígitos e os dígitos verificadores corretos."""
    numeros = limpar(cpf)
    if len(numeros) != 11 or numeros == numeros[0] * 11:
        return False
    d1 = _digito(numeros[:9])
    d2 = _digito(numeros[:9] + str(d1))
    return numeros[9:] == f"{d1}{d2}"


def mascarar(cpf: str | None) -> str:
    """Esconde o início e o fim: ***.456.789-**."""
    numeros = limpar(cpf)
    if len(numeros) != 11:
        return "***"
    return f"***.{numeros[3:6]}.{numeros[6:9]}-**"


def formatar(cpf: str | None) -> str:
    """Formato 123.456.789-09."""
    n = limpar(cpf)
    return f"{n[:3]}.{n[3:6]}.{n[6:9]}-{n[9:]}" if len(n) == 11 else n
