"""Tipos de coluna reutilizados pelas entidades."""
import enum

from sqlalchemy import DateTime, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import mapped_column


def coluna_enum(tipo: type[enum.Enum], nome: str):
    """Enum guardado como VARCHAR + CHECK (mais fácil de migrar que enum nativo)."""
    return Enum(
        tipo,
        name=nome,
        native_enum=False,
        create_constraint=True,
        length=30,
        values_callable=lambda e: [m.value for m in e],
    )


def coluna_criado_em():
    """timestamptz preenchido pelo servidor do banco."""
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
