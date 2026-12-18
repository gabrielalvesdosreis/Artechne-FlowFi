<script setup lang="ts">
import { computed, onActivated, onDeactivated, onMounted, ref, watch } from 'vue'
import {
  Check,
  Copy,
  Lock,
  Pencil,
  Plus,
  Star,
  Trash2,
  Unlock,
} from '@lucide/vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
import { useToastStore } from '@/shared/stores/toastStore'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { analyticsApi, dashboardsApi } from '../api'
import WidgetEditorModal from '../editor/WidgetEditorModal.vue'
import GridStackCanvas from '../engine/GridStackCanvas.vue'
import {
  createDefaultFilter,
  type Dashboard,
  type DashboardWidget,
  type DatePreset,
  type MetricMetadata,
  type WidgetLayoutPatchItem,
} from '../types'

const financeStore = useFinanceStore()
const workspaceStore = useWorkspaceStore()
const toastStore = useToastStore()

const isActiveTab = ref(true)
let lastAppliedOverviewVersion = workspaceStore.sectionVersions.overview

const dashboards = ref<Dashboard[]>([])
const activeDashboardId = ref<number | null>(null)
const metrics = ref<MetricMetadata[]>([])

const loading = ref(false)
const editMode = ref(false)
const globalFilterVersion = ref(0)
const statusMessage = ref<string | null>(null)
const errorMessage = ref<string | null>(null)

const widgetModalOpen = ref(false)
const editingWidget = ref<DashboardWidget | null>(null)

const dashModalOpen = ref(false)
const renamingDash = ref<Dashboard | null>(null)
const dashNameInput = ref('')
const dashDescInput = ref('')

const activeDashboard = computed(
  () => dashboards.value.find((d) => d.id === activeDashboardId.value) ?? dashboards.value[0] ?? null,
)

function flashStatus(message: string) {
  statusMessage.value = message
  toastStore.success(message)
  window.setTimeout(() => {
    if (statusMessage.value === message) statusMessage.value = null
  }, 2400)
}

async function loadInitial() {
  loading.value = true
  errorMessage.value = null
  try {
    const [dashList, metricList] = await Promise.all([
      dashboardsApi.list(),
      analyticsApi.listMetrics(),
      financeStore.ensureMetadataLoaded(),
    ])
    dashboards.value = dashList
    metrics.value = metricList
    const preferred = dashList.find((d) => d.is_default) ?? dashList[0]
    activeDashboardId.value = preferred?.id ?? null
    lastAppliedOverviewVersion = workspaceStore.sectionVersions.overview
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao carregar dashboards.'
  } finally {
    loading.value = false
  }
}

function replaceDashboardInList(updated: Dashboard) {
  const idx = dashboards.value.findIndex((d) => d.id === updated.id)
  if (idx !== -1) dashboards.value[idx] = updated
}

async function handleLayoutChange(items: WidgetLayoutPatchItem[]) {
  if (!activeDashboard.value) return
  try {
    const updated = await dashboardsApi.saveLayout(activeDashboard.value.id, items)
    replaceDashboardInList(updated)
    flashStatus('Layout salvo')
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao salvar layout.'
  }
}

async function updateGlobalFilterPreset(preset: DatePreset) {
  if (!activeDashboard.value) return
  const nextFilters = createDefaultFilter({
    ...activeDashboard.value.global_filters,
    date_preset: preset,
  })
  try {
    const updated = await dashboardsApi.update(activeDashboard.value.id, {
      global_filters: nextFilters,
    })
    replaceDashboardInList(updated)
    globalFilterVersion.value += 1
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao atualizar filtro global.'
  }
}

async function toggleGlobalIncludePending() {
  if (!activeDashboard.value) return
  const nextFilters = createDefaultFilter({
    ...activeDashboard.value.global_filters,
    include_pending: !activeDashboard.value.global_filters.include_pending,
  })
  try {
    const updated = await dashboardsApi.update(activeDashboard.value.id, {
      global_filters: nextFilters,
    })
    replaceDashboardInList(updated)
    globalFilterVersion.value += 1
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao atualizar filtro global.'
  }
}

function openCreateWidget() {
  editingWidget.value = null
  widgetModalOpen.value = true
}

function openEditWidget(widget: DashboardWidget) {
  editingWidget.value = widget
  widgetModalOpen.value = true
}

function handleWidgetSaved(saved: DashboardWidget, isNew: boolean) {
  if (!activeDashboard.value) return
  if (isNew) {
    activeDashboard.value.widgets.push(saved)
    flashStatus('Widget adicionado')
  } else {
    const idx = activeDashboard.value.widgets.findIndex((w) => w.id === saved.id)
    if (idx !== -1) activeDashboard.value.widgets[idx] = saved
    flashStatus('Widget atualizado')
  }
}

async function handleRemoveWidget(widget: DashboardWidget) {
  if (!activeDashboard.value) return
  if (!window.confirm(`Remover o widget "${widget.title}" deste painel?`)) return
  try {
    await dashboardsApi.removeWidget(widget.id)
    activeDashboard.value.widgets = activeDashboard.value.widgets.filter((w) => w.id !== widget.id)
    flashStatus('Widget removido')
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao remover widget.'
  }
}

function openNewDashboardModal() {
  renamingDash.value = null
  dashNameInput.value = ''
  dashDescInput.value = ''
  dashModalOpen.value = true
}

function openRenameDashboardModal(dash: Dashboard) {
  renamingDash.value = dash
  dashNameInput.value = dash.name
  dashDescInput.value = dash.description ?? ''
  dashModalOpen.value = true
}

async function handleSaveDashboard() {
  if (!dashNameInput.value.trim()) return
  try {
    if (renamingDash.value) {
      const updated = await dashboardsApi.update(renamingDash.value.id, {
        name: dashNameInput.value.trim(),
        description: dashDescInput.value.trim() || null,
      })
      replaceDashboardInList(updated)
      flashStatus('Painel renomeado')
    } else {
      const created = await dashboardsApi.create({
        name: dashNameInput.value.trim(),
        description: dashDescInput.value.trim() || null,
      })
      dashboards.value.push(created)
      activeDashboardId.value = created.id
      editMode.value = true
      flashStatus('Novo painel criado')
    }
    dashModalOpen.value = false
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao salvar painel.'
  }
}

async function handleDuplicateDashboard() {
  if (!activeDashboard.value) return
  try {
    const copy = await dashboardsApi.duplicate(activeDashboard.value.id)
    dashboards.value.push(copy)
    activeDashboardId.value = copy.id
    flashStatus('Painel duplicado')
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao duplicar painel.'
  }
}

async function handleSetDefault() {
  if (!activeDashboard.value || activeDashboard.value.is_default) return
  try {
    const updated = await dashboardsApi.update(activeDashboard.value.id, { is_default: true })
    for (const d of dashboards.value) {
      d.is_default = d.id === updated.id
    }
    flashStatus('Definido como padrão')
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao definir padrão.'
  }
}

async function handleDeleteDashboard() {
  if (!activeDashboard.value) return
  if (!window.confirm(`Excluir o painel "${activeDashboard.value.name}"?`)) return
  try {
    const deletedId = activeDashboard.value.id
    await dashboardsApi.remove(deletedId)
    dashboards.value = await dashboardsApi.list()
    activeDashboardId.value =
      dashboards.value.find((d) => d.is_default)?.id ?? dashboards.value[0]?.id ?? null
    flashStatus('Painel excluído')
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao excluir painel.'
  }
}

watch(
  () => workspaceStore.sectionVersions.overview,
  (nextVer) => {
    if (isActiveTab.value && nextVer !== lastAppliedOverviewVersion) {
      lastAppliedOverviewVersion = nextVer
      globalFilterVersion.value += 1
    }
  },
)

onActivated(() => {
  isActiveTab.value = true
  if (workspaceStore.sectionVersions.overview !== lastAppliedOverviewVersion) {
    lastAppliedOverviewVersion = workspaceStore.sectionVersions.overview
    globalFilterVersion.value += 1
  }
})

onDeactivated(() => {
  isActiveTab.value = false
})

onMounted(() => {
  void loadInitial()
})
</script>

<template>
  <div class="space-y-4 sm:space-y-5">
    <div class="flex flex-col gap-3 border-b border-[#DFE3EA] pb-3.5 lg:flex-row lg:items-center lg:justify-between">
      <div class="flex flex-wrap items-center gap-1.5">
        <button
          v-for="dash in dashboards"
          :key="dash.id"
          type="button"
          class="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors"
          :class="
            activeDashboard?.id === dash.id
              ? 'bg-[#1C3294]/10 font-semibold text-[#1C3294]'
              : 'text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]'
          "
          @click="activeDashboardId = dash.id"
        >
          <Star
            v-if="dash.is_default"
            class="h-3.5 w-3.5 text-[#1C3294]"
            fill="currentColor"
          />
          {{ dash.name }}
        </button>

        <button
          type="button"
          class="inline-flex min-h-[36px] items-center gap-1 rounded-lg border border-dashed border-[#C7CEDB] px-2.5 py-1.5 text-xs font-medium text-[#596070] transition-colors hover:border-[#1C3294] hover:text-[#1C3294]"
          @click="openNewDashboardModal"
        >
          <Plus class="h-3.5 w-3.5" :stroke-width="1.8" />
          Novo painel
        </button>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <span
          v-if="statusMessage"
          class="inline-flex items-center gap-1 rounded-md bg-[#157A4B]/10 px-2.5 py-1 text-xs font-semibold text-[#157A4B]"
        >
          <Check class="h-3.5 w-3.5" :stroke-width="2" />
          {{ statusMessage }}
        </span>

        <button
          v-if="activeDashboard && activeDashboard.widgets.length > 0"
          type="button"
          class="inline-flex min-h-[40px] flex-1 items-center justify-center gap-2 rounded-lg border px-3.5 py-2 text-sm font-medium transition-colors sm:min-h-0 sm:flex-none"
          :class="
            editMode
              ? 'border-[#1C3294] bg-[#1C3294]/10 text-[#1C3294]'
              : 'border-[#DFE3EA] bg-white text-[#12151C] hover:bg-[#ECEDF1]'
          "
          @click="editMode = !editMode"
        >
          <Unlock v-if="editMode" class="h-4 w-4" :stroke-width="1.8" />
          <Lock v-else class="h-4 w-4" :stroke-width="1.8" />
          {{ editMode ? 'Concluir edição' : 'Editar layout' }}
        </button>

        <button
          v-if="activeDashboard && activeDashboard.widgets.length > 0"
          type="button"
          class="inline-flex min-h-[40px] flex-1 items-center justify-center gap-1.5 rounded-lg bg-[#1C3294] px-3.5 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#142573] sm:min-h-0 sm:flex-none"
          @click="openCreateWidget"
        >
          <Plus class="h-4 w-4" :stroke-width="2" />
          Adicionar widget
        </button>
      </div>
    </div>

    <div
      v-if="activeDashboard"
      class="flex flex-wrap items-center justify-between gap-3 px-0.5 sm:px-1"
    >
      <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
        <div class="flex items-center gap-2">
          <label for="global-period" class="text-xs font-semibold uppercase tracking-wider text-[#596070]">
            Período global
          </label>
          <select
            id="global-period"
            :value="activeDashboard.global_filters.date_preset"
            class="rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-base font-medium text-[#12151C] focus:border-[#1C3294] focus:outline-none sm:text-xs"
            @change="updateGlobalFilterPreset(($event.target as HTMLSelectElement).value as DatePreset)"
          >
            <option value="current_month">Mês atual</option>
            <option value="last_30_days">Últimos 30 dias</option>
            <option value="last_90_days">Últimos 90 dias</option>
            <option value="current_year">Ano atual</option>
            <option value="all_time">Todo período</option>
          </select>
        </div>

        <label class="flex cursor-pointer items-center gap-2 text-xs font-medium text-[#596070]">
          <input
            type="checkbox"
            :checked="activeDashboard.global_filters.include_pending"
            class="rounded border-[#DFE3EA]"
            @change="toggleGlobalIncludePending"
          />
          Incluir pendentes
        </label>
      </div>

      <div class="flex flex-wrap items-center gap-1">
        <button
          v-if="!activeDashboard.is_default"
          type="button"
          class="rounded-lg px-2.5 py-1 text-xs font-medium text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
          @click="handleSetDefault"
        >
          Definir como padrão
        </button>
        <button
          type="button"
          class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
          aria-label="Renomear painel"
          title="Renomear painel"
          @click="openRenameDashboardModal(activeDashboard)"
        >
          <Pencil class="h-4 w-4" :stroke-width="1.8" />
        </button>
        <button
          type="button"
          class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
          aria-label="Duplicar painel"
          title="Duplicar painel"
          @click="handleDuplicateDashboard"
        >
          <Copy class="h-4 w-4" :stroke-width="1.8" />
        </button>
        <button
          v-if="dashboards.length > 1"
          type="button"
          class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
          aria-label="Excluir painel"
          title="Excluir painel"
          @click="handleDeleteDashboard"
        >
          <Trash2 class="h-4 w-4" :stroke-width="1.8" />
        </button>
      </div>
    </div>

    <p
      v-if="errorMessage"
      class="rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-4 py-3 text-sm text-[#B93131]"
    >
      {{ errorMessage }}
    </p>

    <div v-if="loading" class="py-12 text-sm text-[#596070]">
      Carregando painéis...
    </div>

    <template v-else-if="activeDashboard">
      <EmptyState
        v-if="activeDashboard.widgets.length === 0"
        title="Nenhum widget neste painel"
        description="Adicione cartões KPI, gráficos interativos ou a lista de lançamentos recentes para montar sua visualização."
      >
        <template #action>
          <button
            type="button"
            class="inline-flex items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
            @click="openCreateWidget"
          >
            <Plus class="h-4 w-4" :stroke-width="2" />
            Adicionar primeiro widget
          </button>
        </template>
      </EmptyState>

      <GridStackCanvas
        v-else
        :key="activeDashboard.id"
        :widgets="activeDashboard.widgets"
        :edit-mode="editMode"
        :global-filter-version="globalFilterVersion"
        :cell-height="92"
        :margin="activeDashboard.grid_config.margin ?? 12"
        @layout-change="handleLayoutChange"
        @edit-widget="openEditWidget"
        @remove-widget="handleRemoveWidget"
      />
    </template>

    <EmptyState
      v-else-if="!errorMessage"
      title="Nenhum painel disponível"
      description="Crie um novo painel ou recarregue a lista para montar seus indicadores."
    >
      <template #action>
        <div class="flex flex-wrap items-center gap-2">
          <button
            type="button"
            class="inline-flex items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
            @click="openNewDashboardModal"
          >
            <Plus class="h-4 w-4" :stroke-width="2" />
            Criar painel
          </button>
          <button
            type="button"
            class="rounded-lg border border-[#DFE3EA] bg-white px-4 py-2 text-sm font-medium text-[#596070] hover:bg-[#ECEDF1]"
            @click="loadInitial"
          >
            Recarregar
          </button>
        </div>
      </template>
    </EmptyState>

    <WidgetEditorModal
      v-if="activeDashboard"
      :open="widgetModalOpen"
      :dashboard-id="activeDashboard.id"
      :metrics="metrics"
      :editing="editingWidget"
      :next-sort-order="activeDashboard.widgets.length"
      @close="widgetModalOpen = false"
      @saved="handleWidgetSaved"
    />

    <BaseModal
      :open="dashModalOpen"
      :title="renamingDash ? 'Renomear painel' : 'Novo painel'"
      @close="dashModalOpen = false"
    >
      <form class="space-y-4" @submit.prevent="handleSaveDashboard">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Nome do painel</label>
          <input
            v-model="dashNameInput"
            type="text"
            maxlength="120"
            required
            placeholder="Ex.: Controle Mensal, Investimentos"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          />
        </div>
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Descrição opcional</label>
          <input
            v-model="dashDescInput"
            type="text"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          />
        </div>
        <div class="flex justify-end gap-2.5 pt-2">
          <button
            type="button"
            class="rounded-lg border border-[#DFE3EA] bg-white px-4 py-2 text-sm font-medium text-[#596070] hover:bg-[#ECEDF1]"
            @click="dashModalOpen = false"
          >
            Cancelar
          </button>
          <button
            type="submit"
            class="rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
          >
            {{ renamingDash ? 'Salvar' : 'Criar painel' }}
          </button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>
