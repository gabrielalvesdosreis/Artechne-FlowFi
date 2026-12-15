"""Rotas HTTP para lançamentos financeiros e transferências."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.transactions.schemas import (
    TransactionCreate,
    TransactionFilters,
    TransactionRead,
    TransactionStatus,
    TransactionType,
    TransactionUpdate,
    TransferCreate,
    TransferRead,
    TransferUpdate,
)
from app.modules.transactions.service import TransactionService
from app.shared.schemas import PaginatedResponse

router = APIRouter(prefix="/transactions", tags=["transactions"])


def get_transaction_service(db: Annotated[Session, Depends(get_db)]) -> TransactionService:
    """Instancia TransactionService com sessão da requisição."""
    return TransactionService(db)


TransactionServiceDep = Annotated[TransactionService, Depends(get_transaction_service)]


@router.get("", response_model=PaginatedResponse[TransactionRead])
def list_transactions(
    service: TransactionServiceDep,
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
    account_id: Annotated[int | None, Query()] = None,
    category_id: Annotated[int | None, Query()] = None,
    type: Annotated[TransactionType | None, Query()] = None,
    tx_status: Annotated[TransactionStatus | None, Query(alias="status")] = None,
    search: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PaginatedResponse[TransactionRead]:
    """Lista lançamentos financeiros com filtros e paginação."""
    filters = TransactionFilters(
        date_from=date_from,
        date_to=date_to,
        account_id=account_id,
        category_id=category_id,
        type=type,
        status=tx_status,
        search=search,
        limit=limit,
        offset=offset,
    )
    return service.list_transactions(filters)


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    service: TransactionServiceDep,
) -> TransactionRead:
    """Cria lançamento de receita ou despesa."""
    return service.create_transaction(payload)


@router.post("/transfers", response_model=TransferRead, status_code=status.HTTP_201_CREATED)
def create_transfer(payload: TransferCreate, service: TransactionServiceDep) -> TransferRead:
    """Registra transferência atômica entre duas contas."""
    return service.create_transfer(payload)


@router.patch("/transfers/{transfer_group_id}", response_model=TransferRead)
def update_transfer(
    transfer_group_id: str,
    payload: TransferUpdate,
    service: TransactionServiceDep,
) -> TransferRead:
    """Atualiza transferência mantendo sincronia entre saída e entrada."""
    return service.update_transfer(transfer_group_id, payload)


@router.delete("/transfers/{transfer_group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transfer(transfer_group_id: str, service: TransactionServiceDep) -> Response:
    """Remove ambas as pernas de uma transferência."""
    service.delete_transfer(transfer_group_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{transaction_id}", response_model=TransactionRead)
def get_transaction(transaction_id: int, service: TransactionServiceDep) -> TransactionRead:
    """Retorna detalhes de um lançamento."""
    return service.get_transaction(transaction_id)


@router.patch("/{transaction_id}", response_model=TransactionRead)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    service: TransactionServiceDep,
) -> TransactionRead:
    """Atualiza um lançamento (sincronizando o par em caso de transferência)."""
    return service.update_transaction(transaction_id, payload)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(transaction_id: int, service: TransactionServiceDep) -> Response:
    """Exclui um lançamento (ou ambas as pernas se for transferência)."""
    service.delete_transaction(transaction_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
