"""Rotas HTTP para cartões de crédito, compras parceladas, ciclos e quitação de faturas."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.cards.schemas import (
    CardEntryCreate,
    CardEntryRead,
    CardEntryUpdate,
    CardStatementsOverviewRead,
    CreditCardCreate,
    CreditCardRead,
    CreditCardUpdate,
    DeleteEntryScope,
    OwnershipType,
    PayCardStatementRequest,
)
from app.modules.cards.service import CardService

router = APIRouter(prefix="/cards", tags=["cards"])


def get_card_service(db: Annotated[Session, Depends(get_db)]) -> CardService:
    """Instancia CardService com sessão da requisição."""
    return CardService(db)


CardServiceDep = Annotated[CardService, Depends(get_card_service)]


@router.get("", response_model=list[CreditCardRead])
def list_cards(
    service: CardServiceDep,
    include_archived: Annotated[bool, Query()] = False,
    ownership_type: Annotated[OwnershipType | None, Query()] = None,
) -> list[CreditCardRead]:
    """Lista cartões de crédito com uso de limite e fatura atual."""
    return service.list_cards(include_archived=include_archived, ownership_type=ownership_type)


@router.post("", response_model=CreditCardRead, status_code=status.HTTP_201_CREATED)
def create_card(payload: CreditCardCreate, service: CardServiceDep) -> CreditCardRead:
    """Cadastra um novo cartão de crédito com dia de fechamento, vencimento e cor."""
    return service.create_card(payload)


@router.patch("/{card_id}", response_model=CreditCardRead)
def update_card(
    card_id: int, payload: CreditCardUpdate, service: CardServiceDep
) -> CreditCardRead:
    """Atualiza configurações ou status de arquivamento de um cartão."""
    return service.update_card(card_id, payload)


@router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_card(card_id: int, service: CardServiceDep) -> Response:
    """Remove um cartão sem histórico de compras ou faturas pagas."""
    service.delete_card(card_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{card_id}/statements", response_model=CardStatementsOverviewRead)
def get_card_statements(
    card_id: int,
    service: CardServiceDep,
    selected_month: Annotated[str | None, Query(pattern=r"^\d{4}-\d{2}$")] = None,
    months_past: Annotated[int, Query(ge=0, le=12)] = 2,
    months_future: Annotated[int, Query(ge=1, le=24)] = 10,
) -> CardStatementsOverviewRead:
    """Retorna timeline estilo Nubank e lançamentos da fatura selecionada."""
    return service.get_statements_overview(
        card_id,
        selected_month=selected_month,
        months_past=months_past,
        months_future=months_future,
    )


@router.post(
    "/{card_id}/entries",
    response_model=list[CardEntryRead],
    status_code=status.HTTP_201_CREATED,
)
def create_card_entry(
    card_id: int, payload: CardEntryCreate, service: CardServiceDep
) -> list[CardEntryRead]:
    """Lança compra à vista ou parcelada em Nx no cartão."""
    return service.create_entry(card_id, payload)


@router.patch("/entries/{entry_id}", response_model=CardEntryRead)
def update_card_entry(
    entry_id: int, payload: CardEntryUpdate, service: CardServiceDep
) -> CardEntryRead:
    """Ajusta descrição, categoria, valor ou competência de um item em aberto."""
    return service.update_entry(entry_id, payload)


@router.delete("/entries/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_card_entry(
    entry_id: int,
    service: CardServiceDep,
    scope: Annotated[DeleteEntryScope, Query()] = "single",
) -> Response:
    """Remove uma parcela isolada ou todo o parcelamento vinculado."""
    service.delete_entry(entry_id, scope=scope)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{card_id}/statements/{statement_month}/pay",
    response_model=CardStatementsOverviewRead,
)
def pay_card_statement(
    card_id: int,
    statement_month: str,
    payload: PayCardStatementRequest,
    service: CardServiceDep,
) -> CardStatementsOverviewRead:
    """Registra pagamento de fatura gerando despesa única na conta escolhida."""
    return service.pay_statement(card_id, statement_month, payload)


@router.delete(
    "/{card_id}/statements/{statement_month}/pay",
    response_model=CardStatementsOverviewRead,
)
def unpay_card_statement(
    card_id: int,
    statement_month: str,
    service: CardServiceDep,
) -> CardStatementsOverviewRead:
    """Estorna quitação da fatura e exclui a transação bancária vinculada."""
    return service.unpay_statement(card_id, statement_month)
