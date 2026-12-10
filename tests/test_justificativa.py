from datetime import date, datetime, time

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import func, select

from app.entities import AuditLog, Funcionario, Justificativa, Marcacao
from app.entities.enums import Perfil, StatusJustificativa, TipoMarcacao as T
from app.extensions import db
from app.services.justificativa_service import DadosJustificativa, validar
from app.services.ponto_service import proximo_tipo
from app.utils import datas
from tests.conftest import SEDE, SENHA, criar_funcionario

AGORA = datetime(2026, 12, 9, 15, 30)
VALIDA = DadosJustificativa(
    data_referencia=date(2026, 12, 9), categoria="SERVICO_EXTERNO",
    descricao="Visita técnica no cliente X.", tipo_marcacao="ENTRADA", horario_sugerido=time(8, 0),
)


def test_proximo_tipo_segue_a_ordem() -> None:
    assert proximo_tipo(set()) == T.ENTRADA
    assert proximo_tipo({T.ENTRADA}) == T.SAIDA_ALMOCO
    assert proximo_tipo({T.ENTRADA, T.SAIDA_ALMOCO, T.VOLTA_ALMOCO}) == T.SAIDA
    assert proximo_tipo(set(T)) is None


def test_justificativa_valida() -> None:
    assert validar(VALIDA, AGORA) == []


@pytest.mark.parametrize("mudanca,trecho", [
    ({"data_referencia": date(2026, 12, 10)}, "futuro"),
    ({"data_referencia": date(2026, 9, 1)}, "últimos 60 dias"),
    ({"data_referencia": None}, "Informe o dia"),
    ({"categoria": "FERIAS"}, "tipo da justificativa"),
    ({"descricao": "curta"}, "mínimo"),
    ({"tipo_marcacao": None}, "qual marcação"),
    ({"tipo_marcacao": "LANCHE"}, "Marcação inválida"),
    ({"horario_sugerido": time(16, 0)}, "ainda não chegou"),
])
def test_justificativa_invalida(mudanca: dict, trecho: str) -> None:
    d = DadosJustificativa(**{**VALIDA.__dict__, **mudanca})
    assert any(trecho in e for e in validar(d, AGORA))


def logar(client: FlaskClient, **extra) -> dict:
    return client.post("/api/login", json={"cpf": "52998224725", "senha": SENHA, **extra}).get_json()


def hoje() -> str:
    return datas.data_referencia(datas.agora_utc()).isoformat()


def test_login_em_servico_externo_nao_tenta_marcar(client: FlaskClient, funcionario: Funcionario) -> None:
    r = logar(client, servico_externo=True)
    assert r["entrada"] is None
    eventos = list(db.session.scalars(select(AuditLog.evento)))
    assert eventos == ["LOGIN_OK"]  # nem marcação, nem bloqueio


def test_servico_externo_cria_justificativa_sem_marcar_ponto(client: FlaskClient, funcionario: Funcionario) -> None:
    logar(client, servico_externo=True)
    sugestao = client.get("/api/justificativas/sugestao").get_json()
    assert sugestao["tipo_marcacao"] == "ENTRADA" and sugestao["data"] == hoje()

    corpo = {"data_referencia": hoje(), "categoria": "SERVICO_EXTERNO", "tipo_marcacao": "ENTRADA",
             "descricao": "Atendimento no cliente desde cedo.", **SEDE}
    r = client.post("/api/justificativas", json=corpo)
    assert r.status_code == 201
    j = db.session.scalar(select(Justificativa))
    assert j.status == StatusJustificativa.PENDENTE and j.tipo_marcacao == T.ENTRADA
    assert db.session.scalar(select(func.count(Marcacao.id))) == 0
    log = db.session.scalar(select(AuditLog).where(AuditLog.evento == "JUSTIFICATIVA_CRIADA"))
    assert log.detalhe["justificativa_id"] == j.id and log.latitude == SEDE["latitude"]

    repetida = client.post("/api/justificativas", json=corpo)
    assert repetida.status_code == 422 and "pendente" in repetida.get_json()["mensagem"]


def test_sugestao_aponta_proxima_marcacao(client: FlaskClient, funcionario: Funcionario) -> None:
    logar(client, **SEDE)  # registra a ENTRADA
    assert client.get("/api/justificativas/sugestao").get_json()["tipo_marcacao"] == "SAIDA_ALMOCO"


def test_horario_invalido(client: FlaskClient, funcionario: Funcionario) -> None:
    logar(client, servico_externo=True)
    r = client.post("/api/justificativas", json={
        "data_referencia": hoje(), "categoria": "OUTRO", "tipo_marcacao": "SAIDA",
        "horario_sugerido": "25:99", "descricao": "Descrição suficiente."})
    assert r.status_code == 422


def test_admin_e_primeiro_acesso_nao_justificam(client: FlaskClient, banco: None) -> None:
    criar_funcionario(perfil=Perfil.ADMIN)
    logar(client)
    assert client.get("/api/justificativas/sugestao").status_code == 403
    client.post("/api/logout")

    criar_funcionario(cpf="11144477735", email="novo@exemplo.com.br", primeiro_acesso=True)
    client.post("/api/login", json={"cpf": "11144477735", "senha": SENHA})
    r = client.get("/api/justificativas/sugestao")
    assert r.status_code == 403 and r.get_json()["erro"] == "PRIMEIRO_ACESSO"


def test_sem_login_401(client: FlaskClient, banco: None) -> None:
    assert client.post("/api/justificativas", json={}).status_code == 401


def test_ip_real_atras_do_tunel(client: FlaskClient, app: Flask, funcionario: Funcionario) -> None:
    app.config["IP_CABECALHO"] = "CF-Connecting-IP"
    try:
        client.post("/api/login", json={"cpf": "52998224725", "senha": SENHA, "servico_externo": True},
                    headers={"CF-Connecting-IP": "203.0.113.7"})
    finally:
        app.config["IP_CABECALHO"] = ""
    assert db.session.scalar(select(AuditLog.ip)) == "203.0.113.7"
