from datetime import date, datetime

from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.entities.tipos import coluna_criado_em
from app.extensions import db


class Backup(db.Model):
    __tablename__ = "backups"

    id: Mapped[int] = mapped_column(primary_key=True)
    semana_iso: Mapped[str] = mapped_column(String(10), index=True)  # ex.: "2026-W50"
    periodo_inicio: Mapped[date] = mapped_column(Date)
    periodo_fim: Mapped[date] = mapped_column(Date)
    gerado_em: Mapped[datetime] = coluna_criado_em()
    admin_id: Mapped[int | None] = mapped_column(ForeignKey("funcionarios.id"))
    qtd_registros: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    nome_arquivo: Mapped[str] = mapped_column(String(120))
