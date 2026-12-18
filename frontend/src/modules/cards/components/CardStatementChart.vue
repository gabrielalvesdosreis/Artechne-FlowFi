<script setup lang="ts">
import type { EChartsCoreOption } from 'echarts/core'
import { computed, ref } from 'vue'
import { formatCentsToBRL } from '@/shared/utils/money'
import EChartCanvas from '@/modules/dashboards/widgets/EChartCanvas.vue'
import type { CardStatementCycle, CreditCard } from '../types'
import { formatStatementMonthPT } from '../utils'

interface Props {
  card: CreditCard
  cycles: CardStatementCycle[]
  selectedMonth: string
}

const props = defineProps<Props>()

const emit = defineEmits<{
  selectMonth: [month: string]
}>()

const showLimitLine = ref(false)

const maxCycleCents = computed(() =>
  Math.max(10_000, ...props.cycles.map((c) => c.total_cents)),
)
const shouldRenderLimitLine = computed(
  () => showLimitLine.value || maxCycleCents.value >= props.card.limit_cents * 0.65,
)

function statusLabel(cycle: CardStatementCycle): string {
  if (cycle.status === 'paid') return 'Paga'
  if (cycle.status === 'closed_unpaid') return 'Fechada em aberto'
  if (cycle.status === 'open') return 'Fatura atual'
  return 'Fatura futura'
}

function barColorForCycle(cycle: CardStatementCycle): string {
  if (cycle.status === 'paid') return '#157A4B'
  if (cycle.status === 'closed_unpaid') return '#B93131'
  if (cycle.status === 'open') return props.card.color
  return '#94A3B8'
}

const chartOption = computed<EChartsCoreOption>(() => {
  const ceilingCents = shouldRenderLimitLine.value
    ? Math.max(props.card.limit_cents, maxCycleCents.value)
    : maxCycleCents.value
  const yMaxReais = Math.ceil((ceilingCents * 1.15) / 100)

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
      formatter: (params: unknown) => {
        const list = Array.isArray(params) ? params : [params]
        const first = list[0] as { dataIndex?: number } | undefined
        const idx = first?.dataIndex ?? -1
        const cycle = props.cycles[idx]
        if (!cycle) return ''
        return [
          `<strong>${formatStatementMonthPT(cycle.statement_month)}</strong> · ${statusLabel(cycle)}`,
          `Total da fatura: <strong>${formatCentsToBRL(cycle.total_cents)}</strong>`,
          `À vista / recorrentes: ${formatCentsToBRL(cycle.single_purchases_cents)}`,
          `Parcelamentos: ${formatCentsToBRL(cycle.installments_cents)}`,
        ].join('<br/>')
      },
    },
    grid: { left: 10, right: 18, top: 26, bottom: 28, containLabel: true },
    xAxis: {
      type: 'category',
      data: props.cycles.map((c) => formatStatementMonthPT(c.statement_month)),
      axisLine: { lineStyle: { color: '#DFE3EA' } },
      axisTick: { show: false },
      axisLabel: {
        color: '#596070',
        fontFamily: 'Geist Mono Variable, monospace',
        fontSize: 11,
        hideOverlap: true,
      },
    },
    yAxis: {
      type: 'value',
      max: yMaxReais > 0 ? yMaxReais : undefined,
      splitLine: { lineStyle: { color: '#ECEDF1', type: 'dashed' } },
      axisLabel: {
        color: '#596070',
        fontFamily: 'Geist Mono Variable, monospace',
        fontSize: 11,
        formatter: (val: number) => `R$ ${val.toLocaleString('pt-BR')}`,
      },
    },
    series: [
      {
        name: 'Faturas por ciclo',
        type: 'bar',
        barMaxWidth: 34,
        data: props.cycles.map((cycle) => {
          const isSelected = cycle.statement_month === props.selectedMonth
          return {
            value: Number((cycle.total_cents / 100).toFixed(2)),
            itemStyle: {
              color: barColorForCycle(cycle),
              borderRadius: [6, 6, 0, 0],
              borderColor: isSelected ? '#12151C' : 'transparent',
              borderWidth: isSelected ? 2 : 0,
              opacity: cycle.status === 'future' && !isSelected ? 0.8 : 1,
            },
          }
        }),
        markLine: shouldRenderLimitLine.value
          ? {
              silent: true,
              symbol: 'none',
              lineStyle: { color: '#B45309', type: 'dashed', width: 1.5 },
              label: {
                position: 'insideEndTop',
                formatter: `Limite: ${formatCentsToBRL(props.card.limit_cents)}`,
                color: '#B45309',
                fontFamily: 'Manrope, sans-serif',
                fontSize: 11,
                fontWeight: 600,
              },
              data: [{ yAxis: Number((props.card.limit_cents / 100).toFixed(2)) }],
            }
          : undefined,
      },
    ],
  }
})

function handleBarClick(payload: { dataIndex: number }) {
  const cycle = props.cycles[payload.dataIndex]
  if (cycle) {
    emit('selectMonth', cycle.statement_month)
  }
}
</script>

<template>
  <section class="surface-card rounded-2xl p-4 sm:p-5">
    <div class="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
      <div class="min-w-0">
        <h3 class="break-words text-sm font-bold text-[#12151C]">
          Evolução de Faturas por Ciclo (clique no mês para detalhar)
        </h3>
        <p class="mt-0.5 text-xs text-[#596070]">
          Faturas pagas, ciclo atual em aberto, projeção de parcelamentos futuros e linha do limite.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-3 text-[11px] font-medium text-[#596070]">
        <label class="inline-flex cursor-pointer items-center gap-1.5 text-[#12151C]">
          <input
            v-model="showLimitLine"
            type="checkbox"
            class="h-3.5 w-3.5 rounded border-[#DFE3EA] text-[#1C3294]"
          />
          Linha do limite
        </label>
        <span class="inline-flex items-center gap-1.5">
          <span class="h-2.5 w-2.5 rounded-sm bg-[#157A4B]" />
          Paga
        </span>
        <span class="inline-flex items-center gap-1.5">
          <span class="h-2.5 w-2.5 rounded-sm" :style="{ backgroundColor: card.color }" />
          Aberta atual
        </span>
        <span class="inline-flex items-center gap-1.5">
          <span class="h-2.5 w-2.5 rounded-sm bg-[#94A3B8]" />
          Futura (parcelas)
        </span>
        <span class="inline-flex items-center gap-1.5">
          <span class="h-2.5 w-2.5 rounded-sm bg-[#B93131]" />
          Fechada em aberto
        </span>
      </div>
    </div>

    <div class="mt-3 h-[260px]">
      <EChartCanvas :option="chartOption" @point-click="handleBarClick" />
    </div>

    <div class="mt-3 grid grid-cols-2 gap-1.5 border-t border-[#ECEDF1] pt-3 sm:flex sm:flex-wrap">
      <button
        v-for="cycle in cycles"
        :key="cycle.statement_month"
        type="button"
        class="inline-flex min-h-[36px] items-center justify-between gap-1.5 rounded-lg border px-2.5 py-1 text-xs transition-colors sm:min-h-0 sm:justify-start"
        :class="
          cycle.statement_month === selectedMonth
            ? 'border-[#12151C] bg-[#12151C] font-semibold text-white'
            : 'border-[#DFE3EA] bg-white text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]'
        "
        @click="emit('selectMonth', cycle.statement_month)"
      >
        <span>{{ formatStatementMonthPT(cycle.statement_month) }}</span>
        <span class="font-mono-num text-[11px] opacity-90">
          {{ formatCentsToBRL(cycle.total_cents) }}
        </span>
      </button>
    </div>
  </section>
</template>
