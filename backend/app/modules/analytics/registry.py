"""Registro extensível de estratégias analíticas (MetricRegistry) sobre SQLite."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from sqlalchemy import ColumnElement, case, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.modules.accounts.models import Account
from app.modules.analytics.date_presets import resolve_date_range, resolve_previous_period
from app.modules.analytics.schemas import (
    AnalyticsFilter,
    BreakdownItem,
    BreakdownResult,
    KpiResult,
    KpiSubItem,
    MetricId,
    MetricMetadata,
    MetricResult,
    RecentTransactionItem,
    SeriesDataset,
    TableResult,
    TimeSeriesResult,
)
from app.modules.categories.models import Category
from app.modules.transactions.models import Transaction

MetricHandler = Callable[[Session, AnalyticsFilter], MetricResult]


@dataclass(frozen=True)
class RegisteredMetric:
    """Entrada tipada no MetricRegistry combinando metadados e executor SQL."""

    metadata: MetricMetadata
    handler: MetricHandler


def _expand_categories(db: Session, category_ids: list[int]) -> list[int]:
    """Expande categorias pai selecionadas para incluir suas subcategorias."""
    if not category_ids:
        return []
    child_ids = list(
        db.scalars(select(Category.id).where(Category.parent_id.in_(category_ids))).all()
    )
    return list({*category_ids, *child_ids})


def _signed_delta_expr() -> ColumnElement[int]:
    return case(
        (Transaction.direction == "in", Transaction.amount_cents),
        else_=-Transaction.amount_cents,
    )


def _build_tx_conditions(
    db: Session,
    filters: AnalyticsFilter,
    *,
    date_from: date | None,
    date_to: date | None,
    cashflow_only: bool = False,
) -> list[ColumnElement[bool]]:
    """Constrói cláusulas SQL reutilizáveis sem duplicar lógica de filtros."""
    conditions: list[ColumnElement[bool]] = []
    if date_from is not None:
        conditions.append(Transaction.occurred_on >= date_from)
    if date_to is not None:
        conditions.append(Transaction.occurred_on <= date_to)
    if filters.account_ids:
        conditions.append(Transaction.account_id.in_(filters.account_ids))
    if filters.category_ids:
        conditions.append(Transaction.category_id.in_(_expand_categories(db, filters.category_ids)))
    if not filters.include_pending:
        conditions.append(Transaction.status == "settled")
    if cashflow_only:
        conditions.append(Transaction.type.in_(["income", "expense"]))
    return conditions


def _execute_balance_total(db: Session, filters: AnalyticsFilter) -> KpiResult:
    _, date_to = resolve_date_range(filters)

    acc_stmt = select(func.coalesce(func.sum(Account.initial_balance_cents), 0)).where(
        Account.is_archived.is_(False)
    )
    if filters.account_ids:
        acc_stmt = select(func.coalesce(func.sum(Account.initial_balance_cents), 0)).where(
            Account.id.in_(filters.account_ids)
        )
    initial_cents = int(db.scalar(acc_stmt) or 0)

    signed = _signed_delta_expr()
    tx_conditions: list[ColumnElement[bool]] = []
    if date_to is not None:
        tx_conditions.append(Transaction.occurred_on <= date_to)
    if filters.account_ids:
        tx_conditions.append(Transaction.account_id.in_(filters.account_ids))
    else:
        active_ids = select(Account.id).where(Account.is_archived.is_(False))
        tx_conditions.append(Transaction.account_id.in_(active_ids))

    settled_delta = int(
        db.scalar(
            select(
                func.coalesce(
                    func.sum(case((Transaction.status == "settled", signed), else_=0)),
                    0,
                )
            ).where(*tx_conditions)
        )
        or 0
    )
    projected_delta = int(
        db.scalar(select(func.coalesce(func.sum(signed), 0)).where(*tx_conditions)) or 0
    )

    current_total = initial_cents + settled_delta
    projected_total = initial_cents + projected_delta
    primary = projected_total if filters.include_pending else current_total

    return KpiResult(
        metric="balance_total",
        primary_cents=primary,
        primary_label="Saldo Consolidado" if not filters.include_pending else "Saldo Projetado",
        items=[
            KpiSubItem(
                label="Efetivado",
                value_cents=current_total,
                tone="positive" if current_total >= 0 else "negative",
            ),
            KpiSubItem(
                label="Projetado (c/ pendentes)",
                value_cents=projected_total,
                tone="positive" if projected_total >= 0 else "negative",
            ),
        ],
    )


def _query_cashflow_totals(
    db: Session,
    filters: AnalyticsFilter,
    *,
    date_from: date | None,
    date_to: date | None,
) -> tuple[int, int, int]:
    """Calcula (receitas, despesas, resultado líquido) em centavos para um intervalo."""
    conditions = _build_tx_conditions(
        db, filters, date_from=date_from, date_to=date_to, cashflow_only=True
    )
    row = db.execute(
        select(
            func.coalesce(
                func.sum(case((Transaction.type == "income", Transaction.amount_cents), else_=0)),
                0,
            ),
            func.coalesce(
                func.sum(case((Transaction.type == "expense", Transaction.amount_cents), else_=0)),
                0,
            ),
        ).where(*conditions)
    ).one()
    income_cents = int(row[0])
    expense_cents = int(row[1])
    return income_cents, expense_cents, income_cents - expense_cents


def _execute_cashflow_summary(db: Session, filters: AnalyticsFilter) -> KpiResult:
    date_from, date_to = resolve_date_range(filters)
    income_cents, expense_cents, net_cents = _query_cashflow_totals(
        db, filters, date_from=date_from, date_to=date_to
    )

    return KpiResult(
        metric="cashflow_summary",
        primary_cents=net_cents,
        primary_label="Resultado do Período",
        items=[
            KpiSubItem(label="Receitas", value_cents=income_cents, tone="positive"),
            KpiSubItem(label="Despesas", value_cents=expense_cents, tone="negative"),
        ],
    )


def _compute_percent_bps(numerator: int, denominator: int) -> int:
    """Calcula percentual em basis points (10000 = 100,00%) evitando divisão por zero."""
    if denominator <= 0:
        return 0
    return round((numerator * 10_000) / denominator)


def _execute_savings_rate(db: Session, filters: AnalyticsFilter) -> KpiResult:
    date_from, date_to = resolve_date_range(filters)
    income_cents, expense_cents, net_cents = _query_cashflow_totals(
        db, filters, date_from=date_from, date_to=date_to
    )
    rate_bps = _compute_percent_bps(net_cents, income_cents)

    return KpiResult(
        metric="savings_rate",
        primary_cents=rate_bps,
        primary_unit="percent",
        primary_label="Taxa de Poupança",
        items=[
            KpiSubItem(label="Receitas", value_cents=income_cents, tone="positive"),
            KpiSubItem(label="Despesas", value_cents=expense_cents, tone="negative"),
            KpiSubItem(
                label="Economia líquida",
                value_cents=net_cents,
                tone="positive" if net_cents >= 0 else "negative",
            ),
        ],
    )


def _execute_period_comparison(db: Session, filters: AnalyticsFilter) -> KpiResult:
    date_from, date_to = resolve_date_range(filters)
    cur_inc, cur_exp, cur_net = _query_cashflow_totals(
        db, filters, date_from=date_from, date_to=date_to
    )
    prev_from, prev_to = resolve_previous_period(
        date_from, date_to, date_preset=filters.date_preset
    )

    if prev_from is None or prev_to is None:
        return KpiResult(
            metric="period_comparison",
            primary_cents=cur_net,
            primary_label="Resultado (sem período anterior comparável)",
            items=[
                KpiSubItem(label="Receitas", value_cents=cur_inc, tone="positive"),
                KpiSubItem(label="Despesas", value_cents=cur_exp, tone="negative"),
            ],
        )

    prev_inc, prev_exp, prev_net = _query_cashflow_totals(
        db, filters, date_from=prev_from, date_to=prev_to
    )
    net_delta = cur_net - prev_net
    exp_var_bps = _compute_percent_bps(cur_exp - prev_exp, prev_exp)
    inc_var_bps = _compute_percent_bps(cur_inc - prev_inc, prev_inc)

    return KpiResult(
        metric="period_comparison",
        primary_cents=net_delta,
        primary_label="Variação do Resultado vs Período Anterior",
        items=[
            KpiSubItem(
                label="Resultado anterior",
                value_cents=prev_net,
                tone="positive" if prev_net >= 0 else "negative",
            ),
            KpiSubItem(
                label="Var. Receitas",
                value_cents=inc_var_bps,
                unit="percent",
                tone="positive" if inc_var_bps >= 0 else "negative",
            ),
            KpiSubItem(
                label="Var. Despesas",
                value_cents=exp_var_bps,
                unit="percent",
                tone="negative" if exp_var_bps > 0 else "positive",
            ),
        ],
    )


def _execute_balance_by_account(db: Session, filters: AnalyticsFilter) -> BreakdownResult:
    _, date_to = resolve_date_range(filters)

    acc_stmt = select(Account).order_by(Account.name.asc())
    if filters.account_ids:
        acc_stmt = acc_stmt.where(Account.id.in_(filters.account_ids))
    else:
        acc_stmt = acc_stmt.where(Account.is_archived.is_(False))
    accounts = list(db.scalars(acc_stmt).all())

    if not accounts:
        return BreakdownResult(metric="balance_by_account", total_cents=0, items=[])

    signed = _signed_delta_expr()
    tx_conditions: list[ColumnElement[bool]] = [
        Transaction.account_id.in_([acc.id for acc in accounts])
    ]
    if date_to is not None:
        tx_conditions.append(Transaction.occurred_on <= date_to)
    if not filters.include_pending:
        tx_conditions.append(Transaction.status == "settled")

    deltas = {
        int(row[0]): int(row[1])
        for row in db.execute(
            select(Transaction.account_id, func.coalesce(func.sum(signed), 0))
            .where(*tx_conditions)
            .group_by(Transaction.account_id)
        ).all()
    }

    items = [
        BreakdownItem(
            key=str(acc.id),
            label=acc.name,
            value_cents=acc.initial_balance_cents + deltas.get(acc.id, 0),
            color=acc.color,
        )
        for acc in accounts
    ]
    items.sort(key=lambda item: item.value_cents, reverse=True)
    total_cents = sum(item.value_cents for item in items)
    return BreakdownResult(metric="balance_by_account", total_cents=total_cents, items=items)


def _execute_category_breakdown(
    db: Session,
    filters: AnalyticsFilter,
    *,
    kind: str,
    metric_id: MetricId,
) -> BreakdownResult:
    date_from, date_to = resolve_date_range(filters)
    conditions = _build_tx_conditions(
        db, filters, date_from=date_from, date_to=date_to, cashflow_only=False
    )
    conditions.append(Transaction.type == kind)

    rows = db.execute(
        select(
            Category.id,
            Category.name,
            Category.color,
            func.coalesce(func.sum(Transaction.amount_cents), 0).label("total"),
        )
        .select_from(Transaction)
        .outerjoin(Category, Transaction.category_id == Category.id)
        .where(*conditions)
        .group_by(Category.id, Category.name, Category.color)
        .order_by(func.sum(Transaction.amount_cents).desc())
    ).all()

    items = [
        BreakdownItem(
            key=str(row[0]) if row[0] is not None else "uncategorized",
            label=str(row[1]) if row[1] is not None else "Sem categoria",
            value_cents=int(row[3]),
            color=str(row[2]) if row[2] is not None else "#64748B",
        )
        for row in rows
    ]
    total_cents = sum(item.value_cents for item in items)
    return BreakdownResult(metric=metric_id, total_cents=total_cents, items=items)


def _bucket_expr(granularity: str) -> ColumnElement[str]:
    fmt = "%Y-%m-%d" if granularity == "day" else "%Y-%m"
    return func.strftime(fmt, Transaction.occurred_on)


def _execute_cashflow_series(db: Session, filters: AnalyticsFilter) -> TimeSeriesResult:
    date_from, date_to = resolve_date_range(filters)
    conditions = _build_tx_conditions(
        db, filters, date_from=date_from, date_to=date_to, cashflow_only=True
    )
    bucket = _bucket_expr(filters.group_by)

    rows = db.execute(
        select(
            bucket.label("bucket"),
            func.coalesce(
                func.sum(case((Transaction.type == "income", Transaction.amount_cents), else_=0)),
                0,
            ),
            func.coalesce(
                func.sum(case((Transaction.type == "expense", Transaction.amount_cents), else_=0)),
                0,
            ),
        )
        .where(*conditions)
        .group_by(bucket)
        .order_by(bucket.asc())
    ).all()

    labels = [str(row[0]) for row in rows]
    incomes = [int(row[1]) for row in rows]
    expenses = [int(row[2]) for row in rows]
    net = [inc - exp for inc, exp in zip(incomes, expenses, strict=True)]

    return TimeSeriesResult(
        metric="cashflow_series",
        labels=labels,
        series=[
            SeriesDataset(name="Receitas", color="#10B981", values_cents=incomes),
            SeriesDataset(name="Despesas", color="#F43F5E", values_cents=expenses),
            SeriesDataset(name="Resultado", color="#38BDF8", values_cents=net),
        ],
    )


def _execute_balance_evolution(db: Session, filters: AnalyticsFilter) -> TimeSeriesResult:
    date_from, date_to = resolve_date_range(filters)

    acc_stmt = select(func.coalesce(func.sum(Account.initial_balance_cents), 0)).where(
        Account.is_archived.is_(False)
    )
    if filters.account_ids:
        acc_stmt = select(func.coalesce(func.sum(Account.initial_balance_cents), 0)).where(
            Account.id.in_(filters.account_ids)
        )
    running_balance = int(db.scalar(acc_stmt) or 0)

    signed = _signed_delta_expr()
    # Soma movimentações anteriores ao início do período para manter o saldo acumulado real.
    if date_from is not None:
        pre_conditions = _build_tx_conditions(
            db, filters, date_from=None, date_to=None, cashflow_only=False
        )
        pre_conditions.append(Transaction.occurred_on < date_from)
        if not filters.account_ids:
            pre_conditions.append(
                Transaction.account_id.in_(select(Account.id).where(Account.is_archived.is_(False)))
            )
        running_balance += int(
            db.scalar(select(func.coalesce(func.sum(signed), 0)).where(*pre_conditions)) or 0
        )

    period_conditions = _build_tx_conditions(
        db, filters, date_from=date_from, date_to=date_to, cashflow_only=False
    )
    if not filters.account_ids:
        period_conditions.append(
            Transaction.account_id.in_(select(Account.id).where(Account.is_archived.is_(False)))
        )

    bucket = _bucket_expr(filters.group_by)
    rows = db.execute(
        select(bucket.label("bucket"), func.coalesce(func.sum(signed), 0))
        .where(*period_conditions)
        .group_by(bucket)
        .order_by(bucket.asc())
    ).all()

    labels: list[str] = []
    values: list[int] = []
    for row in rows:
        running_balance += int(row[1])
        labels.append(str(row[0]))
        values.append(running_balance)

    return TimeSeriesResult(
        metric="balance_evolution",
        labels=labels,
        series=[SeriesDataset(name="Saldo Acumulado", color="#10B981", values_cents=values)],
    )


def _execute_recent_transactions(db: Session, filters: AnalyticsFilter) -> TableResult:
    date_from, date_to = resolve_date_range(filters)
    conditions = _build_tx_conditions(
        db, filters, date_from=date_from, date_to=date_to, cashflow_only=False
    )

    rows = db.execute(
        select(
            Transaction.id,
            Transaction.occurred_on,
            Transaction.description,
            Account.name,
            Category.name,
            Category.color,
            Transaction.type,
            Transaction.direction,
            Transaction.amount_cents,
            Transaction.status,
        )
        .select_from(Transaction)
        .join(Account, Transaction.account_id == Account.id)
        .outerjoin(Category, Transaction.category_id == Category.id)
        .where(*conditions)
        .order_by(Transaction.occurred_on.desc(), Transaction.id.desc())
        .limit(filters.limit)
    ).all()

    return TableResult(
        metric="recent_transactions",
        rows=[
            RecentTransactionItem(
                id=int(r[0]),
                occurred_on=r[1],
                description=str(r[2]),
                account_name=str(r[3]),
                category_name=str(r[4]) if r[4] is not None else None,
                category_color=str(r[5]) if r[5] is not None else None,
                type=str(r[6]),
                direction=str(r[7]),
                amount_cents=int(r[8]),
                status=str(r[9]),
            )
            for r in rows
        ],
    )


def _execute_salary_allocation_kpi(db: Session, _filters: AnalyticsFilter) -> KpiResult:
    from app.modules.planning.service import PlanningService

    overview = PlanningService(db).get_overview()
    return KpiResult(
        metric="salary_allocation_kpi",
        primary_cents=overview.recommended_reserve_to_hold_cents,
        primary_label="Reservar no Próximo Salário",
        items=[
            KpiSubItem(
                label="Fixos/Boleto",
                value_cents=overview.boleto_fixed_remaining_cents,
                tone="negative",
            ),
            KpiSubItem(
                label="Cartão",
                value_cents=overview.credit_card_remaining_cents,
                tone="negative",
            ),
            KpiSubItem(
                label="Variáveis",
                value_cents=overview.variable_remaining_cents,
                tone="neutral",
            ),
            KpiSubItem(
                label="Investir",
                value_cents=overview.recommended_investment_cents,
                tone="positive",
            ),
        ],
    )


def _execute_salary_allocation_breakdown(
    db: Session, _filters: AnalyticsFilter
) -> BreakdownResult:
    from app.modules.planning.service import PlanningService

    overview = PlanningService(db).get_overview()
    items = [
        BreakdownItem(
            key=f"slice-{idx}",
            label=s.label,
            value_cents=s.amount_cents,
            color=s.color,
        )
        for idx, s in enumerate(overview.allocation_slices)
        if s.amount_cents > 0
    ]
    return BreakdownResult(
        metric="salary_allocation_breakdown",
        total_cents=sum(i.value_cents for i in items),
        items=items,
    )


def _execute_commitments_by_group(db: Session, _filters: AnalyticsFilter) -> BreakdownResult:
    from app.modules.planning.service import PlanningService

    overview = PlanningService(db).get_overview()
    buckets = [
        ("boleto_fixed", "Contas Fixas (Boleto)", overview.boleto_fixed_total_cents, "#0284C7"),
        ("credit_card", "Cartão de Crédito", overview.credit_card_total_cents, "#820AD1"),
        ("variable", "Gastos Variáveis", overview.variable_total_cents, "#B45309"),
        ("safety", "Margem de Segurança", overview.safety_buffer_cents, "#475569"),
        ("investment", "Aporte em Investimentos", overview.recommended_investment_cents, "#157A4B"),
    ]
    items = [
        BreakdownItem(key=key, label=label, value_cents=val, color=color)
        for key, label, val, color in buckets
        if val > 0
    ]
    return BreakdownResult(
        metric="commitments_by_group",
        total_cents=sum(i.value_cents for i in items),
        items=items,
    )


def _execute_investment_forecast_series(
    db: Session, _filters: AnalyticsFilter
) -> TimeSeriesResult:
    from app.modules.planning.service import PlanningService

    overview = PlanningService(db).get_overview(forecast_months=6)
    points = overview.forecast_months
    return TimeSeriesResult(
        metric="investment_forecast_series",
        labels=[p.month for p in points],
        series=[
            SeriesDataset(
                name="Contas Fixas (Boleto)",
                color="#0284C7",
                values_cents=[p.boleto_fixed_cents for p in points],
            ),
            SeriesDataset(
                name="Cartão de Crédito",
                color="#820AD1",
                values_cents=[p.credit_card_cents for p in points],
            ),
            SeriesDataset(
                name="Gastos Variáveis",
                color="#B45309",
                values_cents=[p.variable_cents for p in points],
            ),
            SeriesDataset(
                name="Aporte em Investimentos",
                color="#157A4B",
                values_cents=[p.recommended_investment_cents for p in points],
            ),
        ],
    )


def _execute_credit_card_statement_timeline(
    db: Session, filters: AnalyticsFilter
) -> TimeSeriesResult:
    from app.modules.cards.service import CardService, add_months_ym, format_ym

    service = CardService(db)
    cards = service.list_cards(include_archived=False)
    if filters.credit_card_ids:
        selected = set(filters.credit_card_ids)
        cards = [c for c in cards if c.id in selected]

    if not cards:
        return TimeSeriesResult(
            metric="credit_card_statement_timeline",
            labels=[],
            series=[],
        )

    today = date.today()
    labels = [
        format_ym(*add_months_ym(today.year, today.month, offset))
        for offset in range(-2, 10)
    ]
    series: list[SeriesDataset] = []
    for card in cards:
        overview = service.get_statements_overview(card.id, months_past=3, months_future=11)
        by_month = {cycle.statement_month: cycle.total_cents for cycle in overview.cycles}
        series.append(
            SeriesDataset(
                name=card.name,
                color=card.color,
                values_cents=[by_month.get(ym, 0) for ym in labels],
            )
        )

    has_values = any(v > 0 for ds in series for v in ds.values_cents)
    return TimeSeriesResult(
        metric="credit_card_statement_timeline",
        labels=labels if has_values else [],
        series=series if has_values else [],
    )


def _execute_credit_card_limit_usage(
    db: Session, filters: AnalyticsFilter
) -> BreakdownResult:
    from app.modules.cards.service import CardService

    cards = CardService(db).list_cards(include_archived=False)
    if filters.credit_card_ids:
        selected = set(filters.credit_card_ids)
        cards = [c for c in cards if c.id in selected]

    items = [
        BreakdownItem(
            key=str(c.id),
            label=c.name,
            value_cents=c.used_limit_cents,
            color=c.color,
        )
        for c in cards
        if c.used_limit_cents > 0
    ]
    return BreakdownResult(
        metric="credit_card_limit_usage",
        total_cents=sum(item.value_cents for item in items),
        items=items,
    )


class MetricRegistry:
    """Catálogo central de estratégias analíticas registradas por MetricId."""

    def __init__(self) -> None:
        self._metrics: dict[MetricId, RegisteredMetric] = {}

    def register(self, metadata: MetricMetadata, handler: MetricHandler) -> None:
        """Registra uma nova métrica no catálogo."""
        self._metrics[metadata.id] = RegisteredMetric(metadata=metadata, handler=handler)

    def list_metadata(self) -> list[MetricMetadata]:
        """Retorna os metadados de todas as métricas registradas."""
        return [entry.metadata for entry in self._metrics.values()]

    def execute(
        self,
        metric_id: MetricId,
        db: Session,
        filters: AnalyticsFilter,
    ) -> MetricResult:
        """Executa a estratégia analítica correspondente à métrica solicitada."""
        entry = self._metrics.get(metric_id)
        if entry is None:
            raise ValidationError(f"Métrica '{metric_id}' não registrada.", code="unknown_metric")
        return entry.handler(db, filters)


def build_default_metric_registry() -> MetricRegistry:
    """Constrói e popula o catálogo padrão de métricas financeiras."""
    registry = MetricRegistry()

    registry.register(
        MetricMetadata(
            id="balance_total",
            label="Saldo Total",
            description="Saldo consolidado efetivado e projetado das contas selecionadas.",
            result_kind="kpi",
            supported_chart_types=["kpi"],
        ),
        _execute_balance_total,
    )
    registry.register(
        MetricMetadata(
            id="cashflow_summary",
            label="Resumo de Receitas e Despesas",
            description="Total de receitas, despesas e resultado líquido no período.",
            result_kind="kpi",
            supported_chart_types=["kpi"],
        ),
        _execute_cashflow_summary,
    )
    registry.register(
        MetricMetadata(
            id="savings_rate",
            label="Taxa de Poupança (%)",
            description="Percentual da receita economizado no período após despesas.",
            result_kind="kpi",
            supported_chart_types=["kpi"],
        ),
        _execute_savings_rate,
    )
    registry.register(
        MetricMetadata(
            id="period_comparison",
            label="Comparação com Período Anterior",
            description="Diferença de resultado e variação percentual de receitas e despesas.",
            result_kind="kpi",
            supported_chart_types=["kpi"],
        ),
        _execute_period_comparison,
    )
    registry.register(
        MetricMetadata(
            id="balance_by_account",
            label="Saldo por Conta",
            description="Distribuição do saldo atual entre contas ativas.",
            result_kind="breakdown",
            supported_chart_types=["bar", "pie", "donut"],
        ),
        _execute_balance_by_account,
    )
    registry.register(
        MetricMetadata(
            id="expense_by_category",
            label="Despesas por Categoria",
            description="Distribuição dos gastos por categoria no período.",
            result_kind="breakdown",
            supported_chart_types=["pie", "donut", "bar"],
        ),
        lambda db, f: _execute_category_breakdown(
            db, f, kind="expense", metric_id="expense_by_category"
        ),
    )
    registry.register(
        MetricMetadata(
            id="income_by_category",
            label="Receitas por Categoria",
            description="Distribuição das entradas por categoria no período.",
            result_kind="breakdown",
            supported_chart_types=["pie", "donut", "bar"],
        ),
        lambda db, f: _execute_category_breakdown(
            db, f, kind="income", metric_id="income_by_category"
        ),
    )
    registry.register(
        MetricMetadata(
            id="cashflow_series",
            label="Receitas vs Despesas no Tempo",
            description="Série temporal comparando receitas, despesas e resultado.",
            result_kind="time_series",
            supported_chart_types=["bar", "line", "area"],
            supports_group_by=True,
        ),
        _execute_cashflow_series,
    )
    registry.register(
        MetricMetadata(
            id="balance_evolution",
            label="Evolução do Saldo",
            description="Curva acumulada do saldo financeiro ao longo do tempo.",
            result_kind="time_series",
            supported_chart_types=["line", "area", "bar"],
            supports_group_by=True,
        ),
        _execute_balance_evolution,
    )
    registry.register(
        MetricMetadata(
            id="recent_transactions",
            label="Lançamentos Recentes",
            description="Lista das movimentações mais recentes conforme filtros.",
            result_kind="table",
            supported_chart_types=["table"],
        ),
        _execute_recent_transactions,
    )
    registry.register(
        MetricMetadata(
            id="salary_allocation_kpi",
            label="Reserva do Próximo Salário",
            description="Quanto guardar ao receber o salário entre fixos, cartão e investimentos.",
            result_kind="kpi",
            supported_chart_types=["kpi"],
        ),
        _execute_salary_allocation_kpi,
    )
    registry.register(
        MetricMetadata(
            id="salary_allocation_breakdown",
            label="Destino do Salário (Cores por Gasto)",
            description="Distribuição detalhada com as cores individuais de cada gasto e cartão.",
            result_kind="breakdown",
            supported_chart_types=["donut", "pie", "bar"],
        ),
        _execute_salary_allocation_breakdown,
    )
    registry.register(
        MetricMetadata(
            id="commitments_by_group",
            label="Previsão Fixos vs Cartão vs Investimento",
            description="Separa contas em boleto, reserva de cartão, variáveis e investimento.",
            result_kind="breakdown",
            supported_chart_types=["bar", "donut", "pie"],
        ),
        _execute_commitments_by_group,
    )
    registry.register(
        MetricMetadata(
            id="investment_forecast_series",
            label="Previsão de Gastos e Investimentos (6 Meses)",
            description="Projeção mensal de contas fixas, cartão de crédito, variáveis e aportes.",
            result_kind="time_series",
            supported_chart_types=["bar", "line", "area"],
        ),
        _execute_investment_forecast_series,
    )
    registry.register(
        MetricMetadata(
            id="credit_card_statement_timeline",
            label="Faturas de Cartão por Ciclo (Nubank)",
            description="Linha do tempo de faturas passadas, aberta atual e parcelas futuras.",
            result_kind="time_series",
            supported_chart_types=["bar", "line", "area"],
        ),
        _execute_credit_card_statement_timeline,
    )
    registry.register(
        MetricMetadata(
            id="credit_card_limit_usage",
            label="Limite Utilizado por Cartão",
            description="Participação de cada cartão no limite comprometido (fatura + parcelas).",
            result_kind="breakdown",
            supported_chart_types=["donut", "pie", "bar"],
        ),
        _execute_credit_card_limit_usage,
    )
    return registry


default_metric_registry = build_default_metric_registry()
