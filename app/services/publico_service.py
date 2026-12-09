"""Informações exibidas antes do login."""
from typing import Any

from app.repositories.jornada_repository import JornadaRepository
from app.utils import datas


def info(tz: str) -> dict[str, Any]:
    """Hora do servidor (o relógio da tela segue o servidor) e jornada padrão."""
    jornadas = JornadaRepository.listar()
    jornada = jornadas[0] if jornadas else None
    return {
        "agora": datas.para_local(datas.agora_utc(), tz).isoformat(),
        "jornada": (
            f"{jornada.entrada:%H:%M} às {jornada.saida:%H:%M}" if jornada else None
        ),
    }
