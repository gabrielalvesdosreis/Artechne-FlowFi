<script setup lang="ts">
import {
  Calculator,
  CreditCard,
  DatabaseBackup,
  FolderTree,
  LayoutDashboard,
  LogOut,
  ReceiptText,
  Wallet,
} from '@lucide/vue'
import { onMounted } from 'vue'
import ArtechneLogo from '@/shared/components/ArtechneLogo.vue'
import { formatCentsToBRL } from '@/shared/utils/money'
import { useAuthStore } from '@/modules/auth/authStore'
import { useCardsStore } from '@/modules/cards/cardsStore'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { usePlanningStore } from '@/modules/planning/planningStore'
import { useWorkspaceStore, type WorkspaceSection } from '../stores/workspaceStore'

const authStore = useAuthStore()
const cardsStore = useCardsStore()
const financeStore = useFinanceStore()
const planningStore = usePlanningStore()
const workspaceStore = useWorkspaceStore()

const sectionTabs: Array<{ id: WorkspaceSection; label: string; icon: typeof LayoutDashboard }> = [
  { id: 'overview', label: 'Visão Geral', icon: LayoutDashboard },
  { id: 'planning', label: 'Salário, Gastos & Previsão', icon: Calculator },
  { id: 'cards', label: 'Cartões & Faturas', icon: CreditCard },
  { id: 'transactions', label: 'Lançamentos', icon: ReceiptText },
]

onMounted(async () => {
  await Promise.all([
    financeStore.accounts.length ? Promise.resolve() : financeStore.loadMetadata(),
    planningStore.refreshAll(),
    cardsStore.loadCards(false),
  ])
})
</script>

<template>
  <div class="relative flex min-h-dvh flex-col bg-[#F4F5F7] text-[#12151C]">
    <div aria-hidden="true" class="canvas-grain pointer-events-none fixed inset-0 z-0" />

    <header
      class="sticky top-0 z-30 border-b border-[#DFE3EA] bg-[#FAFBFD]/95 backdrop-blur-sm"
    >
      <div
        class="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8"
      >
        <div class="flex flex-wrap items-center gap-4">
          <button
            type="button"
            class="flex items-center gap-2.5 rounded-lg text-left"
            @click="workspaceStore.setSection('overview')"
          >
            <ArtechneLogo variant="duotone" size-class="h-7 w-9 shrink-0" />
            <div class="leading-tight">
              <span class="block text-sm font-bold tracking-tight text-[#12151C]">Artechne</span>
              <span class="block text-[11px] font-medium text-[#596070]">Organizze</span>
            </div>
          </button>

          <span
            class="rounded-md px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider"
            :class="
              authStore.env === 'production'
                ? 'bg-[#1C3294]/10 text-[#1C3294]'
                : 'bg-[#ECEDF1] text-[#596070]'
            "
          >
            {{ authStore.env === 'production' ? 'Nuvem' : 'Local' }}
          </span>

          <nav aria-label="Navegação principal" class="flex flex-wrap items-center gap-1 rounded-xl bg-[#ECEDF1] p-1">
            <button
              v-for="tab in sectionTabs"
              :key="tab.id"
              type="button"
              class="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors"
              :class="
                workspaceStore.activeSection === tab.id
                  ? 'bg-white text-[#1C3294] shadow-xs'
                  : 'text-[#596070] hover:text-[#12151C]'
              "
              @click="workspaceStore.setSection(tab.id)"
            >
              <component :is="tab.icon" class="h-3.5 w-3.5" :stroke-width="1.8" />
              {{ tab.label }}
            </button>
          </nav>
        </div>

        <div class="flex flex-wrap items-center gap-2.5">
          <div class="hidden items-center gap-4 border-r border-[#DFE3EA] pr-3 xl:flex">
            <div class="text-right leading-tight">
              <span class="block text-[10px] font-semibold uppercase tracking-wider text-[#596070]">
                Saldo atual
              </span>
              <span
                class="font-mono-num text-xs font-bold"
                :class="
                  financeStore.totalCurrentBalanceCents >= 0 ? 'text-[#12151C]' : 'text-[#B93131]'
                "
              >
                {{ formatCentsToBRL(financeStore.totalCurrentBalanceCents) }}
              </span>
            </div>

            <div v-if="planningStore.overview" class="text-right leading-tight">
              <span class="block text-[10px] font-semibold uppercase tracking-wider text-[#596070]">
                Investir no ciclo
              </span>
              <span class="font-mono-num text-xs font-bold text-[#157A4B]">
                {{ formatCentsToBRL(planningStore.overview.recommended_investment_cents) }}
              </span>
            </div>
          </div>

          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1]"
            @click="workspaceStore.openDrawer('accounts')"
          >
            <Wallet class="h-3.5 w-3.5 text-[#1C3294]" :stroke-width="1.8" />
            Contas
          </button>

          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1]"
            @click="workspaceStore.openDrawer('categories')"
          >
            <FolderTree class="h-3.5 w-3.5 text-[#1C3294]" :stroke-width="1.8" />
            Categorias
          </button>

          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1]"
            @click="workspaceStore.openDrawer('backups')"
          >
            <DatabaseBackup class="h-3.5 w-3.5 text-[#1C3294]" :stroke-width="1.8" />
            Backups
          </button>

          <button
            v-if="authStore.authEnabled"
            type="button"
            class="inline-flex items-center gap-1 rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs font-medium text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
            title="Encerrar sessão"
            @click="authStore.logout()"
          >
            <LogOut class="h-3.5 w-3.5" :stroke-width="1.8" />
            Sair
          </button>
        </div>
      </div>
    </header>

    <main class="relative z-10 flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <div class="mx-auto max-w-[1400px]">
        <slot />
      </div>
    </main>
  </div>
</template>
