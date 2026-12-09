from datetime import date, datetime, time, timezone

from app.entities import Local
from app.entities.enums import TipoMarcacao as T
from app.services import geofence_service as g
from app.services.contexto import Coordenadas
from app.services.jornada_service import ParametrosJornada, situacao_marcacao
from app.services.ponto_service import calcular_hash
from app.utils.aparelho import descrever

LOCAL = Local(nome="Sede", latitude=-22.5148, longitude=-43.1753, raio_metros=150,
              precisao_maxima_metros=100, ativo=True)


def test_geofence_dentro_fora_e_precisao() -> None:
    assert g.avaliar(LOCAL, Coordenadas(-22.5148, -43.1753, 10)).permitido
    assert g.avaliar(LOCAL, Coordenadas(-22.5160, -43.1753, 10)).permitido  # ~133 m
    fora = g.avaliar(LOCAL, Coordenadas(-22.5165, -43.1753, 10))  # ~189 m
    assert not fora.permitido and fora.motivo == g.FORA_DO_RAIO
    assert g.avaliar(LOCAL, Coordenadas(-22.5148, -43.1753, 150)).motivo == g.PRECISAO_BAIXA
    assert g.avaliar(LOCAL, None).motivo == g.SEM_LOCALIZACAO
    assert g.avaliar(None, Coordenadas(0, 0, 1)).motivo == g.SEM_LOCAL


def test_hash_encadeado() -> None:
    momento = datetime(2026, 12, 9, 11, 0, tzinfo=timezone.utc)
    h1 = calcular_hash(1, T.ENTRADA, momento, None)
    assert h1 == calcular_hash(1, T.ENTRADA, momento, None)
    assert len(h1) == 64
    assert calcular_hash(1, T.ENTRADA, momento, "abc") != h1  # depende do anterior
    assert calcular_hash(2, T.ENTRADA, momento, None) != h1


def test_situacao_da_entrada() -> None:
    p, quarta = ParametrosJornada(), date(2026, 12, 9)
    assert situacao_marcacao(p, quarta, T.ENTRADA, time(7, 57)) == ("No horário (tolerância de 5 min)", "ok")
    assert situacao_marcacao(p, quarta, T.ENTRADA, time(8, 14)) == ("Atraso de 0h14", "warn")
    assert situacao_marcacao(p, quarta, T.ENTRADA, time(7, 30))[1] == "info"
    assert situacao_marcacao(p, date(2026, 12, 12), T.ENTRADA, time(9, 0))[1] == "info"


def test_descricao_do_aparelho() -> None:
    iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1"
    android = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"
    assert descrever(iphone) == "iPhone · Safari"
    assert descrever(android) == "Android · Chrome"
    assert descrever(None) == "Aparelho · Navegador"
