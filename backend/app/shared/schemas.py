"""Esquemas Pydantic reutilizáveis (cores, strings limpas, paginação)."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field


def _strip_non_empty(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("O campo não pode ser vazio.")
    return stripped


NonEmptyStr = Annotated[str, AfterValidator(_strip_non_empty)]
HexColor = Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")]


class PaginatedResponse[T](BaseModel):
    """Envelope padrão de listagens paginadas."""

    items: list[T]
    total: int
    limit: int
    offset: int
