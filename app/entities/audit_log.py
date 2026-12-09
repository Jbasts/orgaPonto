from datetime import datetime

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.entities.tipos import coluna_criado_em
from app.extensions import db


class AuditLog(db.Model):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    funcionario_id: Mapped[int | None] = mapped_column(ForeignKey("funcionarios.id"), index=True)
    cpf_tentado: Mapped[str | None] = mapped_column(String(11))
    evento: Mapped[str] = mapped_column(String(50), index=True)
    detalhe: Mapped[dict | None] = mapped_column(JSONB)
    ip: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(String(400))
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    criado_em: Mapped[datetime] = coluna_criado_em()
