from sqlalchemy import select

from app.entities import Local
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class LocalRepository(BaseRepository):
    @staticmethod
    def buscar_por_id(local_id: int) -> Local | None:
        return db.session.get(Local, local_id)

    @staticmethod
    def buscar_por_nome(nome: str) -> Local | None:
        return db.session.scalar(select(Local).where(Local.nome == nome))

    @staticmethod
    def listar(apenas_ativos: bool = False) -> list[Local]:
        consulta = select(Local).order_by(Local.nome)
        if apenas_ativos:
            consulta = consulta.where(Local.ativo.is_(True))
        return list(db.session.scalars(consulta))
