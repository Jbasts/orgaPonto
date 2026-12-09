from datetime import date, datetime, timezone

import pytest

from app.utils import datas, geo


def test_haversine_um_grau_de_latitude() -> None:
    assert geo.haversine_metros(0, 0, 1, 0) == pytest.approx(111_195, abs=1)


def test_haversine_mesmo_ponto() -> None:
    assert geo.haversine_metros(-22.5148, -43.1753, -22.5148, -43.1753) == 0


def test_haversine_100m_na_sede() -> None:
    # ~0,0009° de latitude ≈ 100 m
    assert geo.haversine_metros(-22.5148, -43.1753, -22.5157, -43.1753) == pytest.approx(100, abs=1)


def test_data_referencia_noite_ainda_e_o_mesmo_dia() -> None:
    momento = datetime(2026, 12, 10, 1, 30, tzinfo=timezone.utc)  # 22:30 em SP
    assert datas.data_referencia(momento) == date(2026, 12, 9)
    assert datas.para_local(momento).hour == 22


def test_para_local_exige_fuso() -> None:
    with pytest.raises(ValueError):
        datas.para_local(datetime(2026, 12, 9, 8, 0))


def test_agora_utc_tem_fuso() -> None:
    assert datas.agora_utc().utcoffset().total_seconds() == 0


def test_semana_iso() -> None:
    assert datas.semana_iso(date(2026, 12, 9)) == "2026-W50"
    assert datas.inicio_fim_semana(2026, 50) == (date(2026, 12, 7), date(2026, 12, 13))
