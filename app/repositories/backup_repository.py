from sqlalchemy import select

from app.entities import Backup
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class BackupRepository(BaseRepository):
    @staticmethod
    def buscar_por_semana(semana_iso: str) -> Backup | None:
        consulta = (
            select(Backup).where(Backup.semana_iso == semana_iso)
            .order_by(Backup.gerado_em.desc()).limit(1)
        )
        return db.session.scalar(consulta)

    @staticmethod
    def listar_recentes(limite: int = 20) -> list[Backup]:
        consulta = select(Backup).order_by(Backup.gerado_em.desc()).limit(limite)
        return list(db.session.scalars(consulta))
