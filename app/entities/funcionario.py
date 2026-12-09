from datetime import date, datetime

from flask_login import UserMixin
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.entities.enums import Perfil
from app.entities.tipos import coluna_criado_em, coluna_enum
from app.extensions import db


class Funcionario(UserMixin, db.Model):
    __tablename__ = "funcionarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(150))  # nome completo
    cpf: Mapped[str] = mapped_column(String(11), unique=True, index=True)  # só dígitos
    data_nascimento: Mapped[date] = mapped_column(Date)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    email_confirmado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    setor: Mapped[str | None] = mapped_column(String(80))
    foto_caminho: Mapped[str | None] = mapped_column(String(255))  # opcional, fora de static/

    # Endereço (opcional)
    cep: Mapped[str | None] = mapped_column(String(8))
    logradouro: Mapped[str | None] = mapped_column(String(150))
    numero: Mapped[str | None] = mapped_column(String(20))
    complemento: Mapped[str | None] = mapped_column(String(80))
    bairro: Mapped[str | None] = mapped_column(String(80))
    cidade: Mapped[str | None] = mapped_column(String(80))
    uf: Mapped[str | None] = mapped_column(String(2))

    senha_hash: Mapped[str] = mapped_column(String(255))
    perfil: Mapped[Perfil] = mapped_column(
        coluna_enum(Perfil, "perfil"), default=Perfil.FUNCIONARIO
    )
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    jornada_id: Mapped[int | None] = mapped_column(ForeignKey("jornadas.id"))
    local_id: Mapped[int | None] = mapped_column(ForeignKey("locais.id"))
    trocar_senha: Mapped[bool] = mapped_column(Boolean, default=True)
    tentativas_login: Mapped[int] = mapped_column(Integer, default=0)
    bloqueado_ate: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    aceite_lgpd_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    criado_em: Mapped[datetime] = coluna_criado_em()

    @property
    def is_active(self) -> bool:  # Flask-Login
        return self.ativo

    @property
    def is_admin(self) -> bool:
        return self.perfil == Perfil.ADMIN
