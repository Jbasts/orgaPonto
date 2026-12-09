from sqlalchemy import select

from app.entities import Local
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class LocalRepository(BaseRepository):
    @staticmethod
    def buscar_por_nome(nome: str) -> Local | None:
        return db.session.scalar(select(Local).where(Local.nome == nome))
