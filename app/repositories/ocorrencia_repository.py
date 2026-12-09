from datetime import date

from sqlalchemy import or_, select

from app.entities import Ocorrencia
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class OcorrenciaRepository(BaseRepository):
    @staticmethod
    def buscar_por_id(ocorrencia_id: int) -> Ocorrencia | None:
        return db.session.get(Ocorrencia, ocorrencia_id)

    @staticmethod
    def do_periodo(inicio: date, fim: date, funcionario_id: int | None = None) -> list[Ocorrencia]:
        """Ocorrências que tocam o período. Com funcionário, inclui as gerais (feriados)."""
        consulta = select(Ocorrencia).where(
            Ocorrencia.data_inicio <= fim, Ocorrencia.data_fim >= inicio
        )
        if funcionario_id is not None:
            consulta = consulta.where(
                or_(Ocorrencia.funcionario_id == funcionario_id, Ocorrencia.funcionario_id.is_(None))
            )
        return list(db.session.scalars(consulta.order_by(Ocorrencia.data_inicio)))

    @staticmethod
    def remover(ocorrencia: Ocorrencia) -> None:
        db.session.delete(ocorrencia)
        db.session.flush()
