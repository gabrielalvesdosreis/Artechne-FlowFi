<script setup lang="ts">
import { DatabaseBackup, FolderTree, LayoutDashboard, LogOut, ReceiptText, Wallet } from '@lucide/vue'
import { onMounted } from 'vue'
import { useRoute } from 'vue-router'
import ArtechneLogo from '@/shared/components/ArtechneLogo.vue'
import { formatCentsToBRL } from '@/shared/utils/money'
import { useAuthStore } from '@/modules/auth/authStore'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'

const route = useRoute()
const authStore = useAuthStore()
const financeStore = useFinanceStore()

const navItems = [
  { label: 'Dashboards', to: '/', icon: LayoutDashboard },
  { label: 'Lançamentos', to: '/lancamentos', icon: ReceiptText },
  { label: 'Contas', to: '/contas', icon: Wallet },
  { label: 'Categorias', to: '/categorias', icon: FolderTree },
  { label: 'Backups', to: '/backups', icon: DatabaseBackup },
]

onMounted(() => {
  if (!financeStore.accounts.length) {
    void financeStore.loadMetadata()
  }
})
</script>

<template>
  <div class="relative flex h-dvh min-h-dvh overflow-hidden bg-[#F4F5F7] text-[#12151C]">
    <div aria-hidden="true" class="canvas-grain pointer-events-none fixed inset-0 z-0" />

    <aside
      class="relative z-10 flex w-60 shrink-0 flex-col border-r border-[#DFE3EA] bg-[#FAFBFD]"
    >
      <div class="flex items-center justify-between border-b border-[#DFE3EA] px-4 py-3.5">
        <RouterLink to="/" class="flex items-center gap-2.5 rounded-lg">
          <ArtechneLogo variant="duotone" size-class="h-7 w-9 shrink-0" />
          <div class="leading-tight">
            <span class="block text-sm font-bold tracking-tight text-[#12151C]">Artechne</span>
            <span class="block text-[11px] font-medium text-[#596070]">Organizze</span>
          </div>
        </RouterLink>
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
      </div>

      <nav aria-label="Navegação principal" class="flex-1 space-y-1 overflow-y-auto p-3">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors"
          :class="
            route.path === item.to
              ? 'bg-[#1C3294]/10 font-semibold text-[#1C3294]'
              : 'text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]'
          "
        >
          <component :is="item.icon" class="h-4 w-4 shrink-0" :stroke-width="1.8" />
          {{ item.label }}
        </RouterLink>
      </nav>

      <div class="shrink-0 border-t border-[#DFE3EA] bg-[#F4F5F7]/70 px-4 py-3.5">
        <div class="flex items-start justify-between gap-2">
          <div>
            <p class="text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
              Saldo consolidado
            </p>
            <p
              class="font-mono-num mt-1 text-lg font-bold"
              :class="
                financeStore.totalCurrentBalanceCents >= 0 ? 'text-[#12151C]' : 'text-[#B93131]'
              "
            >
              {{ formatCentsToBRL(financeStore.totalCurrentBalanceCents) }}
            </p>
          </div>
          <button
            v-if="authStore.authEnabled"
            type="button"
            class="inline-flex items-center gap-1 rounded-md border border-[#DFE3EA] bg-white px-2 py-1 text-[11px] font-medium text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
            title="Encerrar sessão"
            @click="authStore.logout()"
          >
            <LogOut class="h-3.5 w-3.5" :stroke-width="1.8" />
            Sair
          </button>
        </div>
      </div>
    </aside>

    <main class="relative z-10 flex-1 overflow-y-auto px-6 py-6 lg:px-9 lg:py-7">
      <div class="mx-auto max-w-[1280px]">
        <slot />
      </div>
    </main>
  </div>
</template>
