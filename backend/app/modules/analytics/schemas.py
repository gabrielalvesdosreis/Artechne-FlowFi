"""Esquemas Pydantic tipados para filtros, configurações e DTOs semânticos de métricas."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field

MetricId = Literal[
    "balance_total",
    "cashflow_summary",
    "savings_rate",
    "period_comparison",
    "balance_by_account",
    "expense_by_category",
    "income_by_category",
    "cashflow_series",
    "balance_evolution",
    "recent_transactions",
    "salary_allocation_kpi",
    "salary_allocation_breakdown",
    "commitments_by_group",
    "investment_forecast_series",
    "credit_card_statement_timeline",
    "credit_card_limit_usage",
]
GroupByGranularity = Literal["day", "month"]
DatePreset = Literal[
    "current_month",
    "last_30_days",
    "last_90_days",
    "current_year",
    "all_time",
    "custom",
]
ResultKind = Literal["kpi", "breakdown", "time_series", "table"]
ValueUnit = Literal["currency", "percent"]


class AnalyticsFilter(BaseModel):
    """Filtros reutilizáveis aplicáveis a dashboards e widgets individuais."""

    date_preset: DatePreset = "current_month"
    date_from: date | None = None
    date_to: date | None = None
    account_ids: list[int] = Field(default_factory=list)
    category_ids: list[int] = Field(default_factory=list)
    credit_card_ids: list[int] = Field(default_factory=list)
    include_pending: bool = False
    group_by: GroupByGranularity = "month"
    limit: int = Field(default=8, ge=1, le=50)


class WidgetDataConfig(BaseModel):
    """Configuração de dados armazenada em cada widget."""

    metric: MetricId
    use_global_filters: bool = True
    filters: AnalyticsFilter = Field(default_factory=AnalyticsFilter)


class KpiSubItem(BaseModel):
    """Indicador secundário dentro de um cartão KPI."""

    label: str
    value_cents: int
    unit: ValueUnit = "currency"
    tone: Literal["neutral", "positive", "negative"] = "neutral"


class KpiResult(BaseModel):
    """DTO semântico para cartões de indicador numérico."""

    kind: Literal["kpi"] = "kpi"
    metric: MetricId
    primary_cents: int
    primary_unit: ValueUnit = "currency"
    primary_label: str
    items: list[KpiSubItem] = Field(default_factory=list)


class BreakdownItem(BaseModel):
    """Fatia ou barra categórica em um resultado de distribuição."""

    key: str
    label: str
    value_cents: int
    color: str | None = None


class BreakdownResult(BaseModel):
    """DTO semântico para distribuições por categoria ou conta."""

    kind: Literal["breakdown"] = "breakdown"
    metric: MetricId
    total_cents: int
    items: list[BreakdownItem]


class SeriesDataset(BaseModel):
    """Série temporal individual agnóstica de biblioteca gráfica."""

    name: str
    color: str | None = None
    values_cents: list[int]


class TimeSeriesResult(BaseModel):
    """DTO semântico para séries temporais (barras, linhas ou área)."""

    kind: Literal["time_series"] = "time_series"
    metric: MetricId
    labels: list[str]
    series: list[SeriesDataset]


class RecentTransactionItem(BaseModel):
    """Linha simplificada para widgets de listagem recente."""

    id: int
    occurred_on: date
    description: str
    account_name: str
    category_name: str | None = None
    category_color: str | None = None
    type: str
    direction: str
    amount_cents: int
    status: str


class TableResult(BaseModel):
    """DTO semântico para widgets tabulares de transações recentes."""

    kind: Literal["table"] = "table"
    metric: MetricId
    rows: list[RecentTransactionItem]


MetricResult = Annotated[
    KpiResult | BreakdownResult | TimeSeriesResult | TableResult,
    Field(discriminator="kind"),
]


class MetricMetadata(BaseModel):
    """Metadados descobertos dinamicamente pelo construtor visual de widgets."""

    id: MetricId
    label: str
    description: str
    result_kind: ResultKind
    supported_chart_types: list[str]
    supports_group_by: bool = False
