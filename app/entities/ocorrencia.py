from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.entities.enums import TipoOcorrencia
from app.entities.tipos import coluna_enum
from app.extensions import db


class Ocorrencia(db.Model):
    """Férias, atestado, folga ou feriado. funcionario_id nulo = vale para todos."""

    __tablename__ = "ocorrencias"

    id: Mapped[int] = mapped_column(primary_key=True)
    funcionario_id: Mapped[int | None] = mapped_column(ForeignKey("funcionarios.id"), index=True)
    tipo: Mapped[TipoOcorrencia] = mapped_column(coluna_enum(TipoOcorrencia, "tipo_ocorrencia"))
    data_inicio: Mapped[date] = mapped_column(Date)
    data_fim: Mapped[date] = mapped_column(Date)
    abona_horas: Mapped[bool] = mapped_column(Boolean, default=True)
    descricao: Mapped[str | None] = mapped_column(String(255))
