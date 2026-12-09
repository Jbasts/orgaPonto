from flask import Response, jsonify

from app.services.saude_service import verificar_saude


def health() -> tuple[Response, int]:
    resultado = verificar_saude()
    return jsonify(resultado), 200 if resultado["ok"] else 503
