from sqlalchemy import select

from app.entities import Jornada
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class JornadaRepository(BaseRepository):
    @staticmethod
    def buscar_por_id(jornada_id: int) -> Jornada | None:
        return db.session.get(Jornada, jornada_id)

    @staticmethod
    def buscar_por_nome(nome: str) -> Jornada | None:
        return db.session.scalar(select(Jornada).where(Jornada.nome == nome))

    @staticmethod
    def listar() -> list[Jornada]:
        return list(db.session.scalars(select(Jornada).order_by(Jornada.nome)))
