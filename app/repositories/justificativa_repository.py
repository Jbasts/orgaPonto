from datetime import date

from sqlalchemy import func, select

from app.entities import Justificativa
from app.entities.enums import StatusJustificativa
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class JustificativaRepository(BaseRepository):
    @staticmethod
    def buscar_por_id(justificativa_id: int) -> Justificativa | None:
        return db.session.get(Justificativa, justificativa_id)

    @staticmethod
    def listar_por_status(status: StatusJustificativa) -> list[Justificativa]:
        consulta = (
            select(Justificativa).where(Justificativa.status == status)
            .order_by(Justificativa.criado_em.desc())
        )
        return list(db.session.scalars(consulta))

    @staticmethod
    def listar_pendentes() -> list[Justificativa]:
        return JustificativaRepository.listar_por_status(StatusJustificativa.PENDENTE)

    @staticmethod
    def contar_pendentes() -> int:
        consulta = select(func.count(Justificativa.id)).where(
            Justificativa.status == StatusJustificativa.PENDENTE
        )
        return db.session.scalar(consulta) or 0

    @staticmethod
    def listar_do_funcionario(funcionario_id: int) -> list[Justificativa]:
        consulta = (
            select(Justificativa).where(Justificativa.funcionario_id == funcionario_id)
            .order_by(Justificativa.criado_em.desc())
        )
        return list(db.session.scalars(consulta))

    @staticmethod
    def existe_pendente(funcionario_id: int, dia: date, tipo_marcacao: object | None) -> bool:
        consulta = select(Justificativa.id).where(
            Justificativa.funcionario_id == funcionario_id,
            Justificativa.data_referencia == dia,
            Justificativa.status == StatusJustificativa.PENDENTE,
        )
        if tipo_marcacao is None:
            consulta = consulta.where(Justificativa.tipo_marcacao.is_(None))
        else:
            consulta = consulta.where(Justificativa.tipo_marcacao == tipo_marcacao)
        return db.session.scalar(consulta.limit(1)) is not None

    @staticmethod
    def listar_do_periodo(inicio: date, fim: date) -> list[Justificativa]:
        consulta = (
            select(Justificativa).where(Justificativa.data_referencia.between(inicio, fim))
            .order_by(Justificativa.data_referencia, Justificativa.id)
        )
        return list(db.session.scalars(consulta))

    @staticmethod
    def listar_do_funcionario_periodo(funcionario_id: int, inicio: date, fim: date) -> list[Justificativa]:
        consulta = (
            select(Justificativa).where(
                Justificativa.funcionario_id == funcionario_id,
                Justificativa.data_referencia.between(inicio, fim),
            ).order_by(Justificativa.criado_em)
        )
        return list(db.session.scalars(consulta))
