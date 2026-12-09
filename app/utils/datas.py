"""Datas e fuso horário da empresa. Banco sempre em UTC; tela no fuso da empresa."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TZ_PADRAO = "America/Sao_Paulo"


def agora_utc() -> datetime:
    """Horário atual do servidor, em UTC."""
    return datetime.now(timezone.utc)


def para_local(momento: datetime, tz: str = TZ_PADRAO) -> datetime:
    """Converte um datetime com fuso (UTC) para o fuso da empresa."""
    if momento.tzinfo is None:
        raise ValueError("datetime sem fuso horário")
    return momento.astimezone(ZoneInfo(tz))


def data_referencia(momento: datetime, tz: str = TZ_PADRAO) -> date:
    """Dia da marcação no fuso da empresa (23h de SP ainda é o mesmo dia)."""
    return para_local(momento, tz).date()


def semana_iso(dia: date) -> str:
    """Ex.: '2026-W50'."""
    ano, semana, _ = dia.isocalendar()
    return f"{ano}-W{semana:02d}"


def inicio_fim_semana(ano: int, semana: int) -> tuple[date, date]:
    """Segunda e domingo da semana ISO."""
    inicio = date.fromisocalendar(ano, semana, 1)
    return inicio, inicio + timedelta(days=6)
