<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import {
  Filter,
  GripVertical,
  RefreshCw,
  SlidersHorizontal,
  Trash2,
} from '@lucide/vue'
import { ApiError } from '@/shared/api/client'
import { dashboardsApi } from '../api'
import {
  createDefaultFilter,
  type AnalyticsFilter,
  type DashboardWidget,
  type DatePreset,
  type MetricResult,
} from '../types'
import { resolveWidgetComponent } from './WidgetRegistry'

interface Props {
  widget: DashboardWidget
  editMode: boolean
  globalFilterVersion: number
}

const props = defineProps<Props>()

const emit = defineEmits<{
  edit: [widget: DashboardWidget]
  remove: [widget: DashboardWidget]
}>()

const loading = ref(false)
const error = ref<string | null>(null)
const result = ref<MetricResult | null>(null)
const quickFilterOpen = ref(false)
const runtimeOverride = ref<AnalyticsFilter | null>(null)

const widgetComponent = computed(() => resolveWidgetComponent(props.widget.widget_type))

const hasCustomOrOverrideFilter = computed(
  () => runtimeOverride.value !== null || !props.widget.data_config.use_global_filters,
)

const activePresetLabel = computed(() => {
  const preset =
    runtimeOverride.value?.date_preset ?? props.widget.data_config.filters.date_preset
  const map: Record<DatePreset, string> = {
    current_month: 'Mês atual',
    last_30_days: '30 dias',
    last_90_days: '90 dias',
    current_year: 'Ano atual',
    all_time: 'Todo período',
    custom: 'Personalizado',
  }
  return map[preset] ?? preset
})

async function loadData() {
  loading.value = true
  error.value = null
  try {
    result.value = await dashboardsApi.fetchWidgetData(props.widget.id, runtimeOverride.value)
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : 'Erro ao carregar dados do widget.'
  } finally {
    loading.value = false
  }
}

function applyQuickPreset(preset: DatePreset | 'inherit') {
  if (preset === 'inherit') {
    runtimeOverride.value = null
  } else {
    runtimeOverride.value = createDefaultFilter({
      ...props.widget.data_config.filters,
      date_preset: preset,
    })
  }
  quickFilterOpen.value = false
  void loadData()
}

onMounted(() => {
  void loadData()
})

watch(
  () => [props.widget.updated_at, props.widget.data_config] as const,
  () => {
    void loadData()
  },
  { deep: true },
)

watch(
  () => props.globalFilterVersion,
  () => {
    if (props.widget.data_config.use_global_filters && runtimeOverride.value === null) {
      void loadData()
    }
  },
)
</script>

<template>
  <section
    class="surface-card relative flex h-full flex-col rounded-2xl transition-colors"
    :class="editMode ? 'ring-2 ring-[#1C3294]/35' : ''"
  >
    <header class="flex items-center justify-between gap-2 border-b border-[#ECEDF1] px-4 py-2">
      <div class="flex min-w-0 items-center gap-2">
        <button
          v-if="editMode"
          type="button"
          class="widget-drag-handle cursor-grab rounded-lg p-1 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C] active:cursor-grabbing"
          aria-label="Arrastar widget"
          title="Arrastar widget"
        >
          <GripVertical class="h-4 w-4" :stroke-width="1.8" />
        </button>
        <h3 class="truncate text-sm font-semibold text-[#12151C]">{{ widget.title }}</h3>
        <span
          v-if="hasCustomOrOverrideFilter"
          class="shrink-0 rounded-md bg-[#ECEDF1] px-2 py-0.5 text-[10px] font-semibold text-[#596070]"
          :title="runtimeOverride ? 'Filtro temporário ativo neste widget' : 'Filtro individual próprio'"
        >
          {{ activePresetLabel }}
        </span>
      </div>

      <div class="relative flex shrink-0 items-center gap-1">
        <button
          type="button"
          class="rounded-lg p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
          :class="{ 'bg-[#1C3294]/10 text-[#1C3294]': runtimeOverride !== null }"
          aria-label="Filtro rápido do widget"
          title="Filtro rápido deste widget"
          @click="quickFilterOpen = !quickFilterOpen"
        >
          <Filter class="h-3.5 w-3.5" :stroke-width="1.8" />
        </button>

        <button
          type="button"
          class="rounded-lg p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
          aria-label="Atualizar widget"
          title="Atualizar widget"
          @click="loadData"
        >
          <RefreshCw
            class="h-3.5 w-3.5"
            :stroke-width="1.8"
            :class="{ 'animate-spin text-[#1C3294]': loading }"
          />
        </button>

        <template v-if="editMode">
          <button
            type="button"
            class="rounded-lg p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
            aria-label="Configurar widget"
            title="Configurar widget"
            @click="emit('edit', widget)"
          >
            <SlidersHorizontal class="h-3.5 w-3.5" :stroke-width="1.8" />
          </button>
          <button
            type="button"
            class="rounded-lg p-1.5 text-[#596070] transition-colors hover:bg-[#B93131]/10 hover:text-[#B93131]"
            aria-label="Remover widget"
            title="Remover widget"
            @click="emit('remove', widget)"
          >
            <Trash2 class="h-3.5 w-3.5" :stroke-width="1.8" />
          </button>
        </template>

        <div
          v-if="quickFilterOpen"
          class="surface-card absolute top-8 right-0 z-30 w-44 rounded-xl bg-white p-1.5"
        >
          <button
            v-for="opt in [
              { id: 'inherit' as const, label: 'Padrão do painel' },
              { id: 'current_month' as const, label: 'Mês atual' },
              { id: 'last_30_days' as const, label: 'Últimos 30 dias' },
              { id: 'last_90_days' as const, label: 'Últimos 90 dias' },
              { id: 'current_year' as const, label: 'Ano atual' },
              { id: 'all_time' as const, label: 'Todo período' },
            ]"
            :key="opt.id"
            type="button"
            class="block w-full rounded-lg px-2.5 py-1.5 text-left text-xs font-medium text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
            @click="applyQuickPreset(opt.id)"
          >
            {{ opt.label }}
          </button>
        </div>
      </div>
    </header>

    <div class="min-h-0 flex-1 overflow-hidden px-4 py-3">
      <div v-if="loading && !result" class="flex h-full items-center text-xs text-[#7B8292]">
        Carregando dados...
      </div>
      <div
        v-else-if="error"
        class="flex h-full flex-col items-start justify-center gap-2 text-xs text-[#B93131]"
      >
        <p>{{ error }}</p>
        <button
          type="button"
          class="rounded-lg border border-[#B93131]/30 px-2.5 py-1 text-[11px] font-semibold hover:bg-[#B93131]/10"
          @click="loadData"
        >
          Tentar novamente
        </button>
      </div>
      <component
        :is="widgetComponent"
        v-else-if="result"
        :result="result"
        :visual-config="widget.visual_config"
        :widget-title="widget.title"
      />
    </div>
  </section>
</template>
