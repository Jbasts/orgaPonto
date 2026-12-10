from flask import Blueprint

from app.controllers import admin_controller as c

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")

admin_bp.add_url_rule("/resumo-dia", view_func=c.resumo_dia, methods=["GET"])
admin_bp.add_url_rule("/resumo-dia.csv", view_func=c.exportar_marcacoes_hoje, methods=["GET"])
admin_bp.add_url_rule("/contadores", view_func=c.contadores, methods=["GET"])
