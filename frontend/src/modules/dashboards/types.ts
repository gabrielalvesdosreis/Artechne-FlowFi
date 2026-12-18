export type MetricId =
  | 'balance_total'
  | 'cashflow_summary'
  | 'savings_rate'
  | 'period_comparison'
  | 'balance_by_account'
  | 'expense_by_category'
  | 'income_by_category'
  | 'cashflow_series'
  | 'balance_evolution'
  | 'recent_transactions'
  | 'salary_allocation_kpi'
  | 'salary_allocation_breakdown'
  | 'commitments_by_group'
  | 'investment_forecast_series'
  | 'credit_card_statement_timeline'
  | 'credit_card_limit_usage'

export type ValueUnit = 'currency' | 'percent'

export type GroupByGranularity = 'day' | 'month'
export type DatePreset =
  | 'current_month'
  | 'last_30_days'
  | 'last_90_days'
  | 'current_year'
  | 'all_time'
  | 'custom'

export type ResultKind = 'kpi' | 'breakdown' | 'time_series' | 'table'
export type WidgetType = 'kpi_card' | 'echarts_chart' | 'recent_transactions'
export type ChartType = 'kpi' | 'bar' | 'line' | 'area' | 'pie' | 'donut' | 'table'

export interface AnalyticsFilter {
  date_preset: DatePreset
  date_from: string | null
  date_to: string | null
  account_ids: number[]
  category_ids: number[]
  credit_card_ids: number[]
  include_pending: boolean
  group_by: GroupByGranularity
  limit: number
}

export interface WidgetDataConfig {
  metric: MetricId
  use_global_filters: boolean
  filters: AnalyticsFilter
}

export interface VisualConfig {
  chart_type: ChartType
  show_legend: boolean
  palette: string
}

export interface WidgetLayout {
  x: number
  y: number
  w: number
  h: number
  minW: number
  minH: number
}

export interface DashboardWidget {
  id: number
  dashboard_id: number
  title: string
  widget_type: WidgetType
  layout: WidgetLayout
  data_config: WidgetDataConfig
  visual_config: VisualConfig
  sort_order: number
  created_at: string
  updated_at: string
}

export interface Dashboard {
  id: number
  name: string
  description: string | null
  is_default: boolean
  global_filters: AnalyticsFilter
  grid_config: {
    columns: number
    cellHeight: number
    margin: number
  }
  widgets: DashboardWidget[]
  created_at: string
  updated_at: string
}

export interface MetricMetadata {
  id: MetricId
  label: string
  description: string
  result_kind: ResultKind
  supported_chart_types: ChartType[]
  supports_group_by: boolean
}

export interface KpiSubItem {
  label: string
  value_cents: number
  unit?: ValueUnit
  tone: 'neutral' | 'positive' | 'negative'
}

export interface KpiResult {
  kind: 'kpi'
  metric: MetricId
  primary_cents: number
  primary_unit?: ValueUnit
  primary_label: string
  items: KpiSubItem[]
}

export interface BreakdownItem {
  key: string
  label: string
  value_cents: number
  color: string | null
}

export interface BreakdownResult {
  kind: 'breakdown'
  metric: MetricId
  total_cents: number
  items: BreakdownItem[]
}

export interface SeriesDataset {
  name: string
  color: string | null
  values_cents: number[]
}

export interface TimeSeriesResult {
  kind: 'time_series'
  metric: MetricId
  labels: string[]
  series: SeriesDataset[]
}

export interface RecentTransactionRow {
  id: number
  occurred_on: string
  description: string
  account_name: string
  category_name: string | null
  category_color: string | null
  type: string
  direction: string
  amount_cents: number
  status: string
}

export interface TableResult {
  kind: 'table'
  metric: MetricId
  rows: RecentTransactionRow[]
}

export type MetricResult = KpiResult | BreakdownResult | TimeSeriesResult | TableResult

export interface WidgetLayoutPatchItem {
  widget_id: number
  layout: WidgetLayout
  sort_order?: number
}

export interface DashboardWidgetPayload {
  title: string
  widget_type: WidgetType
  layout?: WidgetLayout
  data_config: WidgetDataConfig
  visual_config: VisualConfig
  sort_order?: number
}

export function createDefaultFilter(overrides: Partial<AnalyticsFilter> = {}): AnalyticsFilter {
  return {
    date_preset: 'current_month',
    date_from: null,
    date_to: null,
    account_ids: [],
    category_ids: [],
    credit_card_ids: [],
    include_pending: false,
    group_by: 'month',
    limit: 8,
    ...overrides,
  }
}
