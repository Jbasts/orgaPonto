from datetime import datetime

from sqlalchemy import Select, func, select

from app.entities import AuditLog
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class AuditLogRepository(BaseRepository):
    @staticmethod
    def _filtrar(
        consulta: Select, inicio: datetime | None, fim: datetime | None,
        funcionario_id: int | None, eventos: list[str] | None,
    ) -> Select:
        if inicio:
            consulta = consulta.where(AuditLog.criado_em >= inicio)
        if fim:
            consulta = consulta.where(AuditLog.criado_em < fim)
        if funcionario_id is not None:
            consulta = consulta.where(AuditLog.funcionario_id == funcionario_id)
        if eventos:
            consulta = consulta.where(AuditLog.evento.in_(eventos))
        return consulta

    @staticmethod
    def listar(
        inicio: datetime | None = None, fim: datetime | None = None,
        funcionario_id: int | None = None, eventos: list[str] | None = None,
        pagina: int = 1, por_pagina: int = 50,
    ) -> tuple[list[AuditLog], int]:
        """Página de registros (mais recentes primeiro) e o total filtrado."""
        filtro = (inicio, fim, funcionario_id, eventos)
        total = db.session.scalar(
            AuditLogRepository._filtrar(select(func.count(AuditLog.id)), *filtro)
        ) or 0
        consulta = (
            AuditLogRepository._filtrar(select(AuditLog), *filtro)
            .order_by(AuditLog.criado_em.desc(), AuditLog.id.desc())
            .offset((pagina - 1) * por_pagina).limit(por_pagina)
        )
        return list(db.session.scalars(consulta)), total

    @staticmethod
    def contar_por_evento(inicio: datetime, fim: datetime) -> dict[str, int]:
        consulta = (
            select(AuditLog.evento, func.count(AuditLog.id))
            .where(AuditLog.criado_em >= inicio, AuditLog.criado_em < fim)
            .group_by(AuditLog.evento)
        )
        return {evento: qtd for evento, qtd in db.session.execute(consulta)}
