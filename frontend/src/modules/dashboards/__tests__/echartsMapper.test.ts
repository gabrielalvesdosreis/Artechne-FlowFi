import { describe, expect, it } from 'vitest'
import type { BreakdownResult, TimeSeriesResult, VisualConfig } from '../types'
import { buildEChartsOption } from '../widgets/echartsMapper'

describe('buildEChartsOption', () => {
  const defaultVisual: VisualConfig = {
    chart_type: 'donut',
    show_legend: true,
    palette: 'default',
  }

  it('maps breakdown DTO into donut, pie, and bar options cleanly', () => {
    const breakdown: BreakdownResult = {
      kind: 'breakdown',
      metric: 'expense_by_category',
      total_cents: 15_000,
      items: [
        { key: '1', label: 'Alimentação', value_cents: 10_000, color: '#EF4444' },
        { key: '2', label: 'Lazer', value_cents: 5_000, color: '#3B82F6' },
      ],
    }

    const donutOpt = buildEChartsOption(breakdown, defaultVisual)
    const donutSeries = donutOpt?.series as Array<{ type: string; radius: string[] }>
    expect((donutOpt?.tooltip as { confine?: boolean })?.confine).toBe(true)
    expect(donutSeries[0].type).toBe('pie')
    expect(donutSeries[0].radius).toEqual(['48%', '76%'])

    const barOpt = buildEChartsOption(breakdown, { ...defaultVisual, chart_type: 'bar' })
    const barSeries = barOpt?.series as Array<{ type: string }>
    expect((barOpt?.tooltip as { confine?: boolean })?.confine).toBe(true)
    expect(barSeries[0].type).toBe('bar')
  })

  it('maps time series DTO into line, area, and bar options converting cents to BRL units', () => {
    const series: TimeSeriesResult = {
      kind: 'time_series',
      metric: 'cashflow_series',
      labels: ['2026-11', '2026-12'],
      series: [{ name: 'Receitas', color: '#10B981', values_cents: [300_000, 200_000] }],
    }

    const areaOpt = buildEChartsOption(series, { ...defaultVisual, chart_type: 'area' })
    const areaSeries = areaOpt?.series as Array<{
      type: string
      areaStyle?: unknown
      data: number[]
    }>
    expect((areaOpt?.tooltip as { confine?: boolean })?.confine).toBe(true)
    expect(areaSeries[0].type).toBe('line')
    expect(areaSeries[0].areaStyle).toBeDefined()
    expect(areaSeries[0].data).toEqual([3000, 2000])
  })
})
