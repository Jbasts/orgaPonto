from datetime import date, datetime, timedelta, timezone

import pytest
from flask.testing import FlaskClient
from sqlalchemy import func, select

from app.entities import Ajuste, AuditLog, Funcionario, Marcacao, Ocorrencia
from app.entities.enums import OrigemMarcacao, TipoMarcacao as T, TipoOcorrencia
from app.extensions import db
from app.services import dia_service
from app.services.ponto_service import calcular_hash
from app.utils import datas
from tests.conftest import LONGE, SEDE, SENHA

QUARTA = date(2026, 12, 9)
TZ = "America/Sao_Paulo"


def em(h: int, m: int = 0, dia: date = QUARTA) -> datetime:
    """Horário de São Paulo (UTC-3) convertido para UTC."""
    return datetime(dia.year, dia.month, dia.day, h, m, tzinfo=timezone.utc) + timedelta(hours=3)


class Relogio:
    def __init__(self) -> None:
        self.agora = em(8, 0)

    def __call__(self) -> datetime:
        return self.agora


@pytest.fixture
def relogio(monkeypatch: pytest.MonkeyPatch) -> Relogio:
    r = Relogio()
    monkeypatch.setattr(datas, "agora_utc", r)
    return r


def logar(client: FlaskClient, coords: dict | None = SEDE) -> dict:
    return client.post("/api/login", json={"cpf": "52998224725", "senha": SENHA, **(coords or {})}).get_json()


def marcar(client: FlaskClient, tipo: str, coords: dict | None = SEDE, **extra):
    return client.post("/api/ponto/marcar", json={"tipo": tipo, **(coords or {}), **extra})


def marcacoes() -> list[Marcacao]:
    return list(db.session.scalars(select(Marcacao).order_by(Marcacao.id)))


def test_dia_completo_com_cadeia_de_hash(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    relogio.agora = em(7, 58)
    assert logar(client)["entrada"]["status"] == "REGISTRADA"
    relogio.agora = em(12, 0)
    assert marcar(client, "SAIDA_ALMOCO").status_code == 201
    relogio.agora = em(12, 40)
    r = marcar(client, "VOLTA_ALMOCO")
    assert r.status_code == 201
    assert "0h40" in r.get_json()["avisos"][0]  # almoço curto: avisa sem bloquear
    relogio.agora = em(17, 42)
    r = marcar(client, "SAIDA")
    assert r.status_code == 201 and r.get_json()["horario"] == "17:42"

    ms = marcacoes()
    assert [m.tipo for m in ms] == [T.ENTRADA, T.SAIDA_ALMOCO, T.VOLTA_ALMOCO, T.SAIDA]
    assert ms[0].origem == OrigemMarcacao.LOGIN_AUTOMATICO
    assert all(m.origem == OrigemMarcacao.MANUAL for m in ms[1:])
    anterior = None
    for m in ms:
        assert m.hash_registro == calcular_hash(m.funcionario_id, m.tipo, m.registrado_em, anterior)
        anterior = m.hash_registro

    fim = client.get("/api/ponto/hoje").get_json()
    assert fim["proxima"] is None and fim["trabalhado_minutos"] == 242 + 302


def test_ordem_nao_pode_pular_nem_repetir(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    logar(client)
    r = marcar(client, "SAIDA")
    assert r.status_code == 409 and r.get_json()["erro"] == "FORA_DE_ORDEM"
    assert "Saída para o almoço" in r.get_json()["mensagem"]
    r = marcar(client, "ENTRADA")
    assert r.status_code == 409 and r.get_json()["erro"] == "JA_EXISTIA"
    assert marcar(client, "LANCHE").status_code == 422
    assert len(marcacoes()) == 1


def test_fora_da_area_bloqueia_e_registra_no_log(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    logar(client)
    relogio.agora = em(12, 0)
    r = marcar(client, "SAIDA_ALMOCO", coords=LONGE)
    assert r.status_code == 403 and r.get_json()["erro"] == "BLOQUEADA"
    assert len(marcacoes()) == 1
    log = db.session.scalar(select(AuditLog).where(AuditLog.evento == "MARCACAO_BLOQUEADA_FORA_AREA"))
    assert log.detalhe["acao"] == "MARCAR_SAIDA_ALMOCO"
    assert marcar(client, "SAIDA_ALMOCO", coords=None).get_json()["erro"] == "BLOQUEADA"


def test_entrada_manual_depois_de_login_bloqueado(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    assert logar(client, coords=LONGE)["entrada"]["status"] == "BLOQUEADA"
    relogio.agora = em(8, 6)
    r = marcar(client, "ENTRADA")
    assert r.status_code == 201
    assert r.get_json()["situacao"]["texto"] == "Atraso de 0h06"
    assert marcacoes()[0].origem == OrigemMarcacao.MANUAL


def test_horario_do_celular_e_ignorado(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    logar(client)
    relogio.agora = em(12, 0)
    marcar(client, "SAIDA_ALMOCO", registrado_em="2026-12-09T09:00:00-03:00", horario="09:00")
    assert marcacoes()[1].registrado_em == em(12, 0)


def test_meu_dia_ao_vivo(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    logar(client)
    relogio.agora = em(10, 30)
    d = client.get("/api/ponto/hoje").get_json()
    assert d["trabalhado_minutos"] == 150 and d["contando"] is True
    assert d["proxima"] == {"tipo": "SAIDA_ALMOCO", "rotulo": "Saída para o almoço"}
    assert d["jornada"]["meta_minutos"] == 520 and d["banco_minutos"] == 0
    entrada = d["linha_do_tempo"][0]
    assert entrada["horario"] == "08:00" and entrada["automatica"] and entrada["estado"] == "feito"
    assert [i["estado"] for i in d["linha_do_tempo"][1:]] == ["proximo", "pendente", "pendente"]

    relogio.agora = em(12, 0)
    marcar(client, "SAIDA_ALMOCO")
    relogio.agora = em(12, 30)
    d = client.get("/api/ponto/hoje").get_json()
    assert d["trabalhado_minutos"] == 240 and d["contando"] is False  # no almoço, relógio parado


def test_previa_mostra_distancia_e_intervalo(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    logar(client)
    relogio.agora = em(12, 0)
    marcar(client, "SAIDA_ALMOCO")
    relogio.agora = em(12, 45)
    perto = {"latitude": -22.5150, "longitude": -43.1750, "precisao": 15}
    p = client.post("/api/ponto/previa", json=perto).get_json()
    assert p["tipo"] == "VOLTA_ALMOCO" and p["horario"] == "12:45"
    assert p["dentro"] is True and 30 < p["distancia_m"] < 45
    assert p["dy_m"] < 0 and p["dx_m"] > 0  # ao sul e a leste do centro
    assert p["intervalo_minutos"] == 45 and "mínimo" in p["aviso"]
    assert len(marcacoes()) == 2  # a prévia não grava nada


def criar_dia(f: Funcionario, dia: date, horarios: dict[T, tuple[int, int]]) -> None:
    for tipo, (h, m) in horarios.items():
        db.session.add(Marcacao(
            funcionario_id=f.id, tipo=tipo, registrado_em=em(h, m, dia), data_referencia=dia,
            origem=OrigemMarcacao.MANUAL, hash_registro="0" * 64, dentro_area=True,
        ))
    db.session.commit()


def test_banco_de_horas_soma_dias_fechados(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    segunda, terca = date(2026, 12, 7), date(2026, 12, 8)
    criar_dia(funcionario, segunda, {T.ENTRADA: (8, 0), T.SAIDA_ALMOCO: (12, 0),
                                     T.VOLTA_ALMOCO: (13, 0), T.SAIDA: (18, 0)})  # +20
    criar_dia(funcionario, terca, {T.ENTRADA: (8, 14), T.SAIDA_ALMOCO: (12, 0),
                                   T.VOLTA_ALMOCO: (13, 0), T.SAIDA: (17, 40)})  # -14
    logar(client)
    assert client.get("/api/ponto/hoje").get_json()["banco_minutos"] == 6  # hoje não entra


def test_status_dos_dias(funcionario: Funcionario, relogio: Relogio) -> None:
    relogio.agora = em(9, 0, date(2026, 12, 14))  # segunda seguinte
    criar_dia(funcionario, date(2026, 12, 7), {T.ENTRADA: (8, 0), T.SAIDA_ALMOCO: (12, 0),
                                               T.VOLTA_ALMOCO: (13, 0), T.SAIDA: (17, 40)})
    criar_dia(funcionario, date(2026, 12, 8), {T.ENTRADA: (8, 20), T.SAIDA_ALMOCO: (12, 0),
                                               T.VOLTA_ALMOCO: (13, 0), T.SAIDA: (17, 40)})
    criar_dia(funcionario, date(2026, 12, 9), {T.ENTRADA: (8, 0), T.SAIDA_ALMOCO: (12, 0),
                                               T.VOLTA_ALMOCO: (13, 0)})
    criar_dia(funcionario, date(2026, 12, 14), {T.ENTRADA: (8, 0)})
    db.session.add(Ocorrencia(tipo=TipoOcorrencia.FERIADO, data_inicio=date(2026, 12, 11),
                              data_fim=date(2026, 12, 11), abona_horas=True))
    db.session.commit()

    dias = dia_service.resumo_periodo(funcionario, date(2026, 12, 7), date(2026, 12, 20), TZ)
    status = {d.data.day: d.status for d in dias}
    assert status == {7: "OK", 8: "ATRASO", 9: "INCOMPLETO", 10: "FALTA", 11: "ABONADO",
                      12: "FOLGA", 13: "FOLGA", 14: "EM_ANDAMENTO"}  # futuro fica de fora
    saldos = {d.data.day: d.resultado.saldo for d in dias}
    assert saldos[10] == -520 and saldos[11] == 0 and saldos[14] == 0


def test_ajuste_do_admin_prevalece_e_avisa(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    logar(client)
    m = marcacoes()[0]
    db.session.add(Ajuste(
        marcacao_id=m.id, funcionario_id=funcionario.id, data_referencia=QUARTA, tipo=T.ENTRADA,
        horario_anterior=m.registrado_em, horario_novo=em(7, 50), motivo="ERRO_GPS",
        observacao="Chegou antes, GPS falhou.", admin_id=funcionario.id,
    ))
    db.session.commit()
    relogio.agora = em(10, 0)
    d = client.get("/api/ponto/hoje").get_json()
    entrada = d["linha_do_tempo"][0]
    assert entrada["horario"] == "07:50" and entrada["ajustada"] is True
    assert d["trabalhado_minutos"] == 130
    assert d["avisos"][0]["tipo"] == "AJUSTE" and "07:50" in d["avisos"][0]["texto"]
    assert db.session.get(Marcacao, m.id).registrado_em == em(8, 0)  # original intacta
    assert db.session.scalar(select(func.count(Marcacao.id))) == 1


def test_admin_nao_tem_meu_dia(client: FlaskClient, banco: None) -> None:
    from app.entities.enums import Perfil
    from tests.conftest import criar_funcionario
    criar_funcionario(perfil=Perfil.ADMIN)
    logar(client, coords=None)
    assert client.get("/api/ponto/hoje").status_code == 403
    assert marcar(client, "ENTRADA").status_code == 403
