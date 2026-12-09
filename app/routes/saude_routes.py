from flask import Blueprint

from app.controllers import saude_controller

saude_bp = Blueprint("saude", __name__)
saude_bp.add_url_rule("/health", view_func=saude_controller.health, methods=["GET"])
