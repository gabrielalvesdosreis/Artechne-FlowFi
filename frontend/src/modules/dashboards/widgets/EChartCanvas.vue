<script setup lang="ts">
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import {
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
} from 'echarts/components'
import * as echarts from 'echarts/core'
import type { ECharts, EChartsCoreOption } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

echarts.use([
  BarChart,
  LineChart,
  PieChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  MarkLineComponent,
  CanvasRenderer,
])

interface Props {
  option: EChartsCoreOption
}

const props = defineProps<Props>()
const emit = defineEmits<{
  pointClick: [{ dataIndex: number; name: string }]
}>()

const containerEl = ref<HTMLDivElement | null>(null)
let chart: ECharts | null = null
let resizeObserver: ResizeObserver | null = null
let resizeTimer: number | undefined

function applyOption(opt: EChartsCoreOption) {
  if (!chart) return
  chart.setOption(opt, { notMerge: true })
}

onMounted(() => {
  if (!containerEl.value) return
  chart = echarts.init(containerEl.value)
  chart.on('click', (params) => {
    emit('pointClick', {
      dataIndex: params.dataIndex ?? -1,
      name: String(params.name ?? ''),
    })
  })
  applyOption(props.option)

  resizeObserver = new ResizeObserver(() => {
    window.clearTimeout(resizeTimer)
    resizeTimer = window.setTimeout(() => {
      chart?.resize()
    }, 60)
  })
  resizeObserver.observe(containerEl.value)
})

watch(
  () => props.option,
  (nextOption) => {
    applyOption(nextOption)
  },
  { deep: true },
)

onBeforeUnmount(() => {
  window.clearTimeout(resizeTimer)
  resizeObserver?.disconnect()
  resizeObserver = null
  chart?.dispose()
  chart = null
})
</script>

<template>
  <div ref="containerEl" class="h-full w-full min-h-[120px]" />
</template>
