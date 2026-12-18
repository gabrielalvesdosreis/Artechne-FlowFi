<script setup lang="ts">
import { ArrowRight } from '@lucide/vue'
import { computed, defineAsyncComponent, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { formatCentsToBRL } from '@/shared/utils/money'
import BaseDrawer from '@/shared/components/BaseDrawer.vue'
import DashboardsView from '@/modules/dashboards/views/DashboardsView.vue'
import { usePlanningStore } from '@/modules/planning/planningStore'
import { useCardsStore } from '@/modules/cards/cardsStore'
import {
  useWorkspaceStore,
  type WorkspaceDrawer,
  type WorkspaceSection,
} from '../stores/workspaceStore'

const loadPlanningView = () => import('@/modules/planning/views/PlanningWorkspaceView.vue')
const loadCardsView = () => import('@/modules/cards/views/CardsWorkspaceView.vue')
const loadTransactionsView = () => import('@/modules/finance/views/TransactionsView.vue')
const loadAccountsView = () => import('@/modules/finance/views/AccountsView.vue')
const loadCategoriesView = () => import('@/modules/finance/views/CategoriesView.vue')
const loadBackupsView = () => import('@/modules/backups/views/BackupsView.vue')

const PlanningWorkspaceView = defineAsyncComponent(loadPlanningView)
const CardsWorkspaceView = defineAsyncComponent(loadCardsView)
const TransactionsView = defineAsyncComponent(loadTransactionsView)
const AccountsView = defineAsyncComponent(loadAccountsView)
const CategoriesView = defineAsyncComponent(loadCategoriesView)
const BackupsView = defineAsyncComponent(loadBackupsView)

const route = useRoute()
const workspaceStore = useWorkspaceStore()
const planningStore = usePlanningStore()
const cardsStore = useCardsStore()

watch(
  () => route.meta,
  (meta) => {
    if (meta.section) {
      workspaceStore.setSection(meta.section as WorkspaceSection)
    }
    if (meta.drawer) {
      workspaceStore.openDrawer(meta.drawer as Exclude<WorkspaceDrawer, null>)
    }
  },
  { immediate: true },
)

const activeSectionComponent = computed(() => {
  if (workspaceStore.activeSection === 'planning') return PlanningWorkspaceView
  if (workspaceStore.activeSection === 'cards') return CardsWorkspaceView
  if (workspaceStore.activeSection === 'transactions') return TransactionsView
  return DashboardsView
})

const totalOpenCardsCents = computed(() =>
  cardsStore.activeCards.reduce((acc, card) => acc + card.current_statement_cents, 0),
)

onMounted(() => {
  const prefetchChunks = () => {
    void loadPlanningView()
    void loadCardsView()
    void loadTransactionsView()
    void loadAccountsView()
    void loadCategoriesView()
    void loadBackupsView()
  }
  if (typeof window.requestIdleCallback === 'function') {
    window.requestIdleCallback(prefetchChunks, { timeout: 1500 })
  } else {
    globalThis.setTimeout(prefetchChunks, 600)
  }
})
</script>

<template>
  <div class="space-y-4 sm:space-y-5">
    <section
      v-if="workspaceStore.activeSection === 'overview' && planningStore.overview"
      class="surface-card flex flex-col gap-3 rounded-2xl p-4 sm:px-5 sm:py-3.5 lg:flex-row lg:items-center lg:justify-between"
    >
      <div class="flex flex-col gap-2.5 text-xs sm:flex-row sm:flex-wrap sm:items-center sm:gap-x-6 sm:gap-y-2">
        <div>
          <span class="block text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            Guardar no próximo salário
          </span>
          <span class="font-mono-num text-base font-bold text-[#12151C]">
            {{ formatCentsToBRL(planningStore.overview.recommended_reserve_to_hold_cents) }}
          </span>
        </div>

        <div class="hidden h-7 w-px bg-[#DFE3EA] sm:block" />

        <div class="flex flex-wrap items-center gap-x-4 gap-y-1.5">
          <span class="inline-flex items-center gap-1.5 text-[#596070]">
            <span class="h-2 w-2 shrink-0 rounded-sm bg-[#0284C7]" />
            <span>Boleto/Fixos:</span>
            <strong class="font-mono-num text-[#12151C]">
              {{ formatCentsToBRL(planningStore.overview.boleto_fixed_remaining_cents) }}
            </strong>
          </span>
          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-md px-1.5 py-0.5 text-[#596070] transition-colors hover:bg-[#ECEDF1]"
            @click="workspaceStore.setSection('cards')"
          >
            <span class="h-2 w-2 shrink-0 rounded-sm bg-[#820AD1]" />
            <span>
              Cartão{{ totalOpenCardsCents > planningStore.overview.credit_card_remaining_cents ? ' (próxima fatura)' : '' }}:
            </span>
            <strong class="font-mono-num text-[#6D28D9]">
              {{
                formatCentsToBRL(
                  Math.max(planningStore.overview.credit_card_remaining_cents, totalOpenCardsCents),
                )
              }}
            </strong>
          </button>
          <span class="inline-flex items-center gap-1.5 text-[#596070]">
            <span class="h-2 w-2 shrink-0 rounded-sm bg-[#157A4B]" />
            <span>Investir:</span>
            <strong class="font-mono-num text-[#157A4B]">
              {{ formatCentsToBRL(planningStore.overview.recommended_investment_cents) }}
            </strong>
          </span>
        </div>
      </div>

      <button
        type="button"
        class="inline-flex min-h-[40px] w-full items-center justify-center gap-1.5 rounded-lg bg-[#ECEDF1] px-3 py-1.5 text-xs font-semibold text-[#1C3294] transition-colors hover:bg-[#E2E5EC] sm:min-h-0 sm:w-auto sm:justify-start"
        @click="workspaceStore.setSection('planning')"
      >
        Gerenciar salário e gastos mensais
        <ArrowRight class="h-3.5 w-3.5 shrink-0" :stroke-width="2" />
      </button>
    </section>

    <Transition name="page-fade" mode="out-in">
      <KeepAlive>
        <component :is="activeSectionComponent" :key="workspaceStore.activeSection" />
      </KeepAlive>
    </Transition>

    <BaseDrawer
      :open="workspaceStore.activeDrawer === 'accounts'"
      title="Contas financeiras"
      subtitle="Saldos reais e projetados calculados a partir dos lançamentos efetivados e pendentes."
      @close="workspaceStore.closeDrawer()"
    >
      <AccountsView embedded />
    </BaseDrawer>

    <BaseDrawer
      :open="workspaceStore.activeDrawer === 'categories'"
      title="Categorias e subcategorias"
      subtitle="Organize receitas e despesas em até dois níveis com cores personalizadas."
      @close="workspaceStore.closeDrawer()"
    >
      <CategoriesView embedded />
    </BaseDrawer>

    <BaseDrawer
      :open="workspaceStore.activeDrawer === 'backups'"
      title="Backups e restauração"
      subtitle="Cópias locais do seu banco financeiro para proteção e recuperação rápida."
      @close="workspaceStore.closeDrawer()"
    >
      <BackupsView embedded />
    </BaseDrawer>
  </div>
</template>
