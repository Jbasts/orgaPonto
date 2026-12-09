"""Configurações do app, lidas do .env."""
import os

from dotenv import load_dotenv

load_dotenv()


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
