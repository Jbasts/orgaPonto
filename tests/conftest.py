from collections.abc import Iterator
from datetime import date, datetime, timezone

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import text

from app import create_app
from app.entities import Funcionario, Jornada, Local
from app.entities.enums import Perfil
from app.extensions import db
from app.services import email_service, senha_service


@pytest.fixture(scope="session")
def app(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Flask]:
    app = create_app("testing")
    app.config["UPLOAD_DIR"] = str(tmp_path_factory.mktemp("uploads"))
    assert app.config["SQLALCHEMY_DATABASE_URI"].endswith("_teste"), "testes só no banco de teste"
    with app.app_context():
        db.drop_all()
        db.create_all()
    yield app


@pytest.fixture(autouse=True)
def contexto_app(app: Flask) -> Iterator[None]:
    """Contexto novo por teste (o usuário logado não vaza entre testes)."""
    with app.app_context():
        yield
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


SENHA = "Segura123"
SEDE = {"latitude": -22.5148, "longitude": -43.1753, "precisao": 20}
LONGE = {"latitude": -22.5200, "longitude": -43.1753, "precisao": 20}  # ~580 m


def criar_funcionario(
    cpf: str = "52998224725", perfil: Perfil = Perfil.FUNCIONARIO, primeiro_acesso: bool = False,
    email: str = "maria@exemplo.com.br",
) -> Funcionario:
    jornada = db.session.scalar(db.select(Jornada)) or Jornada(nome="Padrão")
    local = db.session.scalar(db.select(Local)) or Local(
        nome="Sede", latitude=SEDE["latitude"], longitude=SEDE["longitude"],
        raio_metros=150, precisao_maxima_metros=100, ativo=True,
    )
    db.session.add_all([jornada, local])
    db.session.flush()
    f = Funcionario(
        nome="Maria da Silva", cpf=cpf, data_nascimento=date(1990, 5, 20), email=email,
        senha_hash=senha_service.gerar_hash(SENHA), perfil=perfil, setor="Suporte",
        jornada_id=jornada.id, local_id=local.id, trocar_senha=primeiro_acesso,
        aceite_lgpd_em=None if primeiro_acesso else datetime.now(timezone.utc),
    )
    db.session.add(f)
    db.session.commit()
    return f


@pytest.fixture
def funcionario(banco: None) -> Funcionario:
    return criar_funcionario()


@pytest.fixture(autouse=True)
def limpar_caixa_saida() -> None:
    email_service.caixa_saida.clear()
