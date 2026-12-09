"""Serve o React compilado (frontend/dist) em produção. Em dev, use o Vite (5173)."""
from pathlib import Path

from flask import Blueprint, abort, current_app, send_from_directory
from werkzeug.wrappers import Response

spa_bp = Blueprint("spa", __name__)


@spa_bp.get("/", defaults={"caminho": ""})
@spa_bp.get("/<path:caminho>")
def servir(caminho: str) -> Response:
    if caminho.startswith("api/"):
        abort(404)
    pasta = Path(current_app.config["SPA_DIR"])
    if not (pasta / "index.html").exists():
        return Response(
            "Frontend não compilado. Em dev abra http://localhost:5173 (npm run dev); "
            "para produção rode npm run build em frontend/.", 503, mimetype="text/plain",
        )
    if caminho and (pasta / caminho).is_file():
        return send_from_directory(pasta, caminho)
    resposta = send_from_directory(pasta, "index.html")
    resposta.headers["Cache-Control"] = "no-cache"
    return resposta
