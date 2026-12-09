from datetime import timedelta
from urllib.parse import parse_qs, urlparse

from flask.testing import FlaskClient
from sqlalchemy import func, select

from app.entities import AuditLog, Funcionario, Marcacao
from app.entities.enums import OrigemMarcacao, Perfil, TipoMarcacao
from app.extensions import db
from app.services import email_service
from app.utils import datas
from tests.conftest import LONGE, SEDE, SENHA, criar_funcionario


def logar(client: FlaskClient, senha: str = SENHA, coords: dict | None = SEDE, cpf: str = "529.982.247-25"):
    return client.post("/api/login", json={"cpf": cpf, "senha": senha, **(coords or {})})


def eventos() -> list[str]:
    return list(db.session.scalars(select(AuditLog.evento).order_by(AuditLog.id)))


def qtd_marcacoes() -> int:
    return db.session.scalar(select(func.count(Marcacao.id)))


def test_login_registra_entrada_uma_vez_so(client: FlaskClient, funcionario: Funcionario) -> None:
    r = logar(client)
    assert r.status_code == 200
    entrada = r.get_json()["entrada"]
    assert entrada["status"] == "REGISTRADA" and entrada["local"] == "Sede"
    assert entrada["distancia_m"] == 0 and entrada["horario"]

    m = db.session.scalar(select(Marcacao))
    assert m.tipo == TipoMarcacao.ENTRADA and m.origem == OrigemMarcacao.LOGIN_AUTOMATICO
    assert len(m.hash_registro) == 64 and m.dentro_area
    assert abs((m.registrado_em - datas.agora_utc()).total_seconds()) < 5  # horário do servidor

    client.post("/api/logout")
    r2 = logar(client)
    assert r2.get_json()["entrada"]["status"] == "JA_EXISTIA"
    assert qtd_marcacoes() == 1
    assert eventos().count("LOGIN_OK") == 2 and eventos().count("MARCACAO") == 1


def test_horario_enviado_pelo_celular_e_ignorado(client: FlaskClient, funcionario: Funcionario) -> None:
    client.post("/api/login", json={"cpf": "52998224725", "senha": SENHA, **SEDE,
                                    "registrado_em": "2020-01-01T08:00:00Z"})
    m = db.session.scalar(select(Marcacao))
    assert m.registrado_em.year == datas.agora_utc().year


def test_fora_da_area_faz_login_mas_bloqueia_entrada(client: FlaskClient, funcionario: Funcionario) -> None:
    r = logar(client, coords=LONGE)
    assert r.status_code == 200
    entrada = r.get_json()["entrada"]
    assert entrada["status"] == "BLOQUEADA"
    assert entrada["bloqueio"]["motivo"] == "FORA_DO_RAIO" and entrada["bloqueio"]["distancia_m"] > 500
    assert qtd_marcacoes() == 0
    assert "MARCACAO_BLOQUEADA_FORA_AREA" in eventos()


def test_sem_localizacao_bloqueia_entrada(client: FlaskClient, funcionario: Funcionario) -> None:
    entrada = logar(client, coords=None).get_json()["entrada"]
    assert entrada["status"] == "BLOQUEADA" and entrada["bloqueio"]["motivo"] == "SEM_LOCALIZACAO"
    assert "SEM_LOCALIZACAO" in eventos() and qtd_marcacoes() == 0


def test_gps_impreciso_bloqueia(client: FlaskClient, funcionario: Funcionario) -> None:
    entrada = logar(client, coords={**SEDE, "precisao": 500}).get_json()["entrada"]
    assert entrada["bloqueio"]["motivo"] == "PRECISAO_BAIXA"


def test_senha_errada_e_bloqueio_apos_5_tentativas(client: FlaskClient, funcionario: Funcionario) -> None:
    for _ in range(4):
        assert logar(client, senha="errada").status_code == 401
    r = logar(client, senha="errada")
    assert r.get_json()["erro"] == "BLOQUEADA"
    r = logar(client)  # senha certa, mas bloqueado
    assert r.status_code == 401 and r.get_json()["erro"] == "BLOQUEADA"
    assert eventos().count("CONTA_BLOQUEADA") == 1 and qtd_marcacoes() == 0

    funcionario.bloqueado_ate = datas.agora_utc() - timedelta(seconds=1)
    db.session.commit()
    assert logar(client).status_code == 200


def test_acerto_zera_tentativas(client: FlaskClient, funcionario: Funcionario) -> None:
    for _ in range(3):
        logar(client, senha="errada")
    logar(client)
    assert db.session.get(Funcionario, funcionario.id).tentativas_login == 0


def test_cpf_desconhecido_vai_para_o_log(client: FlaskClient, banco: None) -> None:
    r = logar(client, cpf="111.444.777-35")
    assert r.status_code == 401 and r.get_json()["mensagem"] == "CPF ou senha incorretos."
    log = db.session.scalar(select(AuditLog))
    assert log.evento == "LOGIN_FALHA" and log.cpf_tentado == "11144477735"


def test_inativo_nao_entra(client: FlaskClient, funcionario: Funcionario) -> None:
    funcionario.ativo = False
    db.session.commit()
    assert logar(client).get_json()["erro"] == "INATIVO"


def test_admin_entra_sem_registrar_ponto(client: FlaskClient, banco: None) -> None:
    criar_funcionario(perfil=Perfil.ADMIN)
    r = logar(client, coords=None)
    assert r.status_code == 200
    assert r.get_json()["usuario"]["perfil"] == "ADMIN" and r.get_json()["entrada"] is None
    assert qtd_marcacoes() == 0


def test_sessao_mostra_usuario_logado(client: FlaskClient, funcionario: Funcionario) -> None:
    assert client.get("/api/sessao").get_json()["usuario"] is None
    logar(client)
    assert client.get("/api/sessao").get_json()["usuario"]["primeiro_nome"] == "Maria"
    client.post("/api/logout")
    assert client.get("/api/sessao").get_json()["usuario"] is None


def test_primeiro_acesso_completo(client: FlaskClient, banco: None) -> None:
    criar_funcionario(primeiro_acesso=True)
    r = logar(client)
    assert r.get_json()["entrada"] is None
    assert r.get_json()["usuario"]["pendencias"] == ["TROCAR_SENHA", "ACEITE_LGPD"]

    ruim = client.post("/api/primeiro-acesso", json={
        "senha_atual": SENHA, "nova_senha": "abc", "confirmacao": "abd", "aceite_lgpd": False, **SEDE,
    })
    assert ruim.status_code == 422 and len(ruim.get_json()["erros"]) >= 3
    assert qtd_marcacoes() == 0

    ok = client.post("/api/primeiro-acesso", json={
        "senha_atual": SENHA, "nova_senha": "NovaSenha9", "confirmacao": "NovaSenha9",
        "aceite_lgpd": True, **SEDE,
    })
    dados = ok.get_json()
    assert ok.status_code == 200 and dados["usuario"]["pendencias"] == []
    assert dados["entrada"]["status"] == "REGISTRADA" and dados["email_enviado"] is True
    assert {"SENHA_ALTERADA", "ACEITE_LGPD", "EMAIL_CONFIRMACAO_ENVIADA", "MARCACAO"} <= set(eventos())

    client.post("/api/logout")
    assert logar(client).status_code == 401  # senha antiga não vale mais
    assert logar(client, senha="NovaSenha9").status_code == 200


def test_link_de_confirmacao_de_email(client: FlaskClient, funcionario: Funcionario) -> None:
    logar(client)
    assert client.post("/api/email/reenviar").get_json()["enviado"] is True
    corpo = email_service.caixa_saida[-1].get_content()
    link = next(linha for linha in corpo.splitlines() if "confirmar-email?token=" in linha)
    token = parse_qs(urlparse(link.strip()).query)["token"][0]

    assert client.post("/api/email/confirmar", json={"token": "lixo"}).status_code == 400
    r = client.post("/api/email/confirmar", json={"token": token})
    assert r.status_code == 200
    assert db.session.get(Funcionario, funcionario.id).email_confirmado_em is not None
    assert client.get("/api/sessao").get_json()["usuario"]["email_confirmado"] is True


def test_token_de_email_antigo_nao_vale_apos_trocar_email(client: FlaskClient, funcionario: Funcionario) -> None:
    logar(client)
    client.post("/api/email/reenviar")
    corpo = email_service.caixa_saida[-1].get_content()
    token = corpo.split("token=")[1].split()[0]
    funcionario.email = "novo@exemplo.com.br"
    db.session.commit()
    assert client.post("/api/email/confirmar", json={"token": token}).status_code == 400


def test_rotas_protegidas_sem_login(client: FlaskClient, banco: None) -> None:
    assert client.post("/api/primeiro-acesso", json={}).status_code == 401
    assert client.post("/api/email/reenviar").status_code == 401
    assert client.get("/api/nao-existe").status_code == 404


def test_verificacao_publica_de_localizacao(client: FlaskClient, funcionario: Funcionario) -> None:
    dentro = client.post("/api/publico/localizacao", json=SEDE).get_json()
    fora = client.post("/api/publico/localizacao", json=LONGE).get_json()
    assert dentro["dentro"] is True and dentro["local"] == "Sede"
    assert fora["dentro"] is False and fora["motivo"] == "FORA_DO_RAIO"
    assert client.get("/api/publico/info").get_json()["jornada"] == "08:00 às 17:40"
