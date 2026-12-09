from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.entities.enums import OrigemMarcacao, TipoMarcacao
from app.entities.tipos import coluna_enum
from app.extensions import db


class Marcacao(db.Model):
    """Marcação original: nunca é editada nem apagada."""

    __tablename__ = "marcacoes"
    __table_args__ = (
        UniqueConstraint("funcionario_id", "data_referencia", "tipo", name="uq_marcacao_dia_tipo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    funcionario_id: Mapped[int] = mapped_column(ForeignKey("funcionarios.id"), index=True)
    tipo: Mapped[TipoMarcacao] = mapped_column(coluna_enum(TipoMarcacao, "tipo_marcacao"))
    registrado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # horário do servidor
    data_referencia: Mapped[date] = mapped_column(Date, index=True)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    precisao_metros: Mapped[float | None] = mapped_column(Float)
    distancia_metros: Mapped[float | None] = mapped_column(Float)
    dentro_area: Mapped[bool] = mapped_column(Boolean, default=False)
    externo: Mapped[bool] = mapped_column(Boolean, default=False)
    ip: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(String(400))
    origem: Mapped[OrigemMarcacao] = mapped_column(coluna_enum(OrigemMarcacao, "origem_marcacao"))
    hash_registro: Mapped[str] = mapped_column(String(64))
