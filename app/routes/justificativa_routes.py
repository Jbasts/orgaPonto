from flask import Blueprint

from app.controllers import justificativa_controller as c
from app.extensions import limiter

justificativa_bp = Blueprint("justificativas", __name__, url_prefix="/api/justificativas")

justificativa_bp.add_url_rule("/sugestao", view_func=c.sugestao, methods=["GET"])
justificativa_bp.add_url_rule(
    "", view_func=limiter.limit("20 per hour")(c.criar), methods=["POST"]
)
