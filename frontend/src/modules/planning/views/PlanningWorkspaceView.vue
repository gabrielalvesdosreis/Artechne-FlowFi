<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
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

async function refreshPlanning() {
  await Promise.all([
    planningStore.refreshAll(billingMonth.value),
    cardsStore.loadCards(false),
  ])
  workspaceStore.notifyDataChanged()
}

watch(
  () => workspaceStore.dataVersion,
  () => {
    void planningStore.refreshAll(billingMonth.value)
  },
)

onMounted(async () => {
  if (!financeStore.accounts.length) {
    await financeStore.loadMetadata()
  }
  await Promise.all([
    planningStore.refreshAll(billingMonth.value),
    cardsStore.activeCards.length ? Promise.resolve() : cardsStore.loadCards(false),
  ])
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-wrap items-end justify-between gap-4 border-b border-[#DFE3EA] pb-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight text-[#12151C]">
          Salário, Gastos Mensais e Previsão de Investimentos
        </h1>
        <p class="mt-1 text-sm text-[#596070]">
          Configure salário, faturamentos externos, contas em boleto ou cartão com cores próprias e
          veja quanto manter reservado ao receber.
        </p>
      </div>

      <label class="flex items-center gap-2 text-xs font-semibold text-[#596070]">
        <span>Competência:</span>
        <input
          v-model="billingMonth"
          type="month"
          class="font-mono-num rounded-lg border border-[#DFE3EA] bg-white px-3 py-1.5 text-sm text-[#12151C] focus:border-[#1C3294] focus:outline-none"
          @change="refreshPlanning"
        />
      </label>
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

    <CommitmentsManager
      :commitments="planningStore.commitments"
      :billing-month="billingMonth"
      @updated="refreshPlanning"
    />

    <RevenuesManager
      :revenues="planningStore.revenues"
      @updated="refreshPlanning"
    />
  </div>
</template>
