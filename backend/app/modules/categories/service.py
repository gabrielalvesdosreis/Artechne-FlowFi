"""Serviço de negócio para categorias e subcategorias (máximo 2 níveis)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ValidationError
from app.modules.categories.models import Category
from app.modules.categories.schemas import (
    CategoryCreate,
    CategoryKind,
    CategoryRead,
    CategoryUpdate,
)
from app.modules.transactions.models import Transaction
from app.shared.db_helpers import get_or_404


class CategoryService:
    """Gerencia categorias de receita/despesa e integridade da hierarquia pai/filho."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _validate_parent(
        self,
        parent_id: int | None,
        kind: str,
        *,
        self_id: int | None = None,
    ) -> Category | None:
        """Valida categoria pai: existência, mesmo tipo e profundidade máxima de 2 níveis."""
        if parent_id is None:
            return None
        if self_id is not None and parent_id == self_id:
            raise ValidationError("Uma categoria não pode ser subcategoria de si mesma.")

        parent = get_or_404(self.db, Category, parent_id, "Categoria pai não encontrada.")
        if parent.kind != kind:
            raise ValidationError(
                "A subcategoria deve ter o mesmo tipo (receita/despesa) da categoria pai."
            )
        if parent.parent_id is not None:
            raise ValidationError(
                "Hierarquia limitada a 2 níveis: escolha uma categoria principal como pai."
            )
        return parent

    @staticmethod
    def _to_read(category: Category, parent_name: str | None) -> CategoryRead:
        return CategoryRead(
            id=category.id,
            parent_id=category.parent_id,
            parent_name=parent_name,
            name=category.name,
            kind=category.kind,  # type: ignore[arg-type]
            color=category.color,
            icon=category.icon,
            is_archived=category.is_archived,
            created_at=category.created_at,
            updated_at=category.updated_at,
        )

    def list_categories(
        self,
        *,
        kind: CategoryKind | None = None,
        include_archived: bool = False,
    ) -> list[CategoryRead]:
        """Lista categorias e subcategorias com nome da categoria pai em batch."""
        stmt = select(Category).order_by(
            Category.kind.asc(),
            Category.parent_id.asc().nulls_first(),
            Category.name.asc(),
        )
        if kind is not None:
            stmt = stmt.where(Category.kind == kind)
        if not include_archived:
            stmt = stmt.where(Category.is_archived.is_(False))

        categories = list(self.db.scalars(stmt).all())
        parent_ids = {cat.parent_id for cat in categories if cat.parent_id is not None}
        parent_names: dict[int, str] = {}
        if parent_ids:
            rows = self.db.execute(
                select(Category.id, Category.name).where(Category.id.in_(parent_ids))
            ).all()
            parent_names = {int(row[0]): str(row[1]) for row in rows}

        return [
            self._to_read(cat, parent_names.get(cat.parent_id) if cat.parent_id else None)
            for cat in categories
        ]

    def get_category(self, category_id: int) -> CategoryRead:
        """Retorna uma categoria pelo ID."""
        category = get_or_404(self.db, Category, category_id, "Categoria não encontrada.")
        parent_name = None
        if category.parent_id is not None:
            parent = self.db.get(Category, category.parent_id)
            parent_name = parent.name if parent else None
        return self._to_read(category, parent_name)

    def create_category(self, payload: CategoryCreate) -> CategoryRead:
        """Cria categoria ou subcategoria validando hierarquia."""
        parent = self._validate_parent(payload.parent_id, payload.kind)
        category = Category(
            name=payload.name,
            kind=payload.kind,
            parent_id=payload.parent_id,
            color=payload.color,
            icon=payload.icon.strip() if payload.icon else None,
        )
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        return self._to_read(category, parent.name if parent else None)

    def update_category(self, category_id: int, payload: CategoryUpdate) -> CategoryRead:
        """Atualiza campos da categoria preservando regras de hierarquia."""
        category = get_or_404(self.db, Category, category_id, "Categoria não encontrada.")
        updates = payload.model_dump(exclude_unset=True)

        if "parent_id" in updates:
            new_parent_id = updates["parent_id"]
            if new_parent_id is not None:
                has_children = self.db.scalar(
                    select(Category.id).where(Category.parent_id == category_id).limit(1)
                )
                if has_children is not None:
                    raise ValidationError(
                        "Uma categoria que possui subcategorias não pode virar subcategoria."
                    )
            self._validate_parent(new_parent_id, category.kind, self_id=category_id)

        if "icon" in updates and updates["icon"] is not None:
            updates["icon"] = updates["icon"].strip() or None

        for field, value in updates.items():
            setattr(category, field, value)

        self.db.commit()
        self.db.refresh(category)
        return self.get_category(category.id)

    def delete_category(self, category_id: int) -> None:
        """Exclui categoria apenas se não possuir subcategorias nem lançamentos."""
        category = get_or_404(self.db, Category, category_id, "Categoria não encontrada.")
        has_children = self.db.scalar(
            select(Category.id).where(Category.parent_id == category_id).limit(1)
        )
        if has_children is not None:
            raise ConflictError(
                "Esta categoria possui subcategorias vinculadas. Arquive-a em vez de excluir.",
                code="category_has_children",
            )
        has_tx = self.db.scalar(
            select(Transaction.id).where(Transaction.category_id == category_id).limit(1)
        )
        if has_tx is not None:
            raise ConflictError(
                "Esta categoria possui lançamentos vinculados. Arquive-a em vez de excluir.",
                code="category_in_use",
            )
        self.db.delete(category)
        self.db.commit()
