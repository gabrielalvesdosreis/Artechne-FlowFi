"""Esquemas Pydantic do módulo de transações e transferências."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.shared.schemas import NonEmptyStr

TransactionType = Literal["income", "expense", "transfer"]
EntryType = Literal["income", "expense"]
TransactionDirection = Literal["in", "out"]
TransactionStatus = Literal["settled", "pending"]


class TransactionCreate(BaseModel):
    """Payload para lançamento de receita ou despesa."""

    account_id: int
    category_id: int | None = None
    type: EntryType
    amount_cents: int = Field(gt=0)
    occurred_on: date
    description: NonEmptyStr = Field(max_length=255)
    notes: str | None = Field(default=None, max_length=2000)
    status: TransactionStatus = "settled"


class TransactionUpdate(BaseModel):
    """Payload parcial de atualização de lançamento."""

    account_id: int | None = None
    category_id: int | None = None
    type: EntryType | None = None
    amount_cents: int | None = Field(default=None, gt=0)
    occurred_on: date | None = None
    description: NonEmptyStr | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)
    status: TransactionStatus | None = None


class TransferCreate(BaseModel):
    """Payload de transferência atômica entre duas contas."""

    source_account_id: int
    destination_account_id: int
    amount_cents: int = Field(gt=0)
    occurred_on: date
    description: NonEmptyStr = Field(default="Transferência entre contas", max_length=255)
    notes: str | None = Field(default=None, max_length=2000)
    status: TransactionStatus = "settled"


class TransferUpdate(BaseModel):
    """Payload parcial para ajustar uma transferência preservando consistência do par."""

    source_account_id: int | None = None
    destination_account_id: int | None = None
    amount_cents: int | None = Field(default=None, gt=0)
    occurred_on: date | None = None
    description: NonEmptyStr | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)
    status: TransactionStatus | None = None


class TransactionFilters(BaseModel):
    """Filtros reutilizáveis de listagem de transações."""

    date_from: date | None = None
    date_to: date | None = None
    account_id: int | None = None
    category_id: int | None = None
    type: TransactionType | None = None
    status: TransactionStatus | None = None
    search: str | None = None
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


class TransactionRead(BaseModel):
    """Representação enriquecida de lançamento para listagens e detalhes."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    account_id: int
    account_name: str
    category_id: int | None
    category_name: str | None = None
    category_color: str | None = None
    type: TransactionType
    direction: TransactionDirection
    amount_cents: int
    occurred_on: date
    description: str
    notes: str | None
    status: TransactionStatus
    transfer_group_id: str | None
    counterpart_account_id: int | None = None
    counterpart_account_name: str | None = None
    created_at: datetime
    updated_at: datetime


class TransferRead(BaseModel):
    """Par saída/entrada criado por uma transferência entre contas."""

    transfer_group_id: str
    outgoing: TransactionRead
    incoming: TransactionRead
