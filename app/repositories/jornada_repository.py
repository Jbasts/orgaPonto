from sqlalchemy import select

from app.entities import Jornada
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class JornadaRepository(BaseRepository):
    @staticmethod
    def buscar_por_nome(nome: str) -> Jornada | None:
        return db.session.scalar(select(Jornada).where(Jornada.nome == nome))
