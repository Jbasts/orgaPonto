import io
from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import select

from app.entities import AuditLog, Funcionario, Justificativa
from app.entities.enums import Perfil
from app.extensions import db
from app.services import anexo_service
from tests.conftest import SENHA, criar_funcionario
from tests.test_ponto import Relogio, em, relogio  # noqa: F401

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
PDF = b"%PDF-1.7\n" + b"x" * 100
FORM = {"data_referencia": "2026-12-09", "categoria": "ATESTADO",
        "descricao": "Consulta médica pela manhã.", "tipo_marcacao": "ENTRADA", "horario_sugerido": "07:30"}


@pytest.mark.parametrize("conteudo,ext", [
    (b"\xff\xd8\xff\xe0" + b"0" * 10, "jpg"), (PNG, "png"), (PDF, "pdf"),
    (b"RIFF\x00\x00\x00\x00WEBPVP8 ", "webp"), (b"<script>alert(1)</script>", None), (b"MZ\x90\x00", None),
])
def test_tipo_pelo_conteudo(conteudo: bytes, ext: str | None) -> None:
    assert anexo_service.detectar_tipo(conteudo) == ext


def test_limite_de_tamanho() -> None:
    assert anexo_service.validar(b"%PDF-" + b"0" * (5 * 1024 * 1024))[1] == "O anexo pode ter até 5 MB."
    assert anexo_service.validar(b"")[1] is not None


def logar(client: FlaskClient, cpf: str = "52998224725") -> None:
    assert client.post("/api/login", json={"cpf": cpf, "senha": SENHA}).status_code == 200


def enviar(client: FlaskClient, conteudo: bytes, nome: str = "atestado.png"):
    dados = {**FORM, "anexo": (io.BytesIO(conteudo), nome)}
    return client.post("/api/justificativas", data=dados, content_type="multipart/form-data")


def test_envia_com_anexo_e_so_dono_e_admin_veem(
    app: Flask, client: FlaskClient, funcionario: Funcionario, relogio: Relogio,
) -> None:
    relogio.agora = em(15, 0)
    logar(client)
    r = enviar(client, PNG)
    assert r.status_code == 201
    j = db.session.scalar(select(Justificativa))
    assert j.anexo_caminho.startswith("justificativas/") and j.anexo_caminho.endswith(".png")
    assert "atestado" not in j.anexo_caminho  # nome do arquivo não é usado
    assert (Path(app.config["UPLOAD_DIR"]) / j.anexo_caminho).read_bytes() == PNG
    evento = db.session.scalar(select(AuditLog).where(AuditLog.evento == "JUSTIFICATIVA_CRIADA"))
    assert evento.detalhe["anexo"] is True

    r = client.get(f"/api/justificativas/{j.id}/anexo")
    assert r.status_code == 200 and r.data == PNG and r.mimetype == "image/png"
    assert r.headers["X-Content-Type-Options"] == "nosniff" and "no-store" in r.headers["Cache-Control"]

    lista = client.get("/api/justificativas").get_json()["justificativas"]
    assert lista[0]["anexo"] == "image" and lista[0]["status_rotulo"] == "Pendente"
    assert lista[0]["categoria_rotulo"] == "Atestado médico" and lista[0]["horario_sugerido"] == "07:30"

    client.post("/api/logout")
    outro = criar_funcionario(cpf="11144477735", email="joao@exemplo.com.br")
    logar(client, outro.cpf)
    assert client.get(f"/api/justificativas/{j.id}/anexo").status_code == 404
    assert client.get("/api/justificativas").get_json()["justificativas"] == []

    client.post("/api/logout")
    criar_funcionario(cpf="39053344705", perfil=Perfil.ADMIN, email="admin@exemplo.com.br")
    logar(client, "39053344705")
    assert client.get(f"/api/justificativas/{j.id}/anexo").status_code == 200

    client.post("/api/logout")
    assert client.get(f"/api/justificativas/{j.id}/anexo").status_code == 401


def test_recusa_arquivo_que_nao_e_foto_nem_pdf(
    app: Flask, client: FlaskClient, funcionario: Funcionario, relogio: Relogio,
) -> None:
    relogio.agora = em(15, 0)
    logar(client)
    antes = set(Path(app.config["UPLOAD_DIR"]).rglob("*"))
    r = enviar(client, b"<html><script>alert(1)</script></html>", "foto.png")
    assert r.status_code == 422 and "foto (JPG" in r.get_json()["mensagem"]
    assert db.session.scalar(select(Justificativa)) is None
    assert set(Path(app.config["UPLOAD_DIR"]).rglob("*")) == antes  # nada gravado


def test_erro_no_formulario_nao_grava_arquivo(
    app: Flask, client: FlaskClient, funcionario: Funcionario, relogio: Relogio,
) -> None:
    relogio.agora = em(15, 0)
    logar(client)
    antes = set(Path(app.config["UPLOAD_DIR"]).rglob("*"))
    dados = {**FORM, "descricao": "curta", "anexo": (io.BytesIO(PDF), "a.pdf")}
    r = client.post("/api/justificativas", data=dados, content_type="multipart/form-data")
    assert r.status_code == 422
    assert set(Path(app.config["UPLOAD_DIR"]).rglob("*")) == antes


def test_arquivo_grande_demais(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    relogio.agora = em(15, 0)
    logar(client)
    r = enviar(client, b"%PDF-" + b"0" * (7 * 1024 * 1024), "grande.pdf")
    assert r.status_code == 413 and "5 MB" in r.get_json()["mensagem"]


def test_sem_anexo_por_multipart(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    relogio.agora = em(15, 0)
    logar(client)
    r = client.post("/api/justificativas", data={**FORM, "latitude": "-22.5", "longitude": "-43.1"},
                    content_type="multipart/form-data")
    assert r.status_code == 201
    assert db.session.scalar(select(Justificativa)).anexo_caminho is None
