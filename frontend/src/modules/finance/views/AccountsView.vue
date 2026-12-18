<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { Archive, ArchiveRestore, Pencil, Plus, Trash2, Wallet } from '@lucide/vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import ColorPalettePicker from '@/shared/components/ColorPalettePicker.vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
import { useToastStore } from '@/shared/stores/toastStore'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import { usePlanningStore } from '@/modules/planning/planningStore'
import { centsToInputValue, formatCentsToBRL, parseBRLInputToCents } from '@/shared/utils/money'
import { accountsApi } from '../api'
import { useFinanceStore } from '../stores/financeStore'
import type { Account, AccountType, OwnershipType } from '../types'

const props = withDefaults(defineProps<{ embedded?: boolean }>(), { embedded: false })
const financeStore = useFinanceStore()
const workspaceStore = useWorkspaceStore()
const planningStore = usePlanningStore()
const toastStore = useToastStore()

const showArchived = ref(false)
const ownershipFilter = ref<'all' | OwnershipType>('all')
const modalOpen = ref(false)
const editing = ref<Account | null>(null)
const actionError = ref<string | null>(null)

const name = ref('')
const type = ref<AccountType>('checking')
const ownershipType = ref<OwnershipType>('pf')
const initialBalanceInput = ref('0,00')
const color = ref('#1C3294')
const saving = ref(false)
const formError = ref<string | null>(null)

const ACCOUNT_TYPE_LABELS: Record<AccountType, string> = {
  checking: 'Conta Corrente',
  cash: 'Carteira e Dinheiro',
  savings: 'Poupança',
  investment: 'Investimentos',
}

const visibleAccounts = computed(() => {
  const base = showArchived.value ? financeStore.accounts : financeStore.activeAccounts
  if (ownershipFilter.value === 'all') return base
  return base.filter((acc) => acc.ownership_type === ownershipFilter.value)
})

function openCreateModal() {
  editing.value = null
  name.value = ''
  type.value = 'checking'
  ownershipType.value = ownershipFilter.value === 'pj' ? 'pj' : 'pf'
  initialBalanceInput.value = '0,00'
  color.value = '#1C3294'
  formError.value = null
  modalOpen.value = true
}

function openEditModal(account: Account) {
  editing.value = account
  name.value = account.name
  type.value = account.type
  ownershipType.value = account.ownership_type
  initialBalanceInput.value = centsToInputValue(account.initial_balance_cents)
  color.value = account.color
  formError.value = null
  modalOpen.value = true
}

let lastHandledTrigger = 0
watch(
  () => workspaceStore.accountCreateTrigger,
  (trigger) => {
    if (trigger > lastHandledTrigger) {
      lastHandledTrigger = trigger
      openCreateModal()
    }
  },
  { immediate: true },
)

onMounted(() => {
  void financeStore.ensureMetadataLoaded()
})

async function syncAfterAccountMutation(message: string) {
  await Promise.all([financeStore.refreshAccounts(true), planningStore.refreshAll()])
  workspaceStore.markDirty(['overview', 'planning', 'cards', 'transactions'])
  toastStore.success(message)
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
        ownership_type: ownershipType.value,
        initial_balance_cents: initialCents,
        color: color.value,
      })
      modalOpen.value = false
      await syncAfterAccountMutation('Conta atualizada com sucesso.')
    } else {
      await accountsApi.create({
        name: name.value.trim(),
        type: type.value,
        ownership_type: ownershipType.value,
        initial_balance_cents: initialCents,
        color: color.value,
      })
      modalOpen.value = false
      await syncAfterAccountMutation('Conta criada com sucesso.')
    }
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
    await syncAfterAccountMutation(
      account.is_archived ? 'Conta reativada.' : 'Conta arquivada.',
    )
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao atualizar conta.'
  }
}

async function handleDelete(account: Account) {
  actionError.value = null
  if (!window.confirm(`Excluir a conta "${account.name}"?`)) return
  try {
    await accountsApi.remove(account.id)
    await syncAfterAccountMutation('Conta excluída.')
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao excluir conta.'
  }
}
</script>

<template>
  <div class="space-y-5 sm:space-y-6">
    <div
      class="flex flex-wrap items-center gap-3"
      :class="props.embedded ? 'justify-between' : 'justify-between border-b border-[#DFE3EA] pb-4'"
    >
      <div v-if="!props.embedded" class="min-w-0">
        <h1 class="break-words text-xl font-bold tracking-tight text-[#12151C] sm:text-2xl">
          Contas
        </h1>
        <p class="mt-1 text-sm text-[#596070]">
          Saldos reais e projetados calculados a partir dos lançamentos efetivados e pendentes.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2 rounded-xl bg-[#ECEDF1] p-1 text-xs font-semibold">
        <button
          v-for="opt in [
            { id: 'all' as const, label: 'Todas' },
            { id: 'pf' as const, label: 'PF' },
            { id: 'pj' as const, label: 'PJ' },
          ]"
          :key="opt.id"
          type="button"
          class="rounded-lg px-2.5 py-1 transition-colors"
          :class="
            ownershipFilter === opt.id
              ? 'bg-white text-[#1C3294] shadow-xs'
              : 'text-[#596070] hover:text-[#12151C]'
          "
          @click="ownershipFilter = opt.id"
        >
          {{ opt.label }}
        </button>
      </div>

      <div class="flex flex-wrap items-center gap-3 sm:gap-4">
        <label class="flex cursor-pointer items-center gap-2 text-xs text-[#596070] sm:text-sm">
          <input
            v-model="showArchived"
            type="checkbox"
            class="h-4 w-4 rounded border-[#DFE3EA]"
          />
          Mostrar arquivadas
        </label>
        <button
          v-if="visibleAccounts.length > 0"
          type="button"
          class="inline-flex min-h-[38px] items-center gap-2 rounded-lg bg-[#1C3294] px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#142573] sm:text-sm"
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
      <div class="px-4 py-3.5 sm:col-span-2 sm:px-5 sm:py-4">
        <p class="text-xs font-semibold uppercase tracking-wider text-[#596070]">
          Saldo atual consolidado
        </p>
        <p
          class="font-mono-num mt-1 text-xl font-bold sm:mt-1.5 sm:text-2xl"
          :class="
            financeStore.totalCurrentBalanceCents >= 0 ? 'text-[#12151C]' : 'text-[#B93131]'
          "
        >
          {{ formatCentsToBRL(financeStore.totalCurrentBalanceCents) }}
        </p>
      </div>
      <div class="px-4 py-3.5 sm:px-5 sm:py-4">
        <p class="text-xs font-semibold uppercase tracking-wider text-[#596070]">
          Saldo projetado
        </p>
        <p class="font-mono-num mt-1 text-lg font-bold text-[#12151C] sm:mt-1.5 sm:text-xl">
          {{ formatCentsToBRL(financeStore.totalProjectedBalanceCents) }}
        </p>
      </div>
      <div class="px-4 py-3.5 sm:px-5 sm:py-4">
        <p class="text-xs font-semibold uppercase tracking-wider text-[#596070]">Contas ativas</p>
        <p class="font-mono-num mt-1 text-lg font-bold text-[#12151C] sm:mt-1.5 sm:text-xl">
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
      :title="ownershipFilter === 'all' ? 'Nenhuma conta cadastrada' : `Nenhuma conta ${ownershipFilter.toUpperCase()} encontrada`"
      description="Crie sua conta bancária ou carteira (PF ou PJ) para controlar saldos, cartões e previsão mensal."
    >
      <template #action>
        <button
          type="button"
          class="inline-flex min-h-[40px] items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
          @click="openCreateModal"
        >
          <Plus class="h-4 w-4" :stroke-width="2" />
          {{ financeStore.accounts.length === 0 ? 'Criar primeira conta' : 'Nova conta' }}
        </button>
      </template>
    </EmptyState>

    <div v-else class="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      <article
        v-for="account in visibleAccounts"
        :key="account.id"
        class="surface-card flex flex-col justify-between rounded-2xl p-4 transition-colors sm:p-5"
        :class="{ 'opacity-60': account.is_archived }"
      >
        <div class="flex items-start justify-between gap-2">
          <div class="flex min-w-0 items-start gap-2.5 sm:gap-3">
            <span
              class="mt-1.5 h-3 w-3 shrink-0 rounded-full"
              :style="{ backgroundColor: account.color }"
            />
            <div class="min-w-0">
              <div class="flex flex-wrap items-center gap-1.5">
                <span class="text-xs font-medium text-[#596070]">
                  {{ ACCOUNT_TYPE_LABELS[account.type] }}
                </span>
                <span
                  class="rounded px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider"
                  :class="
                    account.ownership_type === 'pj'
                      ? 'bg-[#1C3294]/10 text-[#1C3294]'
                      : 'bg-[#ECEDF1] text-[#596070]'
                  "
                >
                  {{ account.ownership_type.toUpperCase() }}
                </span>
              </div>
              <h2 class="mt-0.5 flex flex-wrap items-center gap-2 break-words text-base font-bold text-[#12151C]">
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

          <div class="flex shrink-0 items-center gap-1">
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

        <div class="mt-4 flex flex-wrap items-baseline justify-between gap-2 border-t border-[#ECEDF1] pt-3.5 sm:mt-5">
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

          <div class="text-left text-xs text-[#596070] sm:text-right">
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
        <div class="grid grid-cols-2 gap-1 rounded-xl bg-[#ECEDF1] p-1">
          <button
            type="button"
            class="rounded-lg py-2 text-xs font-semibold transition-colors sm:text-sm"
            :class="
              ownershipType === 'pf'
                ? 'bg-white text-[#12151C] shadow-xs'
                : 'text-[#596070] hover:text-[#12151C]'
            "
            @click="ownershipType = 'pf'"
          >
            Pessoa Física (PF)
          </button>
          <button
            type="button"
            class="rounded-lg py-2 text-xs font-semibold transition-colors sm:text-sm"
            :class="
              ownershipType === 'pj'
                ? 'bg-white text-[#1C3294] shadow-xs'
                : 'text-[#596070] hover:text-[#12151C]'
            "
            @click="ownershipType = 'pj'"
          >
            Pessoa Jurídica (PJ)
          </button>
        </div>

        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Nome da conta</label>
          <input
            v-model="name"
            type="text"
            maxlength="120"
            required
            placeholder="Ex.: Conta Corrente, Artechne PJ, Reserva"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
          />
        </div>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Tipo</label>
            <select
              v-model="type"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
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
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
            />
          </div>
        </div>

        <ColorPalettePicker v-model="color" label="Cor identificadora" />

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
