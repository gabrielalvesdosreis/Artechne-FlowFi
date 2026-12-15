import type { Component } from 'vue'
import { markRaw } from 'vue'
import type { ResultKind, WidgetLayout, WidgetType } from '../types'
import EChartsWidget from '../widgets/EChartsWidget.vue'
import KpiWidget from '../widgets/KpiWidget.vue'
import RecentTransactionsWidget from '../widgets/RecentTransactionsWidget.vue'

export interface RegisteredWidgetType {
  type: WidgetType
  label: string
  component: Component
  defaultLayout: WidgetLayout
}

const REGISTRY: Record<WidgetType, RegisteredWidgetType> = {
  kpi_card: {
    type: 'kpi_card',
    label: 'Cartão KPI',
    component: markRaw(KpiWidget),
    defaultLayout: { x: 0, y: 0, w: 4, h: 2, minW: 3, minH: 2 },
  },
  echarts_chart: {
    type: 'echarts_chart',
    label: 'Gráfico Interativo (ECharts)',
    component: markRaw(EChartsWidget),
    defaultLayout: { x: 0, y: 0, w: 6, h: 4, minW: 3, minH: 3 },
  },
  recent_transactions: {
    type: 'recent_transactions',
    label: 'Lançamentos Recentes',
    component: markRaw(RecentTransactionsWidget),
    defaultLayout: { x: 0, y: 0, w: 12, h: 4, minW: 4, minH: 3 },
  },
}

export function resolveWidgetComponent(type: WidgetType): Component {
  return REGISTRY[type]?.component ?? REGISTRY.echarts_chart.component
}

export function inferWidgetTypeFromResultKind(kind: ResultKind): WidgetType {
  if (kind === 'kpi') return 'kpi_card'
  if (kind === 'table') return 'recent_transactions'
  return 'echarts_chart'
}

export function defaultLayoutForWidget(type: WidgetType): WidgetLayout {
  return { ...REGISTRY[type].defaultLayout }
}
