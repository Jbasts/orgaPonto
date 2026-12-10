"""Configurações do app, lidas do .env."""
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
RAIZ = Path(__file__).resolve().parent.parent


class Config:
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-inseguro")
    SQLALCHEMY_DATABASE_URI: str = os.getenv(
        "DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/orga_ponto"
    )
    SQLALCHEMY_ENGINE_OPTIONS: dict = {"pool_pre_ping": True}
    TZ_EMPRESA: str = os.getenv("TZ_EMPRESA", "America/Sao_Paulo")

    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    REMEMBER_COOKIE_HTTPONLY: bool = True
    PERMANENT_SESSION_LIFETIME: timedelta = timedelta(hours=12)
    WTF_CSRF_TIME_LIMIT: int | None = None  # token vale enquanto durar a sessão

    MAIL_SERVIDOR: str = os.getenv("MAIL_SERVIDOR", "smtp.gmail.com")
    MAIL_PORTA: int = int(os.getenv("MAIL_PORTA", "587"))
    MAIL_USUARIO: str = os.getenv("MAIL_USUARIO", "")
    MAIL_SENHA: str = os.getenv("MAIL_SENHA", "")
    MAIL_REMETENTE: str = os.getenv("MAIL_REMETENTE", "")
    MAIL_SUPRIMIR: bool = False
    URL_BASE: str = os.getenv("URL_BASE", "http://localhost:5000")

    SPA_DIR: str = str(RAIZ / "frontend" / "dist")
    # Anexos das justificativas: fora de qualquer pasta pública.
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", str(RAIZ / "uploads"))
    # Atrás do Cloudflare Tunnel use "CF-Connecting-IP". Vazio = IP da conexão direta.
    IP_CABECALHO: str = os.getenv("IP_CABECALHO", "")

    RATELIMIT_STORAGE_URI: str = "memory://"
    MAX_CONTENT_LENGTH: int = 6 * 1024 * 1024  # anexos até 5 MB + folga do form


class DevConfig(Config):
    DEBUG: bool = True


class ProdConfig(Config):
    DEBUG: bool = False
    SESSION_COOKIE_SECURE: bool = True
    REMEMBER_COOKIE_SECURE: bool = True


class TestConfig(Config):
    TESTING: bool = True
    WTF_CSRF_ENABLED: bool = False
    RATELIMIT_ENABLED: bool = False
    MAIL_SUPRIMIR: bool = True
    URL_BASE: str = "http://teste.local"
    # Nunca usa o banco principal: os testes apagam as tabelas.
    SQLALCHEMY_DATABASE_URI: str = os.getenv(
        "DATABASE_URL_TESTE",
        Config.SQLALCHEMY_DATABASE_URI.rsplit("/", 1)[0] + "/orga_ponto_teste",
    )


CONFIGS: dict[str, type[Config]] = {
    "development": DevConfig,
    "production": ProdConfig,
    "testing": TestConfig,
}


def obter_config(nome: str | None = None) -> type[Config]:
    """Escolhe a classe de config pelo nome ou pela variável FLASK_ENV."""
    return CONFIGS.get(nome or os.getenv("FLASK_ENV", "development"), DevConfig)
