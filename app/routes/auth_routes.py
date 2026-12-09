from flask import Blueprint

from app.controllers import auth_controller as c
from app.extensions import limiter

auth_bp = Blueprint("auth", __name__, url_prefix="/api")

auth_bp.add_url_rule("/sessao", view_func=c.sessao, methods=["GET"])
auth_bp.add_url_rule("/publico/info", view_func=c.info_publica, methods=["GET"])
auth_bp.add_url_rule(
    "/publico/localizacao", view_func=limiter.limit("30 per minute")(c.verificar_localizacao),
    methods=["POST"],
)
auth_bp.add_url_rule("/login", view_func=limiter.limit("10 per minute")(c.login), methods=["POST"])
auth_bp.add_url_rule("/logout", view_func=c.logout, methods=["POST"])
auth_bp.add_url_rule("/primeiro-acesso", view_func=c.primeiro_acesso, methods=["POST"])
auth_bp.add_url_rule(
    "/email/reenviar", view_func=limiter.limit("3 per 10 minutes")(c.reenviar_email), methods=["POST"]
)
auth_bp.add_url_rule(
    "/email/confirmar", view_func=limiter.limit("20 per minute")(c.confirmar_email), methods=["POST"]
)
