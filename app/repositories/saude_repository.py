"""Acesso ao banco para checagem de saúde."""
from sqlalchemy import text

from app.extensions import db


class SaudeRepository:
    @staticmethod
    def ping() -> bool:
        return db.session.execute(text("SELECT 1")).scalar() == 1
