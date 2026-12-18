"""Esquemas Pydantic de salário, faturamentos externos, gastos mensais e projeções."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.shared.schemas import HexColor, NonEmptyStr

PaydayRule = Literal["fixed_day", "business_day", "manual"]
ReserveStrategy = Literal["surplus", "fixed_amount", "percent"]
ExternalRevenueStatus = Literal["expected", "invoiced", "received"]
CommitmentPaymentMethod = Literal["boleto_debit", "credit_card"]
ExpenseNature = Literal["fixed", "variable"]


class SalaryProfileUpsert(BaseModel):
    """Payload de criação ou edição do perfil de salário."""

    name: NonEmptyStr = Field(default="Salário Principal", max_length=120)
    amount_cents: int = Field(gt=0)
    payday_rule: PaydayRule = "manual"
    payday_value: int | None = Field(default=None, ge=1, le=31)
    next_payday_on: date | None = None
    target_account_id: int
    reserve_strategy: ReserveStrategy = "surplus"
    reserve_value: int = Field(default=0, ge=0)
    safety_buffer_cents: int = Field(default=0, ge=0)
    is_active: bool = True

    @model_validator(mode="after")
    def validate_payday_and_reserve(self) -> "SalaryProfileUpsert":
        if self.payday_rule in {"fixed_day", "business_day"} and self.payday_value is None:
            raise ValueError("Informe o dia (ou dia útil) do recebimento para a regra escolhida.")
        if self.payday_rule == "business_day" and self.payday_value and self.payday_value > 23:
            raise ValueError("Dia útil mensal deve estar entre 1 e 23.")
        if self.reserve_strategy == "percent" and self.reserve_value > 10_000:
            raise ValueError("Percentual de reserva deve ficar entre 0% e 100% (10000 bps).")
        return self


class SalaryProfileRead(BaseModel):
    """Representação do salário configurado com data estimada do próximo recebimento."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    amount_cents: int
    payday_rule: PaydayRule
    payday_value: int | None
    next_payday_on: date | None
    resolved_payday_on: date | None = None
    target_account_id: int
    target_account_name: str | None = None
    reserve_strategy: ReserveStrategy
    reserve_value: int
    safety_buffer_cents: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ReceiveSalaryRequest(BaseModel):
    """Payload para registrar a queda real do salário em conta no dia informado."""

    received_on: date | None = None
    amount_cents: int | None = Field(default=None, gt=0)
    account_id: int | None = None
    category_id: int | None = None
    description: str | None = Field(default=None, max_length=255)


class ExternalRevenueCreate(BaseModel):
    """Payload de lançamento de faturamento externo."""

    description: NonEmptyStr = Field(max_length=255)
    client_name: str | None = Field(default=None, max_length=120)
    amount_cents: int = Field(gt=0)
    expected_on: date
    received_on: date | None = None
    status: ExternalRevenueStatus = "expected"
    account_id: int
    category_id: int | None = None
    notes: str | None = Field(default=None, max_length=2000)


class ExternalRevenueUpdate(BaseModel):
    """Payload parcial de atualização de faturamento externo."""

    description: NonEmptyStr | None = Field(default=None, max_length=255)
    client_name: str | None = Field(default=None, max_length=120)
    amount_cents: int | None = Field(default=None, gt=0)
    expected_on: date | None = None
    received_on: date | None = None
    status: ExternalRevenueStatus | None = None
    account_id: int | None = None
    category_id: int | None = None
    notes: str | None = Field(default=None, max_length=2000)


class ReceiveRevenueRequest(BaseModel):
    """Payload para marcar faturamento externo como recebido e lançar na conta."""

    received_on: date | None = None
    account_id: int | None = None
    category_id: int | None = None


class ExternalRevenueRead(BaseModel):
    """Representação enriquecida de faturamento externo."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str
    client_name: str | None
    amount_cents: int
    expected_on: date
    received_on: date | None
    status: ExternalRevenueStatus
    account_id: int
    account_name: str | None = None
    category_id: int | None
    category_name: str | None = None
    transaction_id: int | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class MonthlyCommitmentCreate(BaseModel):
    """Payload de criação de gasto mensal / conta recorrente."""

    description: NonEmptyStr = Field(max_length=255)
    category_id: int | None = None
    amount_cents: int = Field(gt=0)
    due_day: int = Field(ge=1, le=31)
    payment_method: CommitmentPaymentMethod = "boleto_debit"
    expense_nature: ExpenseNature = "fixed"
    account_id: int | None = None
    credit_card_id: int | None = None
    card_label: str | None = Field(default=None, max_length=80)
    color: HexColor = "#1C3294"
    is_active: bool = True
    notes: str | None = Field(default=None, max_length=2000)


class MonthlyCommitmentUpdate(BaseModel):
    """Payload parcial de edição de gasto mensal recorrente."""

    description: NonEmptyStr | None = Field(default=None, max_length=255)
    category_id: int | None = None
    amount_cents: int | None = Field(default=None, gt=0)
    due_day: int | None = Field(default=None, ge=1, le=31)
    payment_method: CommitmentPaymentMethod | None = None
    expense_nature: ExpenseNature | None = None
    account_id: int | None = None
    credit_card_id: int | None = None
    card_label: str | None = Field(default=None, max_length=80)
    color: HexColor | None = None
    is_active: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)


class SettleCommitmentRequest(BaseModel):
    """Payload para efetivar o pagamento de um gasto mensal em determinado mês."""

    billing_month: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    occurred_on: date | None = None
    account_id: int | None = None
    credit_card_id: int | None = None
    amount_cents: int | None = Field(default=None, gt=0)


class MonthlyCommitmentRead(BaseModel):
    """Representação de gasto mensal recorrente com status de quitação no ciclo."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str
    category_id: int | None
    category_name: str | None = None
    amount_cents: int
    due_day: int
    payment_method: CommitmentPaymentMethod
    expense_nature: ExpenseNature
    account_id: int | None
    account_name: str | None = None
    credit_card_id: int | None = None
    credit_card_name: str | None = None
    card_label: str | None
    color: str
    is_active: bool
    notes: str | None
    settled_current_month: bool = False
    current_month_tx_id: int | None = None
    current_month_card_entry_id: int | None = None
    created_at: datetime
    updated_at: datetime


class AllocationSlice(BaseModel):
    """Fatia detalhada da alocação do salário (preserva cor escolhida pelo usuário)."""

    label: str
    group: Literal["boleto_fixed", "credit_card", "variable", "safety_buffer", "investment"]
    amount_cents: int
    color: str
    settled_in_month: bool = False


class MonthlyForecastPoint(BaseModel):
    """Ponto mensal da projeção de gastos (fixo vs variável vs cartão) e investimentos."""

    month: str
    salary_cents: int
    external_revenues_cents: int
    boleto_fixed_cents: int
    credit_card_cents: int
    variable_cents: int
    total_expenses_cents: int
    recommended_investment_cents: int
    cumulative_investment_cents: int


class PlanningOverviewRead(BaseModel):
    """Visão consolidada do planejamento do ciclo atual e previsão multi-mês."""

    billing_month: str
    salary: SalaryProfileRead | None
    current_balance_cents: int
    expected_salary_cents: int
    expected_external_revenues_cents: int
    total_projected_inflow_cents: int
    boleto_fixed_total_cents: int
    boleto_fixed_remaining_cents: int
    credit_card_total_cents: int
    credit_card_remaining_cents: int
    variable_total_cents: int
    variable_remaining_cents: int
    total_commitments_cents: int
    total_remaining_commitments_cents: int
    safety_buffer_cents: int
    recommended_reserve_to_hold_cents: int
    recommended_investment_cents: int
    allocation_slices: list[AllocationSlice]
    forecast_months: list[MonthlyForecastPoint]
