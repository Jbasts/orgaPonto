from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.entities.enums import TipoMarcacao
from app.entities.tipos import coluna_criado_em, coluna_enum
from app.extensions import db


class Ajuste(db.Model):
    """Ajuste feito pelo admin; a marcação original permanece intacta."""

    __tablename__ = "ajustes"

    id: Mapped[int] = mapped_column(primary_key=True)
    marcacao_id: Mapped[int | None] = mapped_column(ForeignKey("marcacoes.id"))
    funcionario_id: Mapped[int] = mapped_column(ForeignKey("funcionarios.id"), index=True)
    data_referencia: Mapped[date] = mapped_column(Date, index=True)
    tipo: Mapped[TipoMarcacao] = mapped_column(coluna_enum(TipoMarcacao, "tipo_marcacao_ajuste"))
    horario_anterior: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    horario_novo: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    motivo: Mapped[str] = mapped_column(String(80))
    observacao: Mapped[str] = mapped_column(Text)
    admin_id: Mapped[int] = mapped_column(ForeignKey("funcionarios.id"))
    ip: Mapped[str | None] = mapped_column(String(45))
    criado_em: Mapped[datetime] = coluna_criado_em()
