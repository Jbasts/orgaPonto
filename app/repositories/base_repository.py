from typing import Any

from app.extensions import db


class BaseRepository:
    @staticmethod
    def adicionar(obj: Any) -> Any:
        db.session.add(obj)
        db.session.flush()
        return obj

    @staticmethod
    def confirmar() -> None:
        db.session.commit()

    @staticmethod
    def desfazer() -> None:
        db.session.rollback()
