from sqlalchemy import Boolean, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


class Local(db.Model):
    __tablename__ = "locais"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True)
    endereco: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    raio_metros: Mapped[int] = mapped_column(Integer, default=150)
    precisao_maxima_metros: Mapped[int] = mapped_column(Integer, default=100)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
