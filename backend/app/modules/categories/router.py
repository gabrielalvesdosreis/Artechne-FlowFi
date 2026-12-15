"""Rotas HTTP para gestão de categorias e subcategorias."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.categories.schemas import (
    CategoryCreate,
    CategoryKind,
    CategoryRead,
    CategoryUpdate,
)
from app.modules.categories.service import CategoryService

router = APIRouter(prefix="/categories", tags=["categories"])


def get_category_service(db: Annotated[Session, Depends(get_db)]) -> CategoryService:
    """Instancia CategoryService com sessão da requisição."""
    return CategoryService(db)


CategoryServiceDep = Annotated[CategoryService, Depends(get_category_service)]


@router.get("", response_model=list[CategoryRead])
def list_categories(
    service: CategoryServiceDep,
    kind: Annotated[CategoryKind | None, Query()] = None,
    include_archived: Annotated[bool, Query()] = False,
) -> list[CategoryRead]:
    """Lista categorias e subcategorias financeiras."""
    return service.list_categories(kind=kind, include_archived=include_archived)


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, service: CategoryServiceDep) -> CategoryRead:
    """Cadastra uma nova categoria ou subcategoria."""
    return service.create_category(payload)


@router.get("/{category_id}", response_model=CategoryRead)
def get_category(category_id: int, service: CategoryServiceDep) -> CategoryRead:
    """Obtém uma categoria pelo ID."""
    return service.get_category(category_id)


@router.patch("/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    service: CategoryServiceDep,
) -> CategoryRead:
    """Atualiza dados ou arquivamento da categoria."""
    return service.update_category(category_id, payload)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, service: CategoryServiceDep) -> Response:
    """Exclui uma categoria sem vínculos."""
    service.delete_category(category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
