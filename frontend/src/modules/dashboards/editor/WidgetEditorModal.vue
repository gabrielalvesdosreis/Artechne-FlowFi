<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import { ApiError } from '@/shared/api/client'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { analyticsApi, dashboardsApi } from '../api'
import {
  defaultLayoutForWidget,
  inferWidgetTypeFromResultKind,
  resolveWidgetComponent,
} from '../engine/WidgetRegistry'
import {
  createDefaultFilter,
  type AnalyticsFilter,
  type ChartType,
  type DashboardWidget,
  type MetricId,
  type MetricMetadata,
  type MetricResult,
  type VisualConfig,
} from '../types'

interface Props {
  open: boolean
  dashboardId: number
  metrics: MetricMetadata[]
  editing?: DashboardWidget | null
  nextSortOrder?: number
}

const props = withDefaults(defineProps<Props>(), {
  editing: null,
  nextSortOrder: 0,
})

const emit = defineEmits<{
  close: []
  saved: [widget: DashboardWidget, isNew: boolean]
}>()

const financeStore = useFinanceStore()

const title = ref('')
const titleTouched = ref(false)
const selectedMetric = ref<MetricId>('expense_by_category')
const useGlobalFilters = ref(true)
const filters = reactive<AnalyticsFilter>(createDefaultFilter())
const visual = reactive<VisualConfig>({
  chart_type: 'donut',
  show_legend: true,
  palette: 'default',
})

const previewLoading = ref(false)
const previewResult = ref<MetricResult | null>(null)
const previewError = ref<string | null>(null)
const saving = ref(false)
const formError = ref<string | null>(null)

const CHART_TYPE_LABELS: Record<ChartType, string> = {
  kpi: 'Cartão KPI',
  bar: 'Barras',
  line: 'Linhas',
  area: 'Área',
  pie: 'Pizza',
  donut: 'Rosca (Donut)',
  table: 'Tabela',
}

const currentMetricMeta = computed(
  () => props.metrics.find((m) => m.id === selectedMetric.value) ?? props.metrics[0] ?? null,
)

const previewComponent = computed(() => {
  if (!currentMetricMeta.value) return null
  return resolveWidgetComponent(inferWidgetTypeFromResultKind(currentMetricMeta.value.result_kind))
})

let previewTimer: number | undefined

async function runPreview() {
  if (!props.open) return
  previewLoading.value = true
  previewError.value = null
  try {
    previewResult.value = await analyticsApi.preview({
      metric: selectedMetric.value,
      use_global_filters: useGlobalFilters.value,
      filters: { ...filters },
    })
  } catch (err) {
    previewError.value = err instanceof ApiError ? err.message : 'Erro ao gerar pré-visualização.'
  } finally {
    previewLoading.value = false
  }
}

function schedulePreview() {
  window.clearTimeout(previewTimer)
  previewTimer = window.setTimeout(() => {
    void runPreview()
  }, 180)
}

watch(
  () => [props.open, props.editing] as const,
  ([isOpen]) => {
    if (!isOpen) return
    formError.value = null

    if (props.editing) {
      title.value = props.editing.title
      titleTouched.value = true
      selectedMetric.value = props.editing.data_config.metric
      useGlobalFilters.value = props.editing.data_config.use_global_filters
      Object.assign(filters, createDefaultFilter(props.editing.data_config.filters))
      Object.assign(visual, props.editing.visual_config)
    } else {
      const firstMeta = props.metrics.find((m) => m.id === 'expense_by_category') ?? props.metrics[0]
      selectedMetric.value = firstMeta?.id ?? 'balance_total'
      title.value = firstMeta?.label ?? 'Novo Widget'
      titleTouched.value = false
      useGlobalFilters.value = true
      Object.assign(filters, createDefaultFilter())
      visual.chart_type = firstMeta?.supported_chart_types[0] ?? 'kpi'
      visual.show_legend = true
      visual.palette = 'default'
    }

    void runPreview()
  },
)

watch(selectedMetric, (nextId) => {
  const meta = props.metrics.find((m) => m.id === nextId)
  if (!meta) return
  if (!titleTouched.value && !props.editing) {
    title.value = meta.label
  }
  if (!meta.supported_chart_types.includes(visual.chart_type)) {
    visual.chart_type = meta.supported_chart_types[0] ?? 'bar'
  }
  schedulePreview()
})

watch(
  () => [
    useGlobalFilters.value,
    filters.date_preset,
    filters.date_from,
    filters.date_to,
    filters.account_ids.join(','),
    filters.category_ids.join(','),
    filters.include_pending,
    filters.group_by,
    filters.limit,
  ],
  () => {
    if (props.open) schedulePreview()
  },
)

function toggleId(list: number[], id: number) {
  const idx = list.indexOf(id)
  if (idx === -1) list.push(id)
  else list.splice(idx, 1)
}

async function handleSubmit() {
  formError.value = null
  if (!title.value.trim()) {
    formError.value = 'Informe um título para o widget.'
    return
  }
  if (filters.date_preset === 'custom' && (!filters.date_from || !filters.date_to)) {
    formError.value = 'Informe as datas inicial e final para o período personalizado.'
    return
  }

  const meta = currentMetricMeta.value
  if (!meta) return

  const widgetType = inferWidgetTypeFromResultKind(meta.result_kind)
  saving.value = true
  try {
    const dataConfig = {
      metric: selectedMetric.value,
      use_global_filters: useGlobalFilters.value,
      filters: { ...filters },
    }
    const visualConfig = { ...visual }

    if (props.editing) {
      const updated = await dashboardsApi.updateWidget(props.editing.id, {
        title: title.value.trim(),
        widget_type: widgetType,
        data_config: dataConfig,
        visual_config: visualConfig,
      })
      emit('saved', updated, false)
    } else {
      const created = await dashboardsApi.addWidget(props.dashboardId, {
        title: title.value.trim(),
        widget_type: widgetType,
        layout: defaultLayoutForWidget(widgetType),
        data_config: dataConfig,
        visual_config: visualConfig,
        sort_order: props.nextSortOrder,
      })
      emit('saved', created, true)
    }
    emit('close')
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Erro ao salvar widget.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <BaseModal
    :open="open"
    :title="editing ? 'Configurar widget' : 'Adicionar widget ao painel'"
    max-width-class="max-w-4xl"
    @close="emit('close')"
  >
    <form class="grid gap-6 lg:grid-cols-2" @submit.prevent="handleSubmit">
      <div class="space-y-4">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Título do card</label>
          <input
            v-model="title"
            type="text"
            maxlength="120"
            required
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            @input="titleTouched = true"
          />
        </div>

        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">
            Indicador ou métrica
          </label>
          <select
            v-model="selectedMetric"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          >
            <option v-for="m in metrics" :key="m.id" :value="m.id">
              {{ m.label }}
            </option>
          </select>
          <p v-if="currentMetricMeta" class="mt-1 text-xs text-[#596070]">
            {{ currentMetricMeta.description }}
          </p>
        </div>

        <div v-if="currentMetricMeta" class="grid grid-cols-2 gap-3">
          <div>
            <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Visualização</label>
            <select
              v-model="visual.chart_type"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            >
              <option
                v-for="ct in currentMetricMeta.supported_chart_types"
                :key="ct"
                :value="ct"
              >
                {{ CHART_TYPE_LABELS[ct] ?? ct }}
              </option>
            </select>
          </div>

          <div v-if="currentMetricMeta.supports_group_by">
            <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Agrupamento</label>
            <select
              v-model="filters.group_by"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            >
              <option value="month">Mensal</option>
              <option value="day">Diário</option>
            </select>
          </div>

          <div v-else-if="currentMetricMeta.result_kind === 'table'">
            <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Qtd. de linhas</label>
            <input
              v-model.number="filters.limit"
              type="number"
              min="1"
              max="50"
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        <div class="space-y-3 rounded-xl border border-[#DFE3EA] bg-[#FAFBFD] p-3.5">
          <div class="flex items-center justify-between">
            <span class="text-xs font-semibold uppercase tracking-wider text-[#596070]">
              Filtros do widget
            </span>
            <label class="flex cursor-pointer items-center gap-2 text-xs text-[#12151C]">
              <input v-model="useGlobalFilters" type="checkbox" class="rounded border-[#DFE3EA]" />
              Herdar filtros do painel
            </label>
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="mb-1 block text-[11px] font-medium text-[#596070]">Período</label>
              <select
                v-model="filters.date_preset"
                class="w-full rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs text-[#12151C]"
              >
                <option value="current_month">Mês atual</option>
                <option value="last_30_days">Últimos 30 dias</option>
                <option value="last_90_days">Últimos 90 dias</option>
                <option value="current_year">Ano atual</option>
                <option value="all_time">Todo período</option>
                <option value="custom">Personalizado</option>
              </select>
            </div>

            <div class="flex items-end pb-1">
              <label class="flex cursor-pointer items-center gap-2 text-xs text-[#12151C]">
                <input v-model="filters.include_pending" type="checkbox" class="rounded border-[#DFE3EA]" />
                Incluir pendentes
              </label>
            </div>
          </div>

          <div v-if="filters.date_preset === 'custom'" class="grid grid-cols-2 gap-3">
            <div>
              <label class="mb-1 block text-[11px] font-medium text-[#596070]">De</label>
              <input
                v-model="filters.date_from"
                type="date"
                class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs text-[#12151C]"
              />
            </div>
            <div>
              <label class="mb-1 block text-[11px] font-medium text-[#596070]">Até</label>
              <input
                v-model="filters.date_to"
                type="date"
                class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs text-[#12151C]"
              />
            </div>
          </div>

          <div v-if="financeStore.activeAccounts.length">
            <p class="mb-1 text-[11px] font-medium text-[#596070]">
              Contas específicas (vazio exibe todas)
            </p>
            <div class="flex flex-wrap gap-1.5">
              <button
                v-for="acc in financeStore.activeAccounts"
                :key="acc.id"
                type="button"
                class="rounded-lg border px-2 py-1 text-[11px] font-medium transition-colors"
                :class="
                  filters.account_ids.includes(acc.id)
                    ? 'border-[#1C3294] bg-[#1C3294]/10 text-[#1C3294]'
                    : 'border-[#DFE3EA] bg-white text-[#596070] hover:border-[#596070]'
                "
                @click="toggleId(filters.account_ids, acc.id)"
              >
                {{ acc.name }}
              </button>
            </div>
          </div>

          <label
            v-if="currentMetricMeta?.result_kind === 'breakdown' || currentMetricMeta?.result_kind === 'time_series'"
            class="flex cursor-pointer items-center gap-2 text-xs text-[#12151C]"
          >
            <input v-model="visual.show_legend" type="checkbox" class="rounded border-[#DFE3EA]" />
            Mostrar legenda do gráfico
          </label>
        </div>
      </div>

      <div class="flex flex-col justify-between gap-4">
        <div class="flex flex-1 flex-col rounded-xl border border-[#DFE3EA] bg-[#FAFBFD] p-4">
          <div class="mb-3 flex items-center justify-between border-b border-[#DFE3EA] pb-2">
            <span class="text-xs font-semibold uppercase tracking-wider text-[#596070]">
              Pré-visualização
            </span>
            <span v-if="previewLoading" class="text-[11px] font-medium text-[#1C3294]">
              Atualizando...
            </span>
          </div>

          <div class="min-h-[240px] flex-1">
            <p v-if="previewError" class="text-xs text-[#B93131]">{{ previewError }}</p>
            <component
              :is="previewComponent"
              v-else-if="previewComponent && previewResult"
              :result="previewResult"
              :visual-config="visual"
              :widget-title="title"
            />
          </div>
        </div>

        <p
          v-if="formError"
          class="rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-3 py-2 text-xs text-[#B93131]"
        >
          {{ formError }}
        </p>

        <div class="flex justify-end gap-2.5">
          <button
            type="button"
            class="rounded-lg border border-[#DFE3EA] bg-white px-4 py-2 text-sm font-medium text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
            @click="emit('close')"
          >
            Cancelar
          </button>
          <button
            type="submit"
            :disabled="saving"
            class="rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573] disabled:opacity-50"
          >
            {{ saving ? 'Salvando...' : editing ? 'Salvar widget' : 'Adicionar ao painel' }}
          </button>
        </div>
      </div>
    </form>
  </BaseModal>
</template>
