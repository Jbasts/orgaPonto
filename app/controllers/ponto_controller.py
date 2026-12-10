"""Endpoints do ponto do funcionário: meu dia, prévia e marcação."""
from typing import Any

from datetime import date

from flask import jsonify, request
from flask_login import current_user

from app.controllers import serializadores
from app.controllers.comum import contexto, coordenadas, corpo, erro, fuso, somente_funcionario
from app.entities.enums import TipoMarcacao
from app.services import historico_service, meu_dia_service, ponto_service
from app.utils import datas


@somente_funcionario
def meu_dia() -> Any:
    return jsonify(meu_dia_service.meu_dia(current_user, fuso()))


@somente_funcionario
def previa() -> Any:
    p = ponto_service.previa(current_user, coordenadas(corpo()), fuso())
    geo = p.geofence
    return jsonify({
        "tipo": p.tipo.value if p.tipo else None,
        "rotulo": ponto_service.ROTULOS[p.tipo] if p.tipo else None,
        "horario": p.horario,
        "dentro": geo.permitido,
        "motivo": geo.motivo,
        "mensagem": geo.mensagem,
        "distancia_m": round(geo.distancia_metros) if geo.distancia_metros is not None else None,
        "raio_m": geo.local.raio_metros if geo.local else None,
        "local": geo.local.nome if geo.local else None,
        "dx_m": p.dx_m, "dy_m": p.dy_m,
        "intervalo_minutos": p.intervalo,
        "aviso": p.aviso,
    })


@somente_funcionario
def marcar() -> Any:
    dados = corpo()
    try:
        tipo = TipoMarcacao(str(dados.get("tipo")))
    except ValueError:
        return erro("Tipo de marcação inválido.", 422, "VALIDACAO")
    ctx = contexto()
    res = ponto_service.registrar_marcacao(
        current_user._get_current_object(), tipo, coordenadas(dados), ctx, fuso()
    )
    corpo_resposta = serializadores.marcacao(res, ctx.user_agent, fuso())
    status_http = {
        ponto_service.REGISTRADA: 201, ponto_service.BLOQUEADA: 403,
        ponto_service.JA_EXISTIA: 409, ponto_service.FORA_DE_ORDEM: 409,
    }[res.status]
    if status_http >= 400:
        return erro(res.mensagem or "Marcação não registrada.", status_http, res.status, marcacao=corpo_resposta)
    return jsonify(corpo_resposta), status_http


def _data_arg(nome: str) -> date | None:
    try:
        return date.fromisoformat(request.args.get(nome, ""))
    except ValueError:
        return None


@somente_funcionario
def historico() -> Any:
    hoje = datas.data_referencia(datas.agora_utc(), fuso())
    try:
        periodo = historico_service.calcular_periodo(
            request.args.get("modo", historico_service.SEMANA), hoje,
            _data_arg("ref"), _data_arg("inicio"), _data_arg("fim"),
        )
    except historico_service.PeriodoInvalido as e:
        return erro(str(e), 422, "VALIDACAO")
    return jsonify(historico_service.historico(current_user, periodo, fuso()))
