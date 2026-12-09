from datetime import time

from sqlalchemy import Integer, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


class Jornada(db.Model):
    __tablename__ = "jornadas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80), unique=True)
    entrada: Mapped[time] = mapped_column(Time, default=time(8, 0))
    saida_almoco: Mapped[time] = mapped_column(Time, default=time(12, 0))
    volta_almoco: Mapped[time] = mapped_column(Time, default=time(13, 0))
    saida: Mapped[time] = mapped_column(Time, default=time(17, 40))
    intervalo_min_minutos: Mapped[int] = mapped_column(Integer, default=60)
    dias_semana: Mapped[str] = mapped_column(String(20), default="1,2,3,4,5")
    tolerancia_marcacao_min: Mapped[int] = mapped_column(Integer, default=5)
    tolerancia_dia_min: Mapped[int] = mapped_column(Integer, default=10)
