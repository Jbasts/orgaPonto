"""Endpoints de justificativas do funcionário."""
from datetime import date, time
from typing import Any

from flask import jsonify
from flask_login import current_user

from app.controllers.comum import contexto, coordenadas, corpo, erro, fuso, somente_funcionario
from app.services import justificativa_service
from app.services.justificativa_service import DadosJustificativa


def _data(valor: Any) -> date | None:
    try:
        return date.fromisoformat(str(valor))
    except ValueError:
        return None


def _hora(valor: Any) -> time | None:
    try:
        return time.fromisoformat(str(valor)) if valor else None
    except ValueError:
        return None


@somente_funcionario
def sugestao() -> Any:
    return jsonify(justificativa_service.sugestao(current_user, fuso()))


@somente_funcionario
def criar() -> Any:
    d = corpo()
    dados = DadosJustificativa(
        data_referencia=_data(d.get("data_referencia")),
        categoria=str(d.get("categoria", "")),
        descricao=str(d.get("descricao", "")),
        tipo_marcacao=d.get("tipo_marcacao") or None,
        horario_sugerido=_hora(d.get("horario_sugerido")),
    )
    if d.get("horario_sugerido") and dados.horario_sugerido is None:
        return erro("Horário inválido.", 422, "VALIDACAO", erros=["Horário inválido."])
    j, erros = justificativa_service.criar(
        current_user._get_current_object(), dados, contexto(), fuso(), coordenadas(d)
    )
    if erros:
        return erro(" ".join(erros), 422, "VALIDACAO", erros=erros)
    return jsonify({"id": j.id, "status": j.status.value,
                    "mensagem": "Justificativa enviada para o administrador."}), 201
