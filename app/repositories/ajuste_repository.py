from datetime import date, datetime

from sqlalchemy import select

from app.entities import Ajuste
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class AjusteRepository(BaseRepository):
    @staticmethod
    def ajustes_do_dia(funcionario_id: int, dia: date) -> list[Ajuste]:
        consulta = (
            select(Ajuste)
            .where(Ajuste.funcionario_id == funcionario_id, Ajuste.data_referencia == dia)
            .order_by(Ajuste.criado_em, Ajuste.id)
        )
        return list(db.session.scalars(consulta))

    @staticmethod
    def ajustes_do_periodo(
        inicio: date, fim: date, funcionario_id: int | None = None
    ) -> list[Ajuste]:
        consulta = select(Ajuste).where(Ajuste.data_referencia.between(inicio, fim))
        if funcionario_id is not None:
            consulta = consulta.where(Ajuste.funcionario_id == funcionario_id)
        return list(db.session.scalars(consulta.order_by(Ajuste.criado_em, Ajuste.id)))

    @staticmethod
    def ajustes_desde(funcionario_id: int, desde: datetime) -> list[Ajuste]:
        """Ajustes recentes, para avisar o funcionário na home."""
        consulta = (
            select(Ajuste)
            .where(Ajuste.funcionario_id == funcionario_id, Ajuste.criado_em >= desde)
            .order_by(Ajuste.criado_em.desc())
        )
        return list(db.session.scalars(consulta))
