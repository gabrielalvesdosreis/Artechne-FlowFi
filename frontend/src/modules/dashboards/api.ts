import { request } from '@/shared/api/client'
import type {
  AnalyticsFilter,
  Dashboard,
  DashboardWidget,
  DashboardWidgetPayload,
  MetricMetadata,
  MetricResult,
  WidgetDataConfig,
  WidgetLayoutPatchItem,
} from './types'

export const analyticsApi = {
  listMetrics(): Promise<MetricMetadata[]> {
    return request<MetricMetadata[]>('/analytics/metrics')
  },
  preview(config: WidgetDataConfig): Promise<MetricResult> {
    return request<MetricResult>('/analytics/preview', {
      method: 'POST',
      body: JSON.stringify(config),
    })
  },
}

export const dashboardsApi = {
  list(): Promise<Dashboard[]> {
    return request<Dashboard[]>('/dashboards')
  },
  create(payload: {
    name: string
    description?: string | null
    is_default?: boolean
    global_filters?: AnalyticsFilter
  }): Promise<Dashboard> {
    return request<Dashboard>('/dashboards', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  update(
    dashboardId: number,
    payload: {
      name?: string
      description?: string | null
      is_default?: boolean
      global_filters?: AnalyticsFilter
    },
  ): Promise<Dashboard> {
    return request<Dashboard>(`/dashboards/${dashboardId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  duplicate(dashboardId: number): Promise<Dashboard> {
    return request<Dashboard>(`/dashboards/${dashboardId}/duplicate`, {
      method: 'POST',
    })
  },
  remove(dashboardId: number): Promise<void> {
    return request<void>(`/dashboards/${dashboardId}`, { method: 'DELETE' })
  },
  saveLayout(dashboardId: number, items: WidgetLayoutPatchItem[]): Promise<Dashboard> {
    return request<Dashboard>(`/dashboards/${dashboardId}/layout`, {
      method: 'PATCH',
      body: JSON.stringify({ items }),
    })
  },
  addWidget(dashboardId: number, payload: DashboardWidgetPayload): Promise<DashboardWidget> {
    return request<DashboardWidget>(`/dashboards/${dashboardId}/widgets`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  updateWidget(
    widgetId: number,
    payload: Partial<DashboardWidgetPayload>,
  ): Promise<DashboardWidget> {
    return request<DashboardWidget>(`/dashboards/widgets/${widgetId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  removeWidget(widgetId: number): Promise<void> {
    return request<void>(`/dashboards/widgets/${widgetId}`, { method: 'DELETE' })
  },
  fetchWidgetData(
    widgetId: number,
    overrideFilters: AnalyticsFilter | null = null,
  ): Promise<MetricResult> {
    return request<MetricResult>(`/dashboards/widgets/${widgetId}/data`, {
      method: 'POST',
      body: JSON.stringify({ override_filters: overrideFilters }),
    })
  },
}
