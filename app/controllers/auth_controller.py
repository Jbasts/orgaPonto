"""Endpoints de sessão, login, primeiro acesso e e-mail."""
from typing import Any

from flask import g, jsonify, session
from flask_login import current_user, login_user, logout_user
from flask_wtf.csrf import generate_csrf

from app.controllers import serializadores
from app.controllers.comum import (
    contexto, coordenadas, corpo, erro, fuso, login_obrigatorio,
)
from app.services import (
    auth_service, email_service, geofence_service, ponto_service, publico_service,
)


def _nova_sessao() -> None:
    """Limpa a sessão e o token CSRF em cache (um token novo é gerado em seguida)."""
    session.clear()
    g.pop("csrf_token", None)


def sessao() -> Any:
    dados: dict[str, Any] = {"csrf_token": generate_csrf(), "usuario": None}
    if current_user.is_authenticated:
        dados["usuario"] = serializadores.usuario(current_user)
    return jsonify(dados)


def info_publica() -> Any:
    return jsonify(publico_service.info(fuso()))


def verificar_localizacao() -> Any:
    coords = coordenadas(corpo())
    if coords is None:
        return jsonify({"dentro": False, "motivo": geofence_service.SEM_LOCALIZACAO})
    res = geofence_service.verificar_local_mais_proximo(coords)
    return jsonify({
        "dentro": res.permitido,
        "motivo": res.motivo,
        "mensagem": res.mensagem,
        "local": res.local.nome if res.local else None,
        "distancia_m": round(res.distancia_metros) if res.distancia_metros is not None else None,
    })


def _entrada(f: Any, dados: dict[str, Any]) -> dict[str, Any] | None:
    ctx = contexto()
    res = ponto_service.registrar_entrada_automatica(f, coordenadas(dados), ctx, fuso())
    return serializadores.marcacao(res, ctx.user_agent, fuso())


def login() -> Any:
    dados = corpo()
    res = auth_service.autenticar(str(dados.get("cpf", "")), str(dados.get("senha", "")), contexto())
    if not res.ok:
        return erro(res.mensagem or "", 401, res.codigo)

    f = res.funcionario
    _nova_sessao()
    login_user(f)
    session.permanent = True
    resposta: dict[str, Any] = {
        "usuario": serializadores.usuario(f), "csrf_token": generate_csrf(), "entrada": None,
    }
    # Admin não registra ponto; primeiro acesso registra só depois de concluído;
    # quem declarou serviço externo vai direto para a justificativa (sem tentar marcar).
    externo = bool(dados.get("servico_externo"))
    if not f.is_admin and not externo and not auth_service.pendencias_primeiro_acesso(f):
        resposta["entrada"] = _entrada(f, dados)
    return jsonify(resposta)


@login_obrigatorio
def logout() -> Any:
    auth_service.registrar_logout(current_user.id, contexto())
    logout_user()
    _nova_sessao()
    return jsonify({"ok": True, "csrf_token": generate_csrf()})


@login_obrigatorio
def primeiro_acesso() -> Any:
    dados = corpo()
    f = current_user._get_current_object()
    erros = auth_service.concluir_primeiro_acesso(
        f, str(dados.get("senha_atual", "")), str(dados.get("nova_senha", "")),
        str(dados.get("confirmacao", "")), bool(dados.get("aceite_lgpd")), contexto(),
    )
    if erros:
        return erro(" ".join(erros), 422, "VALIDACAO", erros=erros)

    email_enviado = None
    if f.email_confirmado_em is None:
        email_enviado = email_service.enviar_confirmacao(f, contexto())
    entrada = None if f.is_admin else _entrada(f, dados)
    return jsonify({
        "usuario": serializadores.usuario(f), "entrada": entrada, "email_enviado": email_enviado,
    })


@login_obrigatorio
def reenviar_email() -> Any:
    f = current_user._get_current_object()
    if f.email_confirmado_em is not None:
        return jsonify({"enviado": False, "mensagem": "Seu e-mail já está confirmado."})
    if not email_service.enviar_confirmacao(f, contexto()):
        return erro("Não foi possível enviar o e-mail agora. Tente mais tarde.", 503, "EMAIL_FALHOU")
    return jsonify({"enviado": True, "mensagem": f"Enviamos um link para {f.email}."})


def confirmar_email() -> Any:
    mensagem = email_service.confirmar(str(corpo().get("token", "")), contexto())
    if mensagem:
        return erro(mensagem, 400, "TOKEN_INVALIDO")
    return jsonify({"ok": True, "mensagem": "E-mail confirmado!"})
