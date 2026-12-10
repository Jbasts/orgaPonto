from datetime import date

from sqlalchemy import func, select

from app.entities import Marcacao
from app.entities.enums import TipoMarcacao
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class MarcacaoRepository(BaseRepository):
    """Somente leitura e inclusão: marcação original nunca é alterada nem apagada."""

    @staticmethod
    def marcacoes_do_dia(funcionario_id: int, dia: date) -> list[Marcacao]:
        consulta = (
            select(Marcacao)
            .where(Marcacao.funcionario_id == funcionario_id, Marcacao.data_referencia == dia)
            .order_by(Marcacao.registrado_em)
        )
        return list(db.session.scalars(consulta))

    @staticmethod
    def marcacoes_do_periodo(
        inicio: date, fim: date, funcionario_id: int | None = None
    ) -> list[Marcacao]:
        consulta = select(Marcacao).where(Marcacao.data_referencia.between(inicio, fim))
        if funcionario_id is not None:
            consulta = consulta.where(Marcacao.funcionario_id == funcionario_id)
        consulta = consulta.order_by(Marcacao.funcionario_id, Marcacao.registrado_em)
        return list(db.session.scalars(consulta))

    @staticmethod
    def ultima_marcacao_do_dia(funcionario_id: int, dia: date) -> Marcacao | None:
        consulta = (
            select(Marcacao)
            .where(Marcacao.funcionario_id == funcionario_id, Marcacao.data_referencia == dia)
            .order_by(Marcacao.registrado_em.desc())
            .limit(1)
        )
        return db.session.scalar(consulta)

    @staticmethod
    def ultima_marcacao(funcionario_id: int) -> Marcacao | None:
        """Última marcação do funcionário (elo anterior da cadeia de hash)."""
        consulta = (
            select(Marcacao)
            .where(Marcacao.funcionario_id == funcionario_id)
            .order_by(Marcacao.registrado_em.desc(), Marcacao.id.desc())
            .limit(1)
        )
        return db.session.scalar(consulta)

    @staticmethod
    def primeira_data(funcionario_id: int) -> date | None:
        """Dia da primeira marcação (início do banco de horas)."""
        consulta = select(func.min(Marcacao.data_referencia)).where(
            Marcacao.funcionario_id == funcionario_id
        )
        return db.session.scalar(consulta)

    @staticmethod
    def existe_no_periodo(inicio: date, fim: date) -> bool:
        """Há alguma marcação (de qualquer funcionário) no período?"""
        consulta = select(Marcacao.id).where(Marcacao.data_referencia.between(inicio, fim)).limit(1)
        return db.session.scalar(consulta) is not None

    @staticmethod
    def existe(funcionario_id: int, dia: date, tipo: TipoMarcacao) -> bool:
        consulta = select(Marcacao.id).where(
            Marcacao.funcionario_id == funcionario_id,
            Marcacao.data_referencia == dia,
            Marcacao.tipo == tipo,
        )
        return db.session.scalar(consulta) is not None
