<script setup lang="ts">
import { onActivated, onDeactivated, onMounted, ref, watch } from 'vue'
import MonthPickerField from '@/shared/components/MonthPickerField.vue'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import { useCardsStore } from '@/modules/cards/cardsStore'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import CommitmentsManager from '../components/CommitmentsManager.vue'
import PlanningChartsPanel from '../components/PlanningChartsPanel.vue'
import RevenuesManager from '../components/RevenuesManager.vue'
import SalaryConfigCard from '../components/SalaryConfigCard.vue'
import { usePlanningStore } from '../planningStore'

const planningStore = usePlanningStore()
const financeStore = useFinanceStore()
const cardsStore = useCardsStore()
const workspaceStore = useWorkspaceStore()

const billingMonth = ref(new Date().toISOString().slice(0, 7))
const isActiveTab = ref(true)
let lastLoadedVersion = workspaceStore.sectionVersions.planning

async function loadCurrentPlanning() {
  await planningStore.refreshAll(billingMonth.value)
  lastLoadedVersion = workspaceStore.sectionVersions.planning
}

async function refreshPlanning() {
  await Promise.all([
    planningStore.refreshAll(billingMonth.value),
    cardsStore.loadCards(false),
  ])
  lastLoadedVersion = workspaceStore.sectionVersions.planning
  workspaceStore.markDirty(['overview', 'cards', 'transactions'], 'planning')
}

watch(
  () => workspaceStore.sectionVersions.planning,
  (nextVer) => {
    if (isActiveTab.value && nextVer !== lastLoadedVersion) {
      void loadCurrentPlanning()
    }
  },
)

onActivated(() => {
  isActiveTab.value = true
  if (workspaceStore.sectionVersions.planning !== lastLoadedVersion) {
    void loadCurrentPlanning()
  }
})

onDeactivated(() => {
  isActiveTab.value = false
})

onMounted(async () => {
  await financeStore.ensureMetadataLoaded()
  await Promise.all([
    loadCurrentPlanning(),
    cardsStore.cards.length ? Promise.resolve() : cardsStore.loadCards(false),
  ])
})
</script>

<template>
  <div class="space-y-5 sm:space-y-6">
    <div class="flex flex-col gap-3 border-b border-[#DFE3EA] pb-4 sm:flex-row sm:items-end sm:justify-between">
      <div class="min-w-0">
        <h1 class="break-words text-xl font-bold tracking-tight text-[#12151C] sm:text-2xl">
          Salário, Gastos Mensais e Previsão de Investimentos
        </h1>
        <p class="mt-1 text-sm text-[#596070]">
          Configure salário, faturamentos externos, contas em boleto ou cartão com cores próprias e
          veja quanto manter reservado ao receber.
        </p>
      </div>

      <div class="flex w-full items-center gap-2 sm:w-auto">
        <label class="shrink-0 text-xs font-semibold text-[#596070]">Competência:</label>
        <div class="min-w-0 flex-1 sm:w-48">
          <MonthPickerField
            v-model="billingMonth"
            aria-label="Competência do planejamento"
            @update:model-value="refreshPlanning"
          />
        </div>
      </div>
    </div>

    <p
      v-if="planningStore.error"
      class="rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-4 py-3 text-sm text-[#B93131]"
    >
      {{ planningStore.error }}
    </p>

    <SalaryConfigCard
      :salary="planningStore.overview?.salary ?? null"
      @updated="refreshPlanning"
    />

    <PlanningChartsPanel
      v-if="planningStore.overview"
      :overview="planningStore.overview"
    />

    <div class="grid grid-cols-1 gap-5 sm:gap-6 2xl:grid-cols-12 2xl:items-start">
      <div class="min-w-0 2xl:col-span-7">
        <CommitmentsManager
          :commitments="planningStore.commitments"
          :billing-month="billingMonth"
          @updated="refreshPlanning"
        />
      </div>

      <div class="min-w-0 2xl:col-span-5">
        <RevenuesManager
          :revenues="planningStore.revenues"
          @updated="refreshPlanning"
        />
      </div>
    </div>
  </div>
</template>
