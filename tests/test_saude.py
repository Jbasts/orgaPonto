from flask.testing import FlaskClient
from sqlalchemy.exc import OperationalError

from app.repositories.saude_repository import SaudeRepository


def test_health_ok_quando_banco_responde(client: FlaskClient, monkeypatch) -> None:
    monkeypatch.setattr(SaudeRepository, "ping", staticmethod(lambda: True))
    resposta = client.get("/health")
    assert resposta.status_code == 200
    assert resposta.get_json() == {"ok": True, "banco": "ok"}


def test_health_503_quando_banco_cai(client: FlaskClient, monkeypatch) -> None:
    def falhar() -> bool:
        raise OperationalError("SELECT 1", {}, Exception("sem conexão"))

    monkeypatch.setattr(SaudeRepository, "ping", staticmethod(falhar))
    resposta = client.get("/health")
    assert resposta.status_code == 503
    assert resposta.get_json()["ok"] is False
