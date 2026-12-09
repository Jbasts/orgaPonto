from collections.abc import Iterator
from datetime import date

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import text

from app import create_app
from app.entities import Funcionario, Jornada, Local
from app.entities.enums import Perfil
from app.extensions import db


@pytest.fixture(scope="session")
def app() -> Iterator[Flask]:
    app = create_app("testing")
    assert app.config["SQLALCHEMY_DATABASE_URI"].endswith("_teste"), "testes só no banco de teste"
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


@pytest.fixture
def banco(app: Flask) -> Iterator[None]:
    """Banco limpo a cada teste."""
    yield
    db.session.rollback()
    tabelas = ", ".join(t.name for t in db.metadata.sorted_tables)
    db.session.execute(text(f"TRUNCATE {tabelas} RESTART IDENTITY CASCADE"))
    db.session.commit()


@pytest.fixture
def funcionario(banco: None) -> Funcionario:
    jornada = Jornada(nome="Padrão")
    local = Local(nome="Sede", latitude=-22.5148, longitude=-43.1753)
    db.session.add_all([jornada, local])
    db.session.flush()
    f = Funcionario(
        nome="Maria da Silva", cpf="52998224725", data_nascimento=date(1990, 5, 20),
        email="maria@exemplo.com.br", senha_hash="x", perfil=Perfil.FUNCIONARIO,
        setor="Suporte", jornada_id=jornada.id, local_id=local.id,
    )
    db.session.add(f)
    db.session.commit()
    return f
