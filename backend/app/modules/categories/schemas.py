"""Esquemas Pydantic do módulo de categorias e subcategorias."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.shared.schemas import HexColor, NonEmptyStr

CategoryKind = Literal["income", "expense"]


class CategoryCreate(BaseModel):
    """Payload de criação de categoria ou subcategoria."""

    name: NonEmptyStr = Field(max_length=120)
    kind: CategoryKind
    parent_id: int | None = None
    color: HexColor = "#64748B"
    icon: str | None = Field(default=None, max_length=50)


class CategoryUpdate(BaseModel):
    """Payload parcial de atualização de categoria."""

    name: NonEmptyStr | None = Field(default=None, max_length=120)
    parent_id: int | None = None
    color: HexColor | None = None
    icon: str | None = Field(default=None, max_length=50)
    is_archived: bool | None = None


class CategoryRead(BaseModel):
    """Representação de categoria com metadados da categoria pai quando houver."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    parent_id: int | None
    parent_name: str | None = None
    name: str
    kind: CategoryKind
    color: str
    icon: str | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
