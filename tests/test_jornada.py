from datetime import date, time

from app.entities.enums import TipoMarcacao as T
from app.services.jornada_service import (
    ParametrosJornada, banco_de_horas, calcular_dia, formatar_minutos, minutos_previstos,
)

P = ParametrosJornada()
QUARTA = date(2026, 12, 9)
SABADO = date(2026, 12, 12)


def marc(e: str | None, sa: str | None, va: str | None, s: str | None) -> dict[T, time]:
    valores = zip((T.ENTRADA, T.SAIDA_ALMOCO, T.VOLTA_ALMOCO, T.SAIDA), (e, sa, va, s))
    return {t: time.fromisoformat(v) for t, v in valores if v}


def test_previsto_8h40_em_dia_util() -> None:
    assert minutos_previstos(P, QUARTA) == 520
    assert formatar_minutos(520) == "8h40"


def test_previsto_zero_no_fim_de_semana_e_abonado() -> None:
    assert minutos_previstos(P, SABADO) == 0
    assert minutos_previstos(P, QUARTA, abonado=True) == 0


def test_dia_completo_dentro_da_tolerancia() -> None:
    r = calcular_dia(P, QUARTA, marc("07:58", "12:00", "13:00", "17:42"))
    assert r.trabalhado == 524
    assert r.saldo == 0 and r.atraso == 0 and r.dentro_tolerancia
    assert r.intervalo == 60 and not r.intervalo_insuficiente


def test_atraso_de_14_minutos() -> None:
    r = calcular_dia(P, QUARTA, marc("08:14", "12:00", "13:00", "17:40"))
    assert r.trabalhado == 506
    assert r.saldo == -14 and r.atraso == 14 and not r.dentro_tolerancia


def test_dia_no_limite_de_10_minutos() -> None:
    r = calcular_dia(P, QUARTA, marc("08:05", "12:00", "13:00", "17:35"))
    assert r.saldo == 0 and r.dentro_tolerancia


def test_soma_acima_de_10_minutos_conta_tudo() -> None:
    r = calcular_dia(P, QUARTA, marc("08:04", "12:00", "13:04", "17:36"))
    assert r.saldo == -12 and r.atraso == 8


def test_uma_marcacao_acima_de_5_minutos_conta() -> None:
    r = calcular_dia(P, QUARTA, marc("08:07", "12:00", "13:00", "17:40"))
    assert r.saldo == -7 and r.atraso == 7


def test_hora_extra_fora_da_tolerancia() -> None:
    r = calcular_dia(P, QUARTA, marc("08:00", "12:00", "13:00", "18:30"))
    assert r.saldo == 50


def test_falta_de_saida() -> None:
    r = calcular_dia(P, QUARTA, marc("08:00", "12:00", "13:00", None))
    assert r.faltando == [T.SAIDA] and r.incompleto
    assert r.trabalhado == 240 and r.saldo == 240 - 520


def test_almoco_menor_que_1h() -> None:
    r = calcular_dia(P, QUARTA, marc("08:00", "12:00", "12:40", "17:40"))
    assert r.intervalo == 40 and r.intervalo_insuficiente
    assert r.trabalhado == 540 and r.saldo == 20


def test_sem_almoco_acima_de_6h_e_insuficiente() -> None:
    r = calcular_dia(P, QUARTA, marc("08:00", None, None, "17:00"))
    assert r.trabalhado == 540 and r.intervalo is None and r.intervalo_insuficiente


def test_falta_o_dia_inteiro() -> None:
    r = calcular_dia(P, QUARTA, {})
    assert r.saldo == -520 and not r.incompleto


def test_trabalho_no_sabado_vira_extra() -> None:
    r = calcular_dia(P, SABADO, marc("08:00", None, None, "12:00"))
    assert r.saldo == 240


def test_banco_de_horas_do_periodo() -> None:
    dias = [
        calcular_dia(P, QUARTA, marc("08:14", "12:00", "13:00", "17:40")),  # -14
        calcular_dia(P, QUARTA, marc("08:00", "12:00", "13:00", "18:30")),  # +50
    ]
    assert banco_de_horas(dias) == 36
    assert formatar_minutos(-14) == "-0h14"
