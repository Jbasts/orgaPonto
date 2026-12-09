"""Importa todas as entidades para o Alembic enxergá-las."""
from app.entities.ajuste import Ajuste
from app.entities.audit_log import AuditLog
from app.entities.backup import Backup
from app.entities.funcionario import Funcionario
from app.entities.jornada import Jornada
from app.entities.justificativa import Justificativa
from app.entities.local import Local
from app.entities.marcacao import Marcacao
from app.entities.ocorrencia import Ocorrencia

__all__ = [
    "Ajuste", "AuditLog", "Backup", "Funcionario", "Jornada",
    "Justificativa", "Local", "Marcacao", "Ocorrencia",
]
