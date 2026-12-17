<script setup lang="ts">
import { ArrowRight } from '@lucide/vue'
import { defineAsyncComponent, watch } from 'vue'
import { useRoute } from 'vue-router'
import { formatCentsToBRL } from '@/shared/utils/money'
import BaseDrawer from '@/shared/components/BaseDrawer.vue'
import { usePlanningStore } from '@/modules/planning/planningStore'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import {
  useWorkspaceStore,
  type WorkspaceDrawer,
  type WorkspaceSection,
} from '../stores/workspaceStore'

const DashboardsView = defineAsyncComponent(
  () => import('@/modules/dashboards/views/DashboardsView.vue'),
)
const PlanningWorkspaceView = defineAsyncComponent(
  () => import('@/modules/planning/views/PlanningWorkspaceView.vue'),
)
const TransactionsView = defineAsyncComponent(
  () => import('@/modules/finance/views/TransactionsView.vue'),
)
const AccountsView = defineAsyncComponent(
  () => import('@/modules/finance/views/AccountsView.vue'),
)
const CategoriesView = defineAsyncComponent(
  () => import('@/modules/finance/views/CategoriesView.vue'),
)
const BackupsView = defineAsyncComponent(
  () => import('@/modules/backups/views/BackupsView.vue'),
)

const route = useRoute()
const workspaceStore = useWorkspaceStore()
const planningStore = usePlanningStore()
const financeStore = useFinanceStore()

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

async function handleDrawerClose() {
  workspaceStore.closeDrawer()
  await Promise.all([financeStore.loadMetadata(), planningStore.refreshAll()])
  workspaceStore.notifyDataChanged()
}
</script>

<template>
  <div class="space-y-5">
    <section
      v-if="workspaceStore.activeSection === 'overview' && planningStore.overview"
      class="surface-card flex flex-wrap items-center justify-between gap-4 rounded-2xl px-5 py-3.5"
    >
      <div class="flex flex-wrap items-center gap-x-6 gap-y-2 text-xs">
        <div>
          <span class="block text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            Guardar no próximo salário
          </span>
          <span class="font-mono-num text-base font-bold text-[#12151C]">
            {{ formatCentsToBRL(planningStore.overview.recommended_reserve_to_hold_cents) }}
          </span>
        </div>

        <div class="h-7 w-px bg-[#DFE3EA] hidden sm:block" />

        <div class="flex flex-wrap items-center gap-x-4 gap-y-1">
          <span class="inline-flex items-center gap-1.5 text-[#596070]">
            <span class="h-2 w-2 rounded-sm bg-[#0284C7]" />
            Boleto/Fixos:
            <strong class="font-mono-num text-[#12151C]">
              {{ formatCentsToBRL(planningStore.overview.boleto_fixed_remaining_cents) }}
            </strong>
          </span>
          <span class="inline-flex items-center gap-1.5 text-[#596070]">
            <span class="h-2 w-2 rounded-sm bg-[#820AD1]" />
            Cartão:
            <strong class="font-mono-num text-[#6D28D9]">
              {{ formatCentsToBRL(planningStore.overview.credit_card_remaining_cents) }}
            </strong>
          </span>
          <span class="inline-flex items-center gap-1.5 text-[#596070]">
            <span class="h-2 w-2 rounded-sm bg-[#157A4B]" />
            Investir:
            <strong class="font-mono-num text-[#157A4B]">
              {{ formatCentsToBRL(planningStore.overview.recommended_investment_cents) }}
            </strong>
          </span>
        </div>
      </div>

      <button
        type="button"
        class="inline-flex items-center gap-1.5 rounded-lg bg-[#ECEDF1] px-3 py-1.5 text-xs font-semibold text-[#1C3294] transition-colors hover:bg-[#E2E5EC]"
        @click="workspaceStore.setSection('planning')"
      >
        Gerenciar salário e gastos mensais
        <ArrowRight class="h-3.5 w-3.5" :stroke-width="2" />
      </button>
    </section>

    <DashboardsView v-if="workspaceStore.activeSection === 'overview'" />
    <PlanningWorkspaceView v-else-if="workspaceStore.activeSection === 'planning'" />
    <TransactionsView v-else />

    <BaseDrawer
      :open="workspaceStore.activeDrawer === 'accounts'"
      title="Contas financeiras"
      subtitle="Saldos reais e projetados calculados a partir dos lançamentos efetivados e pendentes."
      @close="handleDrawerClose"
    >
      <AccountsView embedded />
    </BaseDrawer>

    <BaseDrawer
      :open="workspaceStore.activeDrawer === 'categories'"
      title="Categorias e subcategorias"
      subtitle="Organize receitas e despesas em até dois níveis com cores personalizadas."
      @close="handleDrawerClose"
    >
      <CategoriesView embedded />
    </BaseDrawer>

    <BaseDrawer
      :open="workspaceStore.activeDrawer === 'backups'"
      title="Backups e restauração"
      subtitle="Snapshots consistentes do banco SQLite com validação de integridade."
      @close="handleDrawerClose"
    >
      <BackupsView embedded />
    </BaseDrawer>
  </div>
</template>
