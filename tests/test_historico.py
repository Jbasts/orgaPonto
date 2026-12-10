from datetime import date

import pytest
from flask.testing import FlaskClient

from app.entities import Ajuste, Funcionario, Justificativa, Ocorrencia
from app.entities.enums import CategoriaJustificativa, StatusJustificativa, TipoMarcacao as T, TipoOcorrencia
from app.extensions import db
from app.services.historico_service import PeriodoInvalido, calcular_periodo
from app.utils.datas import titulo_intervalo
from tests.test_ponto import Relogio, criar_dia, em, logar, relogio  # noqa: F401

SEG = date(2026, 12, 7)
COMPLETO = {T.ENTRADA: (8, 0), T.SAIDA_ALMOCO: (12, 0), T.VOLTA_ALMOCO: (13, 0), T.SAIDA: (17, 40)}


def test_periodo_semana_e_navegacao() -> None:
    hoje = date(2026, 12, 9)
    p = calcular_periodo("semana", hoje)
    assert (p.inicio, p.fim) == (SEG, date(2026, 12, 13))
    assert p.anterior == date(2026, 11, 30) and p.proximo is None  # não navega para o futuro
    p = calcular_periodo("semana", hoje, ref=date(2026, 12, 2))
    assert p.inicio == date(2026, 11, 30) and p.proximo == SEG


def test_periodo_mes() -> None:
    p = calcular_periodo("mes", date(2026, 12, 9), ref=date(2026, 11, 15))
    assert (p.inicio, p.fim) == (date(2026, 11, 1), date(2026, 11, 30))
    assert p.titulo == "Novembro de 2026" and p.proximo == date(2026, 12, 1)
    assert calcular_periodo("mes", date(2026, 12, 9)).proximo is None


@pytest.mark.parametrize("inicio,fim,trecho", [
    (None, date(2026, 12, 1), "Informe"),
    (date(2026, 12, 5), date(2026, 12, 1), "antes do início"),
    (date(2026, 12, 20), date(2026, 12, 25), "não começou"),
    (date(2026, 1, 1), date(2026, 12, 1), "até 93 dias"),
])
def test_periodo_livre_invalido(inicio, fim, trecho: str) -> None:
    with pytest.raises(PeriodoInvalido, match=trecho):
        calcular_periodo("periodo", date(2026, 12, 9), inicio=inicio, fim=fim)


def test_periodo_livre_corta_no_hoje() -> None:
    p = calcular_periodo("periodo", date(2026, 12, 9), inicio=date(2026, 12, 1), fim=date(2026, 12, 31))
    assert p.fim == date(2026, 12, 9)


def test_titulos() -> None:
    assert titulo_intervalo(date(2026, 12, 1), date(2026, 12, 5)) == "01 a 05 de dezembro"
    assert titulo_intervalo(date(2026, 11, 30), date(2026, 12, 4)) == "30 de novembro a 04 de dezembro"


def _semana(funcionario: Funcionario) -> None:
    funcionario.criado_em = em(7, 0, date(2026, 12, 1))
    criar_dia(funcionario, SEG, {**COMPLETO, T.SAIDA: (17, 44)})
    criar_dia(funcionario, date(2026, 12, 8), {**COMPLETO, T.ENTRADA: (8, 14)})
    criar_dia(funcionario, date(2026, 12, 9), {k: v for k, v in COMPLETO.items() if k != T.SAIDA})
    criar_dia(funcionario, date(2026, 12, 10), COMPLETO)
    db.session.add(Ajuste(
        funcionario_id=funcionario.id, data_referencia=date(2026, 12, 10), tipo=T.SAIDA,
        horario_novo=em(18, 30, date(2026, 12, 10)), motivo="ESQUECIMENTO",
        observacao="Ficou até mais tarde.", admin_id=funcionario.id,
    ))
    db.session.add(Ocorrencia(funcionario_id=funcionario.id, tipo=TipoOcorrencia.ATESTADO,
                              data_inicio=date(2026, 12, 11), data_fim=date(2026, 12, 11), abona_horas=True))
    db.session.add(Justificativa(
        funcionario_id=funcionario.id, data_referencia=date(2026, 12, 9), tipo_marcacao=T.SAIDA,
        categoria=CategoriaJustificativa.ESQUECIMENTO, descricao="Bateria acabou.",
        status=StatusJustificativa.PENDENTE,
    ))
    db.session.commit()


def test_historico_da_semana(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    _semana(funcionario)
    relogio.agora = em(10, 0, date(2026, 12, 14))
    logar(client)  # segunda seguinte: entrada automática
    r = client.get("/api/ponto/historico?modo=semana&ref=2026-12-09")
    assert r.status_code == 200
    h = r.get_json()
    dias = {d["dia"]: d for d in h["dias"]}
    assert list(dias) == ["07", "08", "09", "10", "11"]  # sábado e domingo sem marcação somem
    assert h["titulo"] == "07 a 11 de dezembro"
    assert [dias[x]["status_rotulo"] for x in dias] == ["OK", "Atraso", "Falta saída", "Ajustado", "Abonado"]
    assert dias["11"]["ocorrencia"] == "Atestado médico"
    saida = dias["10"]["marcacoes"][3]
    assert saida["horario"] == "18:30" and saida["ajustada"] and saida["motivo_ajuste"] == "ESQUECIMENTO"
    assert dias["09"]["faltando"] == ["SAIDA"]
    assert dias["09"]["justificativas"][0]["status"] == "PENDENTE"
    assert h["proximo"] == "2026-12-14" and h["anterior"] == "2026-11-30"

    t = h["totais"]
    assert t["previsto_minutos"] == 4 * 520  # sexta abonada
    assert t["saldo_minutos"] == sum(d["saldo_minutos"] for d in h["dias"])
    assert t["trabalhado_minutos"] == sum(d["trabalhado_minutos"] for d in h["dias"])


def test_dia_de_hoje_nao_entra_nos_totais(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    funcionario.criado_em = em(7, 0, SEG)
    db.session.commit()
    relogio.agora = em(10, 0, SEG)
    logar(client)
    h = client.get("/api/ponto/historico").get_json()
    assert [d["status"] for d in h["dias"]] == ["EM_ANDAMENTO"]
    assert h["totais"] == {"trabalhado_minutos": 0, "previsto_minutos": 0, "saldo_minutos": 0}


def test_sem_falta_antes_do_cadastro(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    funcionario.criado_em = em(7, 0, date(2026, 12, 9))
    db.session.commit()
    logar(client)  # quarta, 08:00
    h = client.get("/api/ponto/historico?modo=mes").get_json()
    assert [d["data"] for d in h["dias"]] == ["2026-12-09"]


def test_historico_filtro_invalido(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    logar(client)
    r = client.get("/api/ponto/historico?modo=periodo&inicio=2026-12-05&fim=2026-12-01")
    assert r.status_code == 422 and "antes do início" in r.get_json()["mensagem"]
    assert client.get("/api/ponto/historico?modo=ano").status_code == 422


def test_sugestao_para_dia_passado(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    _semana(funcionario)
    relogio.agora = em(10, 0, date(2026, 12, 14))
    logar(client)
    s = client.get("/api/justificativas/sugestao?data=2026-12-09").get_json()
    assert s["status_rotulo"] == "Falta saída" and s["tipo_marcacao"] == "SAIDA" and s["horario"] == "17:40"
    assert s["dia_semana"] == "Quarta"
    s = client.get("/api/justificativas/sugestao").get_json()
    assert s["data"] == "2026-12-14" and s["tipo_marcacao"] == "SAIDA_ALMOCO" and s["horario"] == "10:00"
