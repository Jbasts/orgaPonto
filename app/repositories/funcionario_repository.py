from sqlalchemy import func, select

from app.entities import Funcionario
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
