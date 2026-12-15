<script setup lang="ts">
import { computed } from 'vue'
import { formatBasisPointsToPercent, formatCentsToBRL } from '@/shared/utils/money'
import type { KpiResult, MetricResult, ValueUnit, VisualConfig } from '../types'

interface Props {
  result: MetricResult
  visualConfig: VisualConfig
  widgetTitle?: string
}

const props = withDefaults(defineProps<Props>(), {
  widgetTitle: '',
})

const kpi = computed(() => (props.result.kind === 'kpi' ? (props.result as KpiResult) : null))

const showCaption = computed(() => {
  if (!kpi.value) return false
  return (
    kpi.value.primary_label.trim().toLowerCase() !== props.widgetTitle.trim().toLowerCase()
  )
})

function formatMetricValue(raw: number, unit: ValueUnit = 'currency', showPlus = false): string {
  if (unit === 'percent') {
    return formatBasisPointsToPercent(raw, showPlus)
  }
  return formatCentsToBRL(raw)
}
</script>

<template>
  <div v-if="kpi" class="flex h-full flex-col justify-between gap-2">
    <div class="min-w-0">
      <p class="min-h-4 truncate text-xs font-medium text-[#596070]">
        {{
          showCaption
            ? kpi.primary_label
            : kpi.metric === 'balance_total'
              ? 'Total em contas ativas'
              : '\u00A0'
        }}
      </p>
      <p
        class="font-mono-num mt-0.5 text-2xl font-bold tracking-tight sm:text-[28px]"
        :class="kpi.primary_cents < 0 ? 'text-[#B93131]' : 'text-[#12151C]'"
      >
        {{ formatMetricValue(kpi.primary_cents, kpi.primary_unit ?? 'currency') }}
      </p>
    </div>

    <div
      v-if="kpi.items.length"
      class="flex flex-wrap items-center gap-x-5 gap-y-1 border-t border-[#ECEDF1] pt-2"
    >
      <div v-for="item in kpi.items" :key="item.label" class="flex items-baseline gap-1.5 text-xs">
        <span class="text-[#596070]">{{ item.label }}:</span>
        <span
          class="font-mono-num font-semibold"
          :class="
            item.tone === 'positive'
              ? 'text-[#157A4B]'
              : item.tone === 'negative'
                ? 'text-[#B93131]'
                : 'text-[#12151C]'
          "
        >
          {{ formatMetricValue(item.value_cents, item.unit ?? 'currency', true) }}
        </span>
      </div>
    </div>
  </div>
</template>
