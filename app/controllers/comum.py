"""Utilitários dos controllers: leitura da request, respostas JSON e decorators."""
from collections.abc import Callable
from functools import wraps
from typing import Any

from flask import Response, current_app, jsonify, request
from flask_login import current_user

from app.services import auth_service
from app.services.contexto import Contexto, Coordenadas


def ip_cliente() -> str | None:
    """IP real. Atrás do Cloudflare Tunnel, vem no cabeçalho configurado em IP_CABECALHO."""
    cabecalho = current_app.config.get("IP_CABECALHO")
    if cabecalho and request.headers.get(cabecalho):
        return request.headers[cabecalho].split(",")[0].strip()[:45]
    return request.remote_addr


def contexto() -> Contexto:
    return Contexto(ip=ip_cliente(), user_agent=request.headers.get("User-Agent"))


def corpo() -> dict[str, Any]:
    return request.get_json(silent=True) or {}


def coordenadas(dados: dict[str, Any]) -> Coordenadas | None:
    """Lê latitude/longitude/precisão do JSON; None se faltar ou for inválido."""
    try:
        lat, lng = float(dados["latitude"]), float(dados["longitude"])
        precisao = float(dados.get("precisao") or 9999)
    except (KeyError, TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return None
    return Coordenadas(lat, lng, precisao)


def fuso() -> str:
    return current_app.config["TZ_EMPRESA"]


def erro(mensagem: str, status: int = 400, codigo: str | None = None, **extra: Any) -> tuple[Response, int]:
    return jsonify({"erro": codigo or "ERRO", "mensagem": mensagem, **extra}), status


def login_obrigatorio(view: Callable) -> Callable:
    @wraps(view)
    def envolvida(*args: Any, **kwargs: Any) -> Any:
        if not current_user.is_authenticated:
            return erro("Faça login para continuar.", 401, "NAO_AUTENTICADO")
        return view(*args, **kwargs)
    return envolvida


def funcionario_liberado(view: Callable) -> Callable:
    """Logado e com o primeiro acesso concluído."""
    @wraps(view)
    @login_obrigatorio
    def envolvida(*args: Any, **kwargs: Any) -> Any:
        pendencias = auth_service.pendencias_primeiro_acesso(current_user)
        if pendencias:
            return erro("Conclua o primeiro acesso.", 403, "PRIMEIRO_ACESSO", pendencias=pendencias)
        return view(*args, **kwargs)
    return envolvida


def somente_funcionario(view: Callable) -> Callable:
    """Telas de ponto: admin não marca ponto nem justifica."""
    @wraps(view)
    @funcionario_liberado
    def envolvida(*args: Any, **kwargs: Any) -> Any:
        if current_user.is_admin:
            return erro("O administrador não registra ponto.", 403, "SEM_PERMISSAO")
        return view(*args, **kwargs)
    return envolvida


def admin_obrigatorio(view: Callable) -> Callable:
    @wraps(view)
    @funcionario_liberado
    def envolvida(*args: Any, **kwargs: Any) -> Any:
        if not current_user.is_admin:
            return erro("Acesso restrito ao administrador.", 403, "SEM_PERMISSAO")
        return view(*args, **kwargs)
    return envolvida
