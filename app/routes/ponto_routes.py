from flask import Blueprint

from app.controllers import ponto_controller as c
from app.extensions import limiter

ponto_bp = Blueprint("ponto", __name__, url_prefix="/api/ponto")

ponto_bp.add_url_rule("/hoje", view_func=c.meu_dia, methods=["GET"])
ponto_bp.add_url_rule("/previa", view_func=limiter.limit("60 per minute")(c.previa), methods=["POST"])
ponto_bp.add_url_rule("/marcar", view_func=limiter.limit("20 per minute")(c.marcar), methods=["POST"])
ponto_bp.add_url_rule("/historico", view_func=c.historico, methods=["GET"])
