"""Fábrica da aplicação Orga Ponto."""
from typing import Any

from flask import Flask, jsonify, request
from flask_wtf.csrf import CSRFError

from app.config import obter_config
from app.extensions import csrf, db, limiter, login_manager, migrate


def create_app(nome_config: str | None = None) -> Flask:
    """Cria e configura a aplicação Flask (API JSON + React compilado)."""
    app = Flask(__name__, static_folder=None)
    app.config.from_object(obter_config(nome_config))

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    from app import entities  # noqa: F401  (registra os modelos para o Alembic)
    from app.comandos import registrar_comandos

    _configurar_login()
    _registrar_erros(app)
    registrar_comandos(app)
    _registrar_blueprints(app)
    return app


def _configurar_login() -> None:
    from app.services.auth_service import carregar_usuario

    login_manager.user_loader(carregar_usuario)

    @login_manager.unauthorized_handler
    def nao_autenticado() -> Any:
        return jsonify({"erro": "NAO_AUTENTICADO", "mensagem": "Faça login para continuar."}), 401


def _registrar_erros(app: Flask) -> None:
    @app.errorhandler(CSRFError)
    def csrf_invalido(_: CSRFError) -> Any:
        return jsonify({"erro": "CSRF", "mensagem": "Sessão expirada. Recarregue a página."}), 400

    @app.errorhandler(429)
    def muitas_tentativas(_: Exception) -> Any:
        return jsonify({"erro": "LIMITE", "mensagem": "Muitas tentativas. Aguarde um minuto."}), 429

    @app.errorhandler(413)
    def grande_demais(_: Exception) -> Any:
        return jsonify({"erro": "GRANDE_DEMAIS", "mensagem": "O anexo pode ter até 5 MB."}), 413

    @app.errorhandler(404)
    def nao_encontrado(e: Exception) -> Any:
        if request.path.startswith("/api/"):
            return jsonify({"erro": "NAO_ENCONTRADO", "mensagem": "Recurso não encontrado."}), 404
        return e


def _registrar_blueprints(app: Flask) -> None:
    from app.routes.admin_routes import admin_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.justificativa_routes import justificativa_bp
    from app.routes.ponto_routes import ponto_bp
    from app.routes.saude_routes import saude_bp
    from app.routes.spa_routes import spa_bp

    app.register_blueprint(saude_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(justificativa_bp)
    app.register_blueprint(ponto_bp)
    app.register_blueprint(spa_bp)  # por último: pega o que não for /api
