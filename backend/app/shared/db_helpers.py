"""Helpers compartilhados para consultas seguras e categorias padrão no SQLAlchemy."""

from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.modules.categories.models import Category


def get_or_404[ModelT](db: Session, model: type[ModelT], entity_id: int, detail: str) -> ModelT:
    """Busca entidade por chave primária ou levanta NotFoundError padronizado."""
    instance = db.get(model, entity_id)
    if instance is None:
        raise NotFoundError(detail)
    return instance


def ensure_system_category(
    db: Session,
    *,
    name: str,
    kind: Literal["income", "expense"],
    color: str,
) -> Category:
    """Obtém ou cria uma categoria padrão para fluxos automáticos do sistema."""
    existing = db.scalars(
        select(Category).where(
            Category.kind == kind,
            Category.name.ilike(name),
            Category.parent_id.is_(None),
        )
    ).first()
    if existing is not None:
        if existing.is_archived:
            existing.is_archived = False
            db.flush()
        return existing

    category = Category(name=name, kind=kind, color=color, is_archived=False)
    db.add(category)
    db.flush()
    return category
