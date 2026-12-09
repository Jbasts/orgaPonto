"""Hash e verificação de senhas com argon2."""
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()


def gerar_hash(senha: str) -> str:
    """Gera o hash argon2 da senha."""
    return _hasher.hash(senha)


def verificar(senha_hash: str, senha: str) -> bool:
    """True se a senha confere com o hash."""
    try:
        return _hasher.verify(senha_hash, senha)
    except (VerificationError, InvalidHashError):
        return False
