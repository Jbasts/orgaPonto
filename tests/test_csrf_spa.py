from collections.abc import Iterator
from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app.entities import Funcionario
from tests.conftest import SEDE, SENHA


@pytest.fixture
def com_csrf(app: Flask) -> Iterator[None]:
    app.config["WTF_CSRF_ENABLED"] = True
    yield
    app.config["WTF_CSRF_ENABLED"] = False


def test_post_sem_token_csrf_e_recusado(client: FlaskClient, funcionario: Funcionario, com_csrf: None) -> None:
    r = client.post("/api/login", json={"cpf": "52998224725", "senha": SENHA, **SEDE})
    assert r.status_code == 400 and r.get_json()["erro"] == "CSRF"

    token = client.get("/api/sessao").get_json()["csrf_token"]
    r = client.post("/api/login", json={"cpf": "52998224725", "senha": SENHA, **SEDE},
                    headers={"X-CSRFToken": token})
    assert r.status_code == 200
    # o login gera sessão nova: o token devolvido no login é o que vale daqui em diante
    novo = r.get_json()["csrf_token"]
    assert client.post("/api/logout", headers={"X-CSRFToken": novo}).status_code == 200


def test_flask_serve_o_react(client: FlaskClient, app: Flask, tmp_path: Path) -> None:
    original = app.config["SPA_DIR"]
    (tmp_path / "index.html").write_text("<div id=root></div>", encoding="utf-8")
    app.config["SPA_DIR"] = str(tmp_path)
    try:
        assert b"id=root" in client.get("/").data
        assert b"id=root" in client.get("/historico/qualquer").data  # rota do React
        assert client.get("/api/inexistente").status_code == 404
    finally:
        app.config["SPA_DIR"] = original
