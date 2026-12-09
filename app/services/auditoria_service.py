"""Gravação de eventos no audit_log."""
from typing import Any

from app.entities import AuditLog
from app.repositories.audit_log_repository import AuditLogRepository
from app.services.contexto import Contexto, Coordenadas


def registrar(
    evento: str,
    contexto: Contexto,
    funcionario_id: int | None = None,
    cpf_tentado: str | None = None,
    detalhe: dict[str, Any] | None = None,
    coordenadas: Coordenadas | None = None,
) -> AuditLog:
    """Adiciona o evento à sessão. Quem chama decide o commit."""
    return AuditLogRepository.adicionar(AuditLog(
        evento=evento,
        funcionario_id=funcionario_id,
        cpf_tentado=cpf_tentado,
        detalhe=detalhe,
        ip=contexto.ip,
        user_agent=(contexto.user_agent or "")[:400] or None,
        latitude=coordenadas.latitude if coordenadas else None,
        longitude=coordenadas.longitude if coordenadas else None,
    ))
