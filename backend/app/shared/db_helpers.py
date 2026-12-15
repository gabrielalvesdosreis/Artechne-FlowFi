"""Helpers compartilhados para consultas seguras no SQLAlchemy."""

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError


def get_or_404[ModelT](db: Session, model: type[ModelT], entity_id: int, detail: str) -> ModelT:
    """Busca entidade por chave primária ou levanta NotFoundError padronizado."""
    instance = db.get(model, entity_id)
    if instance is None:
        raise NotFoundError(detail)
    return instance
