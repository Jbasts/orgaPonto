"""Endpoints de justificativas do funcionário."""
from datetime import date, time
from typing import Any

from flask import jsonify, request, send_file
from flask_login import current_user

from app.controllers.comum import (
    contexto, coordenadas, corpo, erro, funcionario_liberado, fuso, somente_funcionario,
)
from app.services import anexo_service, justificativa_service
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


def _dados_e_anexo() -> tuple[dict[str, Any], bytes | None]:
    """Aceita JSON ou multipart/form-data (quando vem anexo)."""
    if request.mimetype != "multipart/form-data":
        return corpo(), None
    arquivo = request.files.get("anexo")
    anexo = None
    if arquivo is not None and arquivo.filename:
        anexo = arquivo.read(anexo_service.TAMANHO_MAX + 1)
    return request.form.to_dict(), anexo


@somente_funcionario
def sugestao() -> Any:
    dia = _data(request.args.get("data")) if request.args.get("data") else None
    return jsonify(justificativa_service.sugestao(current_user, fuso(), dia))


@somente_funcionario
def listar() -> Any:
    return jsonify({"justificativas": justificativa_service.minhas(current_user, fuso())})


@funcionario_liberado
def anexo(justificativa_id: int) -> Any:
    achado = justificativa_service.anexo_de(current_user, justificativa_id)
    if achado is None:
        return erro("Anexo não encontrado.", 404, "NAO_ENCONTRADO")
    caminho, tipo = achado
    resposta = send_file(caminho, mimetype=tipo, as_attachment=False,
                         download_name=f"justificativa-{justificativa_id}{caminho.suffix}", max_age=0)
    resposta.headers["Cache-Control"] = "private, no-store"
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    return resposta


@somente_funcionario
def criar() -> Any:
    d, arquivo = _dados_e_anexo()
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
        current_user._get_current_object(), dados, contexto(), fuso(), coordenadas(d), arquivo
    )
    if erros:
        return erro(" ".join(erros), 422, "VALIDACAO", erros=erros)
    return jsonify({"id": j.id, "status": j.status.value,
                    "mensagem": "Justificativa enviada para o administrador."}), 201
