"""Fábrica da aplicação Orga Ponto."""
from flask import Flask

from app.config import obter_config
from app.extensions import csrf, db, limiter, login_manager, migrate


def create_app(nome_config: str | None = None) -> Flask:
    """Cria e configura a aplicação Flask."""
    app = Flask(__name__)
    app.config.from_object(obter_config(nome_config))

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    csrf.init_app(app)
    limiter.init_app(app)

    from app import entities  # noqa: F401  (registra os modelos para o Alembic)
    from app.comandos import registrar_comandos

    registrar_comandos(app)
    _registrar_blueprints(app)
    return app


def _registrar_blueprints(app: Flask) -> None:
    from app.routes.saude_routes import saude_bp

    app.register_blueprint(saude_bp)
