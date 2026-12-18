"""Esquemas Pydantic do módulo de contas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.shared.schemas import HexColor, NonEmptyStr

AccountType = Literal["checking", "cash", "savings", "investment"]
OwnershipType = Literal["pf", "pj"]


class AccountCreate(BaseModel):
    """Payload de criação de conta financeira."""

    name: NonEmptyStr = Field(max_length=120)
    type: AccountType = "checking"
    ownership_type: OwnershipType = "pf"
    initial_balance_cents: int = 0
    currency: str = Field(default="BRL", min_length=3, max_length=3)
    color: HexColor = "#3B82F6"


class AccountUpdate(BaseModel):
    """Payload parcial de atualização de conta."""

    name: NonEmptyStr | None = Field(default=None, max_length=120)
    type: AccountType | None = None
    ownership_type: OwnershipType | None = None
    initial_balance_cents: int | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    color: HexColor | None = None
    is_archived: bool | None = None


class AccountRead(BaseModel):
    """Representação de conta com saldos calculados em centavos."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    type: AccountType
    ownership_type: OwnershipType = "pf"
    initial_balance_cents: int
    current_balance_cents: int
    projected_balance_cents: int
    currency: str
    color: str
    is_archived: bool
    created_at: datetime
    updated_at: datetime
