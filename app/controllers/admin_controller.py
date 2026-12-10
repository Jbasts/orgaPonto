"""Endpoints do painel do admin (tela 08). Tudo protegido por @admin_obrigatorio."""
from typing import Any

from flask import Response, jsonify, request
from flask_login import current_user

from app.controllers.comum import admin_obrigatorio, contexto, fuso
from app.services import painel_service


def _filtros() -> tuple[str | None, str | None]:
    setor = (request.args.get("setor") or "").strip()[:80] or None
    busca = (request.args.get("busca") or "").strip()[:80] or None
    return setor, busca


@admin_obrigatorio
def resumo_dia() -> Any:
    setor, busca = _filtros()
    return jsonify(painel_service.resumo_dia(fuso(), setor, busca))


@admin_obrigatorio
def contadores() -> Any:
    return jsonify(painel_service.contadores())


@admin_obrigatorio
def exportar_marcacoes_hoje() -> Any:
    setor, busca = _filtros()
    nome, conteudo = painel_service.exportar_csv(
        current_user._get_current_object(), fuso(), contexto(), setor, busca
    )
    resposta = Response(conteudo, mimetype="text/csv; charset=utf-8")
    resposta.headers["Content-Disposition"] = f'attachment; filename="{nome}"'
    resposta.headers["Cache-Control"] = "private, no-store"
    return resposta
