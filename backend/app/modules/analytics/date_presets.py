"""Resolução de períodos pré-definidos e composição de filtros globais e individuais."""

import calendar
from datetime import date, timedelta

from app.modules.analytics.schemas import AnalyticsFilter


def resolve_date_range(
    filters: AnalyticsFilter,
    *,
    today: date | None = None,
) -> tuple[date | None, date | None]:
    """Converte o preset de período ou datas customizadas em intervalo [início, fim]."""
    ref = today or date.today()

    if filters.date_preset == "current_month":
        first = ref.replace(day=1)
        last_day = calendar.monthrange(ref.year, ref.month)[1]
        return first, ref.replace(day=last_day)

    if filters.date_preset == "last_30_days":
        return ref - timedelta(days=29), ref

    if filters.date_preset == "last_90_days":
        return ref - timedelta(days=89), ref

    if filters.date_preset == "current_year":
        return date(ref.year, 1, 1), date(ref.year, 12, 31)

    if filters.date_preset == "all_time":
        return None, None

    return filters.date_from, filters.date_to


def resolve_previous_period(
    date_from: date | None,
    date_to: date | None,
    *,
    date_preset: str = "custom",
) -> tuple[date | None, date | None]:
    """Calcula o período imediatamente anterior equivalente para comparações temporais."""
    if date_from is None or date_to is None:
        return None, None

    if date_preset == "current_month":
        prev_month_end = date_from - timedelta(days=1)
        prev_month_start = prev_month_end.replace(day=1)
        return prev_month_start, prev_month_end

    if date_preset == "current_year":
        return date(date_from.year - 1, 1, 1), date(date_from.year - 1, 12, 31)

    span_days = (date_to - date_from).days
    prev_end = date_from - timedelta(days=1)
    prev_start = prev_end - timedelta(days=span_days)
    return prev_start, prev_end


def compose_effective_filters(
    widget_filters: AnalyticsFilter,
    *,
    use_global_filters: bool,
    global_filters: AnalyticsFilter | None = None,
    override_filters: AnalyticsFilter | None = None,
) -> AnalyticsFilter:
    """Resolve filtro efetivo: override explícito > widget > filtro global do dashboard."""
    if override_filters is not None:
        return override_filters
    if not use_global_filters or global_filters is None:
        return widget_filters

    # Quando herda filtros globais, mantém propriedades estruturais do widget (group_by, limit)
    # e aplica os recortes globais se o widget não tiver especificado filtros próprios restritivos.
    return AnalyticsFilter(
        date_preset=(
            global_filters.date_preset
            if widget_filters.date_preset == "current_month"
            else widget_filters.date_preset
        ),
        date_from=(
            widget_filters.date_from
            if widget_filters.date_preset == "custom"
            else global_filters.date_from
        ),
        date_to=(
            widget_filters.date_to
            if widget_filters.date_preset == "custom"
            else global_filters.date_to
        ),
        account_ids=widget_filters.account_ids or global_filters.account_ids,
        category_ids=widget_filters.category_ids or global_filters.category_ids,
        credit_card_ids=widget_filters.credit_card_ids or global_filters.credit_card_ids,
        include_pending=widget_filters.include_pending or global_filters.include_pending,
        group_by=widget_filters.group_by,
        limit=widget_filters.limit,
    )
