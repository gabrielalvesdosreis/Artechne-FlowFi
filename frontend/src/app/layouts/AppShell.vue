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

const sectionTabs: Array<{
  id: WorkspaceSection
  label: string
  mobileLabel: string
  icon: typeof LayoutDashboard
}> = [
  { id: 'overview', label: 'Visão Geral', mobileLabel: 'Visão Geral', icon: LayoutDashboard },
  {
    id: 'planning',
    label: 'Salário, Gastos & Previsão',
    mobileLabel: 'Salário & Previsão',
    icon: Calculator,
  },
  { id: 'cards', label: 'Cartões & Faturas', mobileLabel: 'Cartões', icon: CreditCard },
  { id: 'transactions', label: 'Lançamentos', mobileLabel: 'Lançamentos', icon: ReceiptText },
]

onMounted(async () => {
  await Promise.all([
    financeStore.ensureMetadataLoaded(),
    planningStore.refreshAll(),
    cardsStore.loadCards(false),
  ])
})
</script>

<template>
  <div class="relative flex min-h-dvh flex-col bg-[#F4F5F7] text-[#12151C]">
    <div aria-hidden="true" class="canvas-grain pointer-events-none fixed inset-0 z-0" />

    <header class="sticky top-0 z-30 border-b border-[#DFE3EA] bg-[#FAFBFD]">
      <div
        class="mx-auto flex w-full max-w-[1840px] flex-col gap-2.5 px-3 py-2.5 sm:px-6 sm:py-3 lg:px-8 xl:flex-row xl:items-center xl:justify-between"
      >
        <div class="flex flex-col gap-2.5 lg:flex-row lg:items-center lg:justify-between xl:justify-start xl:gap-4">
          <div class="flex items-center justify-between gap-2">
            <div class="flex min-w-0 items-center gap-2.5">
              <button
                type="button"
                class="flex items-center gap-2.5 rounded-lg text-left"
                @click="workspaceStore.setSection('overview')"
              >
                <ArtechneLogo variant="duotone" size-class="h-9 w-9 shrink-0" />
                <div class="leading-tight">
                  <span class="block text-sm font-bold tracking-tight text-[#12151C]">Artechne</span>
                  <span class="block text-[11px] font-medium text-[#596070]">Organizze</span>
                </div>
              </button>

              <span
                class="shrink-0 rounded-md px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider"
                :class="
                  authStore.env === 'production'
                    ? 'bg-[#1C3294]/10 text-[#1C3294]'
                    : 'bg-[#ECEDF1] text-[#596070]'
                "
              >
                {{ authStore.env === 'production' ? 'Nuvem' : 'Local' }}
              </span>
            </div>

            <button
              v-if="authStore.authEnabled"
              type="button"
              class="inline-flex min-h-[36px] items-center gap-1 rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs font-medium text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C] lg:hidden"
              title="Encerrar sessão"
              @click="authStore.logout()"
            >
              <LogOut class="h-3.5 w-3.5" :stroke-width="1.8" />
              Sair
            </button>
          </div>

          <nav
            aria-label="Navegação principal"
            class="grid grid-cols-2 gap-1 rounded-xl bg-[#ECEDF1] p-1 sm:flex sm:flex-wrap sm:items-center"
          >
            <button
              v-for="tab in sectionTabs"
              :key="tab.id"
              type="button"
              class="inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-colors sm:min-h-0 sm:justify-start sm:px-3"
              :class="
                workspaceStore.activeSection === tab.id
                  ? 'bg-white text-[#1C3294] shadow-xs'
                  : 'text-[#596070] hover:text-[#12151C]'
              "
              @click="workspaceStore.setSection(tab.id)"
            >
              <component :is="tab.icon" class="h-3.5 w-3.5 shrink-0" :stroke-width="1.8" />
              <span class="truncate sm:hidden">{{ tab.mobileLabel }}</span>
              <span class="hidden sm:inline">{{ tab.label }}</span>
            </button>
          </nav>
        </div>

        <div class="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between xl:justify-end xl:gap-3">
          <div class="grid grid-cols-2 gap-2 rounded-xl border border-[#DFE3EA] bg-white px-3 py-2 sm:hidden">
            <div class="min-w-0">
              <span class="block text-[10px] font-semibold uppercase tracking-wider text-[#596070]">
                Saldo atual
              </span>
              <span
                class="font-mono-num block truncate text-xs font-bold"
                :class="
                  financeStore.totalCurrentBalanceCents >= 0 ? 'text-[#12151C]' : 'text-[#B93131]'
                "
              >
                {{ formatCentsToBRL(financeStore.totalCurrentBalanceCents) }}
              </span>
            </div>
            <div class="min-w-0 text-right">
              <span class="block text-[10px] font-semibold uppercase tracking-wider text-[#596070]">
                Investir no ciclo
              </span>
              <span class="font-mono-num block truncate text-xs font-bold text-[#157A4B]">
                {{
                  planningStore.overview
                    ? formatCentsToBRL(planningStore.overview.recommended_investment_cents)
                    : 'R$ 0,00'
                }}
              </span>
            </div>
          </div>

          <div class="hidden items-center gap-4 border-r border-[#DFE3EA] pr-3 sm:flex">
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

          <div class="grid grid-cols-3 gap-1.5 sm:flex sm:flex-wrap sm:items-center sm:gap-2">
            <button
              type="button"
              class="inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-2 py-1.5 text-xs font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1] sm:min-h-0 sm:px-2.5"
              @click="workspaceStore.openDrawer('accounts')"
            >
              <Wallet class="h-3.5 w-3.5 shrink-0 text-[#1C3294]" :stroke-width="1.8" />
              <span>Contas</span>
            </button>

            <button
              type="button"
              class="inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-2 py-1.5 text-xs font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1] sm:min-h-0 sm:px-2.5"
              @click="workspaceStore.openDrawer('categories')"
            >
              <FolderTree class="h-3.5 w-3.5 shrink-0 text-[#1C3294]" :stroke-width="1.8" />
              <span>Categorias</span>
            </button>

            <button
              type="button"
              class="inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-2 py-1.5 text-xs font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1] sm:min-h-0 sm:px-2.5"
              @click="workspaceStore.openDrawer('backups')"
            >
              <DatabaseBackup class="h-3.5 w-3.5 shrink-0 text-[#1C3294]" :stroke-width="1.8" />
              <span>Backups</span>
            </button>

            <button
              v-if="authStore.authEnabled"
              type="button"
              class="hidden items-center gap-1 rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs font-medium text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C] lg:inline-flex"
              title="Encerrar sessão"
              @click="authStore.logout()"
            >
              <LogOut class="h-3.5 w-3.5" :stroke-width="1.8" />
              Sair
            </button>
          </div>
        </div>
      </div>
    </header>

    <main class="relative z-10 flex-1 px-3 py-4 sm:px-6 sm:py-6 lg:px-8">
      <div class="mx-auto w-full max-w-[1840px]">
        <slot />
      </div>
    </main>
  </div>
</template>
