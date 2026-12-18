import type { EChartsCoreOption } from 'echarts/core'
import { formatCentsToBRL } from '@/shared/utils/money'
import type { BreakdownResult, MetricResult, TimeSeriesResult, VisualConfig } from '../types'

const EDITORIAL_PALETTE = [
  '#1C3294',
  '#157A4B',
  '#B45309',
  '#B93131',
  '#371A86',
  '#0F766E',
  '#475569',
  '#6D28D9',
]

function formatCompactBRL(valueReais: number): string {
  return formatCentsToBRL(Math.round(valueReais * 100))
}

const SHORT_MONTHS_PT = [
  'jan',
  'fev',
  'mar',
  'abr',
  'mai',
  'jun',
  'jul',
  'ago',
  'set',
  'out',
  'nov',
  'dez',
]

function formatAxisPeriodLabel(raw: string): string {
  const ymMatch = /^(\d{4})-(\d{2})$/.exec(raw)
  if (ymMatch) {
    const yearShort = ymMatch[1].slice(2)
    const monthIndex = Number(ymMatch[2]) - 1
    if (monthIndex >= 0 && monthIndex < 12) {
      return `${SHORT_MONTHS_PT[monthIndex]}/${yearShort}`
    }
  }
  const ymdMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(raw)
  if (ymdMatch) {
    return `${ymdMatch[3]}/${ymdMatch[2]}`
  }
  return raw
}

function buildBreakdownOption(result: BreakdownResult, visual: VisualConfig): EChartsCoreOption {
  if (visual.chart_type === 'pie' || visual.chart_type === 'donut') {
    const isDonut = visual.chart_type === 'donut'
    return {
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'item',
        confine: true,
        backgroundColor: '#FFFFFF',
        borderColor: '#DFE3EA',
        borderWidth: 1,
        textStyle: { color: '#12151C', fontFamily: 'Manrope, sans-serif', fontSize: 12 },
        extraCssText: 'box-shadow: 0 4px 14px rgba(18, 21, 28, 0.08);',
        formatter: (params: unknown) => {
          const p = params as { name: string; value: number; percent: number }
          return `${p.name}<br/><strong>${formatCompactBRL(p.value)}</strong> (${p.percent}%)`
        },
      },
      legend: visual.show_legend
        ? {
            bottom: 0,
            left: 'center',
            type: result.items.length > 10 ? 'scroll' : 'plain',
            itemWidth: 10,
            itemHeight: 8,
            itemGap: 10,
            icon: 'roundRect',
            textStyle: {
              color: '#596070',
              fontFamily: 'Manrope, sans-serif',
              fontSize: 11,
            },
          }
        : undefined,
      series: [
        {
          type: 'pie',
          radius: isDonut ? ['48%', '76%'] : ['0%', '76%'],
          center: [
            '50%',
            visual.show_legend ? (result.items.length > 5 ? '37%' : '41%') : '50%',
          ],
          avoidLabelOverlap: true,
          itemStyle: { borderRadius: 5, borderColor: '#FFFFFF', borderWidth: 2 },
          label: { show: false },
          data: result.items.map((item, idx) => ({
            name: item.label,
            value: Number((item.value_cents / 100).toFixed(2)),
            itemStyle: {
              color: item.color ?? EDITORIAL_PALETTE[idx % EDITORIAL_PALETTE.length],
            },
          })),
        },
      ],
    }
  }

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      confine: true,
      axisPointer: { type: 'shadow' },
      backgroundColor: '#FFFFFF',
      borderColor: '#DFE3EA',
      borderWidth: 1,
      textStyle: { color: '#12151C', fontFamily: 'Manrope, sans-serif', fontSize: 12 },
      extraCssText: 'box-shadow: 0 4px 14px rgba(18, 21, 28, 0.08);',
      valueFormatter: (value: unknown) => formatCompactBRL(Number(value ?? 0)),
    },
    grid: { left: 12, right: 16, top: 14, bottom: 18, containLabel: true },
    xAxis: {
      type: 'category',
      data: result.items.map((i) => i.label),
      axisLabel: {
        color: '#596070',
        fontFamily: 'Manrope, sans-serif',
        fontSize: 11,
        hideOverlap: true,
      },
      axisLine: { lineStyle: { color: '#DFE3EA' } },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        color: '#596070',
        fontFamily: 'Geist Mono Variable, monospace',
        fontSize: 11,
        formatter: (v: number) => formatCompactBRL(v),
      },
      splitLine: { lineStyle: { color: '#ECEDF1' } },
    },
    series: [
      {
        type: 'bar',
        barMaxWidth: 36,
        itemStyle: { borderRadius: [6, 6, 0, 0] },
        data: result.items.map((item, idx) => ({
          value: Number((item.value_cents / 100).toFixed(2)),
          itemStyle: {
            color: item.color ?? EDITORIAL_PALETTE[idx % EDITORIAL_PALETTE.length],
          },
        })),
      },
    ],
  }
}

function buildTimeSeriesOption(result: TimeSeriesResult, visual: VisualConfig): EChartsCoreOption {
  const isArea = visual.chart_type === 'area'
  const seriesType = visual.chart_type === 'bar' ? 'bar' : 'line'

  const seriesPaletteOverride: Record<string, string> = {
    Receitas: '#157A4B',
    Despesas: '#B93131',
    Resultado: '#1C3294',
    'Saldo Acumulado': '#1C3294',
    'Contas Fixas (Boleto)': '#0284C7',
    'Cartão de Crédito': '#820AD1',
    'Gastos Variáveis': '#B45309',
    'Aporte em Investimentos': '#157A4B',
  }

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      confine: true,
      backgroundColor: '#FFFFFF',
      borderColor: '#DFE3EA',
      borderWidth: 1,
      textStyle: { color: '#12151C', fontFamily: 'Manrope, sans-serif', fontSize: 12 },
      extraCssText: 'box-shadow: 0 4px 14px rgba(18, 21, 28, 0.08);',
      valueFormatter: (value: unknown) => formatCompactBRL(Number(value ?? 0)),
    },
    legend: visual.show_legend
      ? {
          top: 0,
          itemWidth: 12,
          itemHeight: 8,
          itemGap: 16,
          icon: 'roundRect',
          textStyle: { color: '#596070', fontFamily: 'Manrope, sans-serif', fontSize: 12 },
        }
      : undefined,
    grid: {
      left: 12,
      right: 12,
      top: visual.show_legend ? 34 : 14,
      bottom: 16,
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      data: result.labels,
      axisLabel: {
        color: '#596070',
        fontFamily: 'Geist Mono Variable, monospace',
        fontSize: 11,
        hideOverlap: true,
        formatter: (value: string) => formatAxisPeriodLabel(value),
      },
      axisLine: { lineStyle: { color: '#DFE3EA' } },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        color: '#596070',
        fontFamily: 'Geist Mono Variable, monospace',
        fontSize: 11,
        formatter: (v: number) => formatCompactBRL(v),
      },
      splitLine: { lineStyle: { color: '#ECEDF1' } },
    },
    series: result.series.map((ds, idx) => {
      const color =
        seriesPaletteOverride[ds.name] ??
        ds.color ??
        EDITORIAL_PALETTE[idx % EDITORIAL_PALETTE.length]
      const stackCards =
        result.metric === 'credit_card_statement_timeline' &&
        seriesType === 'bar' &&
        result.series.length > 1
      return {
        name: ds.name,
        type: seriesType,
        stack: stackCards ? 'cards' : undefined,
        smooth: seriesType === 'line',
        barMaxWidth: 28,
        itemStyle: {
          color,
          borderRadius: seriesType === 'bar' && !stackCards ? [4, 4, 0, 0] : 0,
        },
        areaStyle: isArea ? { opacity: 0.12, color } : undefined,
        data: ds.values_cents.map((c) => Number((c / 100).toFixed(2))),
      }
    }),
  }
}

export function buildEChartsOption(
  result: MetricResult,
  visual: VisualConfig,
): EChartsCoreOption | null {
  if (result.kind === 'breakdown') {
    return buildBreakdownOption(result, visual)
  }
  if (result.kind === 'time_series') {
    return buildTimeSeriesOption(result, visual)
  }
  return null
}
