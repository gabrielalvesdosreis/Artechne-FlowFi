"""Rotas HTTP para gestão de contas financeiras."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.accounts.schemas import (
    AccountCreate,
    AccountRead,
    AccountUpdate,
    OwnershipType,
)
from app.modules.accounts.service import AccountService

router = APIRouter(prefix="/accounts", tags=["accounts"])


def get_account_service(db: Annotated[Session, Depends(get_db)]) -> AccountService:
    """Instancia AccountService com sessão de banco da requisição."""
    return AccountService(db)


AccountServiceDep = Annotated[AccountService, Depends(get_account_service)]


@router.get("", response_model=list[AccountRead])
def list_accounts(
    service: AccountServiceDep,
    include_archived: Annotated[bool, Query()] = False,
    ownership_type: Annotated[OwnershipType | None, Query()] = None,
) -> list[AccountRead]:
    """Lista contas financeiras com saldo atual e projetado."""
    return service.list_accounts(
        include_archived=include_archived,
        ownership_type=ownership_type,
    )


@router.post("", response_model=AccountRead, status_code=status.HTTP_201_CREATED)
def create_account(payload: AccountCreate, service: AccountServiceDep) -> AccountRead:
    """Cadastra uma nova conta financeira."""
    return service.create_account(payload)


@router.get("/{account_id}", response_model=AccountRead)
def get_account(account_id: int, service: AccountServiceDep) -> AccountRead:
    """Obtém uma conta específica pelo ID."""
    return service.get_account(account_id)


@router.patch("/{account_id}", response_model=AccountRead)
def update_account(
    account_id: int,
    payload: AccountUpdate,
    service: AccountServiceDep,
) -> AccountRead:
    """Atualiza dados ou status de arquivamento da conta."""
    return service.update_account(account_id, payload)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(account_id: int, service: AccountServiceDep) -> Response:
    """Remove uma conta sem histórico de lançamentos."""
    service.delete_account(account_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
