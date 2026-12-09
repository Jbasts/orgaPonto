"""Verificação de saúde da aplicação."""
from sqlalchemy.exc import SQLAlchemyError

from app.repositories.saude_repository import SaudeRepository


def verificar_saude() -> dict[str, object]:
    """Retorna o estado do app e da conexão com o banco."""
    try:
        banco_ok = SaudeRepository.ping()
    except SQLAlchemyError:
        banco_ok = False
    return {"ok": banco_ok, "banco": "ok" if banco_ok else "indisponivel"}
