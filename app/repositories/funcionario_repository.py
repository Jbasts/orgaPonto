from sqlalchemy import func, select

from app.entities import Funcionario
from app.entities.enums import Perfil
from app.extensions import db
from app.repositories.base_repository import BaseRepository


class FuncionarioRepository(BaseRepository):
    @staticmethod
    def buscar_por_id(funcionario_id: int) -> Funcionario | None:
        return db.session.get(Funcionario, funcionario_id)

    @staticmethod
    def buscar_por_cpf(cpf: str) -> Funcionario | None:
        return db.session.scalar(select(Funcionario).where(Funcionario.cpf == cpf))

    @staticmethod
    def buscar_por_email(email: str) -> Funcionario | None:
        return db.session.scalar(
            select(Funcionario).where(func.lower(Funcionario.email) == email.lower())
        )

    @staticmethod
    def listar(
        apenas_ativos: bool = True, setor: str | None = None, perfil: Perfil | None = None
    ) -> list[Funcionario]:
        consulta = select(Funcionario).order_by(Funcionario.nome)
        if apenas_ativos:
            consulta = consulta.where(Funcionario.ativo.is_(True))
        if setor:
            consulta = consulta.where(Funcionario.setor == setor)
        if perfil:
            consulta = consulta.where(Funcionario.perfil == perfil)
        return list(db.session.scalars(consulta))

    @staticmethod
    def listar_setores() -> list[str]:
        consulta = (
            select(Funcionario.setor).where(Funcionario.setor.is_not(None))
            .distinct().order_by(Funcionario.setor)
        )
        return list(db.session.scalars(consulta))
