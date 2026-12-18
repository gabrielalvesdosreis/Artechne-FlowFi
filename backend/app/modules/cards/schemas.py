"""Esquemas Pydantic de cartões de crédito, lançamentos parcelados e faturas."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.shared.schemas import HexColor, NonEmptyStr

CardPurchaseAmountMode = Literal["total", "installment"]
StatementStatus = Literal["paid", "closed_unpaid", "open", "future"]
DeleteEntryScope = Literal["single", "group"]
OwnershipType = Literal["pf", "pj"]


class CreditCardCreate(BaseModel):
    """Payload de criação de cartão de crédito."""

    name: NonEmptyStr = Field(max_length=80)
    ownership_type: OwnershipType = "pf"
    color: HexColor = "#820AD1"
    limit_cents: int = Field(gt=0)
    closing_day: int = Field(ge=1, le=31)
    due_day: int = Field(ge=1, le=31)
    default_account_id: int | None = None
    notes: str | None = Field(default=None, max_length=2000)


class CreditCardUpdate(BaseModel):
    """Payload parcial de edição ou arquivamento de cartão."""

    name: NonEmptyStr | None = Field(default=None, max_length=80)
    ownership_type: OwnershipType | None = None
    color: HexColor | None = None
    limit_cents: int | None = Field(default=None, gt=0)
    closing_day: int | None = Field(default=None, ge=1, le=31)
    due_day: int | None = Field(default=None, ge=1, le=31)
    default_account_id: int | None = None
    is_archived: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)


class CreditCardRead(BaseModel):
    """Representação enriquecida do cartão com uso de limite e fatura atual."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    ownership_type: OwnershipType = "pf"
    color: str
    limit_cents: int
    closing_day: int
    due_day: int
    default_account_id: int | None
    default_account_name: str | None = None
    is_archived: bool
    notes: str | None
    current_statement_month: str
    current_statement_cents: int = 0
    closed_unpaid_cents: int = 0
    future_installments_cents: int = 0
    used_limit_cents: int = 0
    available_limit_cents: int = 0
    created_at: datetime
    updated_at: datetime


class CardEntryCreate(BaseModel):
    """Payload para lançar compra à vista ou parcelada (por valor total ou valor da parcela)."""

    description: NonEmptyStr = Field(max_length=255)
    category_id: int
    amount_mode: CardPurchaseAmountMode = "total"
    amount_cents: int = Field(gt=0)
    installment_total: int = Field(default=1, ge=1, le=48)
    purchased_on: date
    statement_month: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    commitment_id: int | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_total_division(self) -> "CardEntryCreate":
        if self.amount_mode == "total" and self.amount_cents < self.installment_total:
            raise ValueError(
                "O valor total da compra precisa ser de pelo menos R$ 0,01 por parcela."
            )
        return self


class CardEntryUpdate(BaseModel):
    """Payload para ajustar descrição, categoria, fatura ou valor de uma parcela."""

    description: NonEmptyStr | None = Field(default=None, max_length=255)
    category_id: int | None = None
    installment_amount_cents: int | None = Field(default=None, gt=0)
    statement_month: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    notes: str | None = Field(default=None, max_length=2000)


class CardEntryRead(BaseModel):
    """Representação de item/parcela em fatura de cartão."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    credit_card_id: int
    credit_card_name: str
    credit_card_color: str
    category_id: int | None
    category_name: str | None = None
    category_color: str | None = None
    commitment_id: int | None
    description: str
    total_purchase_cents: int
    installment_amount_cents: int
    installment_number: int
    installment_total: int
    installment_group_id: str
    purchased_on: date
    statement_month: str
    statement_is_paid: bool = False
    notes: str | None
    created_at: datetime
    updated_at: datetime


class CardStatementCycle(BaseModel):
    """Resumo mensal de uma fatura (histórica, aberta atual ou futura)."""

    statement_month: str
    closing_on: date
    due_on: date
    total_cents: int
    installments_cents: int
    single_purchases_cents: int
    status: StatementStatus
    paid_amount_cents: int = 0
    paid_on: date | None = None
    payment_transaction_id: int | None = None
    payment_account_id: int | None = None
    payment_account_name: str | None = None


class CardStatementsOverviewRead(BaseModel):
    """Visão completa estilo Nubank com timeline de faturas e lançamentos do ciclo selecionado."""

    card: CreditCardRead
    selected_month: str
    cycles: list[CardStatementCycle]
    selected_cycle: CardStatementCycle
    entries: list[CardEntryRead]


class PayCardStatementRequest(BaseModel):
    """Payload para registrar pagamento da fatura gerando despesa na conta bancária."""

    account_id: int | None = None
    paid_on: date | None = None
    amount_cents: int | None = Field(default=None, gt=0)
    category_id: int | None = None
    notes: str | None = Field(default=None, max_length=2000)
