from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, ForeignKey, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.entities.enums import CategoriaJustificativa, StatusJustificativa, TipoMarcacao
from app.entities.tipos import coluna_criado_em, coluna_enum
from app.extensions import db


class Justificativa(db.Model):
    __tablename__ = "justificativas"

    id: Mapped[int] = mapped_column(primary_key=True)
    funcionario_id: Mapped[int] = mapped_column(ForeignKey("funcionarios.id"), index=True)
    data_referencia: Mapped[date] = mapped_column(Date)
    tipo_marcacao: Mapped[TipoMarcacao | None] = mapped_column(
        coluna_enum(TipoMarcacao, "tipo_marcacao_justificativa")
    )
    categoria: Mapped[CategoriaJustificativa] = mapped_column(
        coluna_enum(CategoriaJustificativa, "categoria_justificativa")
    )
    horario_sugerido: Mapped[time | None] = mapped_column(Time)
    descricao: Mapped[str] = mapped_column(Text)
    anexo_caminho: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[StatusJustificativa] = mapped_column(
        coluna_enum(StatusJustificativa, "status_justificativa"),
        default=StatusJustificativa.PENDENTE,
        index=True,
    )
    resposta_admin: Mapped[str | None] = mapped_column(Text)
    admin_id: Mapped[int | None] = mapped_column(ForeignKey("funcionarios.id"))
    analisado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    criado_em: Mapped[datetime] = coluna_criado_em()
