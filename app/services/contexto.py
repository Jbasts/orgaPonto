"""Dados da requisição que os services precisam (montados pelo controller)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Contexto:
    ip: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class Coordenadas:
    latitude: float
    longitude: float
    precisao: float
