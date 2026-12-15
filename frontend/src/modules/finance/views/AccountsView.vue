<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Archive, ArchiveRestore, Pencil, Plus, Trash2, Wallet } from '@lucide/vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
import { centsToInputValue, formatCentsToBRL, parseBRLInputToCents } from '@/shared/utils/money'
import { accountsApi } from '../api'
import { useFinanceStore } from '../stores/financeStore'
import type { Account, AccountType } from '../types'

const financeStore = useFinanceStore()

const showArchived = ref(false)
const modalOpen = ref(false)
const editing = ref<Account | null>(null)
const actionError = ref<string | null>(null)

const name = ref('')
const type = ref<AccountType>('checking')
const initialBalanceInput = ref('0,00')
const color = ref('#1C3294')
const saving = ref(false)
const formError = ref<string | null>(null)

const COLOR_PRESETS = ['#1C3294', '#157A4B', '#B45309', '#371A86', '#0F766E', '#475569']

const ACCOUNT_TYPE_LABELS: Record<AccountType, string> = {
  checking: 'Conta Corrente',
  cash: 'Carteira e Dinheiro',
  savings: 'Poupança',
  investment: 'Investimentos',
}

const visibleAccounts = computed(() =>
  showArchived.value ? financeStore.accounts : financeStore.activeAccounts,
)

onMounted(() => {
  if (!financeStore.accounts.length) {
    void financeStore.loadMetadata()
  }
})

function openCreateModal() {
  editing.value = null
  name.value = ''
  type.value = 'checking'
  initialBalanceInput.value = '0,00'
  color.value = '#1C3294'
  formError.value = null
  modalOpen.value = true
}

function openEditModal(account: Account) {
  editing.value = account
  name.value = account.name
  type.value = account.type
  initialBalanceInput.value = centsToInputValue(account.initial_balance_cents)
  color.value = account.color
  formError.value = null
  modalOpen.value = true
}

async function handleSave() {
  formError.value = null
  if (!name.value.trim()) {
    formError.value = 'Informe o nome da conta.'
    return
  }
  const initialCents = parseBRLInputToCents(initialBalanceInput.value, true)
  if (initialCents === null) {
    formError.value = 'Informe um saldo inicial válido (ex.: 1.000,00 ou 0,00).'
    return
  }

  saving.value = true
  try {
    if (editing.value) {
      await accountsApi.update(editing.value.id, {
        name: name.value.trim(),
        type: type.value,
        initial_balance_cents: initialCents,
        color: color.value,
      })
    } else {
      await accountsApi.create({
        name: name.value.trim(),
        type: type.value,
        initial_balance_cents: initialCents,
        color: color.value,
      })
    }
    await financeStore.refreshAccounts(true)
    modalOpen.value = false
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Falha ao salvar conta.'
  } finally {
    saving.value = false
  }
}

async function toggleArchive(account: Account) {
  actionError.value = null
  try {
    await accountsApi.update(account.id, { is_archived: !account.is_archived })
    await financeStore.refreshAccounts(true)
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao atualizar conta.'
  }
}

async function handleDelete(account: Account) {
  actionError.value = null
  if (!window.confirm(`Excluir a conta "${account.name}"?`)) return
  try {
    await accountsApi.remove(account.id)
    await financeStore.refreshAccounts(true)
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao excluir conta.'
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-wrap items-end justify-between gap-4 border-b border-[#DFE3EA] pb-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight text-[#12151C]">Contas</h1>
        <p class="mt-1 text-sm text-[#596070]">
          Saldos reais e projetados calculados a partir dos lançamentos efetivados e pendentes.
        </p>
      </div>
      <div class="flex items-center gap-4">
        <label class="flex cursor-pointer items-center gap-2 text-sm text-[#596070]">
          <input
            v-model="showArchived"
            type="checkbox"
            class="h-4 w-4 rounded border-[#DFE3EA]"
          />
          Mostrar arquivadas
        </label>
        <button
          type="button"
          class="inline-flex items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#142573]"
          @click="openCreateModal"
        >
          <Plus class="h-4 w-4" :stroke-width="2" />
          Nova conta
        </button>
      </div>
    </div>

    <div
      class="grid grid-cols-1 divide-y divide-[#DFE3EA] border-y border-[#DFE3EA] bg-white/60 sm:grid-cols-4 sm:divide-x sm:divide-y-0"
    >
      <div class="px-5 py-4 sm:col-span-2">
        <p class="text-xs font-semibold uppercase tracking-wider text-[#596070]">
          Saldo atual consolidado
        </p>
        <p
          class="font-mono-num mt-1.5 text-2xl font-bold"
          :class="
            financeStore.totalCurrentBalanceCents >= 0 ? 'text-[#12151C]' : 'text-[#B93131]'
          "
        >
          {{ formatCentsToBRL(financeStore.totalCurrentBalanceCents) }}
        </p>
      </div>
      <div class="px-5 py-4">
        <p class="text-xs font-semibold uppercase tracking-wider text-[#596070]">
          Saldo projetado
        </p>
        <p class="font-mono-num mt-1.5 text-xl font-bold text-[#12151C]">
          {{ formatCentsToBRL(financeStore.totalProjectedBalanceCents) }}
        </p>
      </div>
      <div class="px-5 py-4">
        <p class="text-xs font-semibold uppercase tracking-wider text-[#596070]">Contas ativas</p>
        <p class="font-mono-num mt-1.5 text-xl font-bold text-[#12151C]">
          {{ financeStore.activeAccounts.length }}
        </p>
      </div>
    </div>

    <p
      v-if="actionError"
      class="rounded-lg border border-[#A16207]/30 bg-[#A16207]/10 px-4 py-3 text-sm text-[#A16207]"
    >
      {{ actionError }}
    </p>

    <EmptyState
      v-if="visibleAccounts.length === 0"
      :icon="Wallet"
      title="Nenhuma conta cadastrada"
      description="Crie sua primeira conta bancária ou carteira para iniciar o controle financeiro."
    >
      <template #action>
        <button
          type="button"
          class="inline-flex items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
          @click="openCreateModal"
        >
          <Plus class="h-4 w-4" :stroke-width="2" />
          Criar primeira conta
        </button>
      </template>
    </EmptyState>

    <div v-else class="grid gap-4 md:grid-cols-2">
      <article
        v-for="account in visibleAccounts"
        :key="account.id"
        class="surface-card flex flex-col justify-between rounded-2xl p-5 transition-colors"
        :class="{ 'opacity-60': account.is_archived }"
      >
        <div class="flex items-start justify-between gap-3">
          <div class="flex items-start gap-3">
            <span
              class="mt-1.5 h-3 w-3 shrink-0 rounded-full"
              :style="{ backgroundColor: account.color }"
            />
            <div>
              <span class="text-xs font-medium text-[#596070]">
                {{ ACCOUNT_TYPE_LABELS[account.type] }}
              </span>
              <h2 class="mt-0.5 flex items-center gap-2 text-base font-bold text-[#12151C]">
                {{ account.name }}
                <span
                  v-if="account.is_archived"
                  class="rounded-md bg-[#ECEDF1] px-2 py-0.5 text-[11px] font-medium text-[#596070]"
                >
                  Arquivada
                </span>
              </h2>
            </div>
          </div>

          <div class="flex items-center gap-1">
            <button
              type="button"
              class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
              aria-label="Editar conta"
              title="Editar"
              @click="openEditModal(account)"
            >
              <Pencil class="h-4 w-4" :stroke-width="1.8" />
            </button>
            <button
              type="button"
              class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
              :aria-label="account.is_archived ? 'Desarquivar conta' : 'Arquivar conta'"
              :title="account.is_archived ? 'Desarquivar' : 'Arquivar'"
              @click="toggleArchive(account)"
            >
              <ArchiveRestore v-if="account.is_archived" class="h-4 w-4" :stroke-width="1.8" />
              <Archive v-else class="h-4 w-4" :stroke-width="1.8" />
            </button>
            <button
              type="button"
              class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
              aria-label="Excluir conta"
              title="Excluir"
              @click="handleDelete(account)"
            >
              <Trash2 class="h-4 w-4" :stroke-width="1.8" />
            </button>
          </div>
        </div>

        <div class="mt-5 flex items-baseline justify-between border-t border-[#ECEDF1] pt-3.5">
          <div>
            <p class="text-[11px] font-medium uppercase tracking-wider text-[#596070]">
              Saldo atual
            </p>
            <p
              class="font-mono-num mt-0.5 text-xl font-bold"
              :class="account.current_balance_cents >= 0 ? 'text-[#12151C]' : 'text-[#B93131]'"
            >
              {{ formatCentsToBRL(account.current_balance_cents, account.currency) }}
            </p>
          </div>

          <div class="text-right text-xs text-[#596070]">
            <p class="font-mono-num">
              Inicial: {{ formatCentsToBRL(account.initial_balance_cents) }}
            </p>
            <p
              v-if="account.projected_balance_cents !== account.current_balance_cents"
              class="font-mono-num mt-0.5 font-medium text-[#1C3294]"
            >
              Projetado: {{ formatCentsToBRL(account.projected_balance_cents) }}
            </p>
          </div>
        </div>
      </article>
    </div>

    <BaseModal
      :open="modalOpen"
      :title="editing ? 'Editar conta' : 'Nova conta'"
      @close="modalOpen = false"
    >
      <form class="space-y-4" @submit.prevent="handleSave">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Nome da conta</label>
          <input
            v-model="name"
            type="text"
            maxlength="120"
            required
            placeholder="Ex.: Conta Corrente, Carteira, Reserva"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          />
        </div>

        <div class="grid grid-cols-2 gap-4">
          <div>
            <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Tipo</label>
            <select
              v-model="type"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            >
              <option value="checking">Conta Corrente</option>
              <option value="cash">Carteira e Dinheiro</option>
              <option value="savings">Poupança</option>
              <option value="investment">Investimentos</option>
            </select>
          </div>
          <div>
            <label class="mb-1.5 block text-xs font-semibold text-[#596070]">
              Saldo inicial (R$)
            </label>
            <input
              v-model="initialBalanceInput"
              type="text"
              inputmode="decimal"
              required
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Cor identificadora</label>
          <div class="flex items-center gap-2">
            <button
              v-for="preset in COLOR_PRESETS"
              :key="preset"
              type="button"
              class="h-7 w-7 rounded-full transition"
              :class="color === preset ? 'ring-2 ring-[#1C3294] ring-offset-2 ring-offset-white' : ''"
              :style="{ backgroundColor: preset }"
              @click="color = preset"
            />
            <input
              v-model="color"
              type="text"
              maxlength="7"
              class="font-mono-num ml-auto w-24 rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-2.5 py-1 text-xs text-[#12151C]"
            />
          </div>
        </div>

        <p
          v-if="formError"
          class="rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-3.5 py-2 text-sm text-[#B93131]"
        >
          {{ formError }}
        </p>

        <div class="flex justify-end gap-2.5 pt-2">
          <button
            type="button"
            class="rounded-lg border border-[#DFE3EA] bg-white px-4 py-2 text-sm font-medium text-[#596070] hover:bg-[#ECEDF1]"
            @click="modalOpen = false"
          >
            Cancelar
          </button>
          <button
            type="submit"
            :disabled="saving"
            class="rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573] disabled:opacity-50"
          >
            {{ saving ? 'Salvando...' : editing ? 'Salvar' : 'Criar conta' }}
          </button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>
