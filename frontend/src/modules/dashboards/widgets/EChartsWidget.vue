<script setup lang="ts">
import { computed } from 'vue'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import type { MetricResult, VisualConfig } from '../types'
import EChartCanvas from './EChartCanvas.vue'
import { buildEChartsOption } from './echartsMapper'

interface Props {
  result: MetricResult
  visualConfig: VisualConfig
  widgetTitle?: string
}

const props = defineProps<Props>()
const workspaceStore = useWorkspaceStore()

const isEmpty = computed(() => {
  if (props.result.kind === 'breakdown') return props.result.items.length === 0
  if (props.result.kind === 'time_series') return props.result.labels.length === 0
  return true
})

const chartOption = computed(() => {
  if (isEmpty.value) return null
  return buildEChartsOption(props.result, props.visualConfig)
})
</script>

<template>
  <div v-if="isEmpty" class="flex h-full flex-col items-start justify-center gap-2 px-1">
    <p class="text-sm font-medium text-[#596070]">
      Ainda não há movimentações para gerar este gráfico.
    </p>
    <button
      type="button"
      class="inline-flex items-center rounded-lg bg-[#ECEDF1] px-3 py-1.5 text-xs font-semibold text-[#1C3294] transition-colors hover:bg-[#E4E7EE]"
      @click="workspaceStore.setSection('transactions')"
    >
      Registrar lançamento
    </button>
  </div>
  <EChartCanvas v-else-if="chartOption" :option="chartOption" />
</template>
