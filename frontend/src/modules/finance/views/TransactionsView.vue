<script setup lang="ts">
import { computed, onActivated, onDeactivated, onMounted, reactive, ref, watch } from 'vue'
import { ArrowLeftRight, Pencil, Plus, ReceiptText, RotateCcw, Search, Trash2 } from '@lucide/vue'
import DatePickerField from '@/shared/components/DatePickerField.vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
import { useToastStore } from '@/shared/stores/toastStore'
import { formatCentsToBRL, formatDateBR } from '@/shared/utils/money'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import { usePlanningStore } from '@/modules/planning/planningStore'
import { transactionsApi } from '../api'
import TransactionFormModal from '../components/TransactionFormModal.vue'
import TransferFormModal from '../components/TransferFormModal.vue'
import { useFinanceStore } from '../stores/financeStore'
import type { Transaction, TransactionStatus, TransactionType } from '../types'

const financeStore = useFinanceStore()
const workspaceStore = useWorkspaceStore()
const planningStore = usePlanningStore()
const toastStore = useToastStore()

const isActiveTab = ref(true)
let lastLoadedVersion = workspaceStore.sectionVersions.transactions

const transactions = ref<Transaction[]>([])
const total = ref(0)
const loading = ref(false)
const errorMessage = ref<string | null>(null)

const filters = reactive<{
  date_from: string
  date_to: string
  account_id: number | ''
  category_id: number | ''
  type: TransactionType | ''
  status: TransactionStatus | ''
  search: string
}>({
  date_from: '',
  date_to: '',
  account_id: '',
  category_id: '',
  type: '',
  status: '',
  search: '',
})

const hasActiveFilters = computed(
  () =>
    Boolean(
      filters.date_from ||
        filters.date_to ||
        filters.account_id !== '' ||
        filters.category_id !== '' ||
        filters.type ||
        filters.status ||
        filters.search.trim(),
    ),
)

const txModalOpen = ref(false)
const editingTx = ref<Transaction | null>(null)
const transferModalOpen = ref(false)
const editingTransferLeg = ref<Transaction | null>(null)

async function loadTransactions() {
  loading.value = true
  errorMessage.value = null
  try {
    const res = await transactionsApi.list({
      date_from: filters.date_from || undefined,
      date_to: filters.date_to || undefined,
      account_id: filters.account_id === '' ? undefined : filters.account_id,
      category_id: filters.category_id === '' ? undefined : filters.category_id,
      type: filters.type || undefined,
      status: filters.status || undefined,
      search: filters.search.trim() || undefined,
      limit: 100,
      offset: 0,
    })
    transactions.value = res.items
    total.value = res.total
    lastLoadedVersion = workspaceStore.sectionVersions.transactions
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao carregar lançamentos.'
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  filters.date_from = ''
  filters.date_to = ''
  filters.account_id = ''
  filters.category_id = ''
  filters.type = ''
  filters.status = ''
  filters.search = ''
  void loadTransactions()
}

function openCreateTransaction() {
  editingTx.value = null
  txModalOpen.value = true
}

function openCreateTransfer() {
  editingTransferLeg.value = null
  transferModalOpen.value = true
}

function openEdit(tx: Transaction) {
  if (tx.type === 'transfer') {
    editingTransferLeg.value = tx
    transferModalOpen.value = true
  } else {
    editingTx.value = tx
    txModalOpen.value = true
  }
}

async function handleSaved(message?: string) {
  await Promise.all([
    loadTransactions(),
    financeStore.refreshAccounts(true),
    planningStore.refreshAll(),
  ])
  workspaceStore.markDirty(['overview', 'planning', 'cards'], 'transactions')
  if (message) toastStore.success(message)
}

async function toggleStatus(tx: Transaction) {
  const nextStatus: TransactionStatus = tx.status === 'settled' ? 'pending' : 'settled'
  try {
    await transactionsApi.update(tx.id, { status: nextStatus })
    await handleSaved(
      nextStatus === 'settled' ? 'Lançamento efetivado.' : 'Lançamento marcado como pendente.',
    )
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao atualizar status.'
  }
}

async function handleDelete(tx: Transaction) {
  const msg =
    tx.type === 'transfer'
      ? `Excluir a transferência "${tx.description}"? Ambas as contas vinculadas serão atualizadas.`
      : `Excluir o lançamento "${tx.description}"?`
  if (!window.confirm(msg)) return
  try {
    await transactionsApi.remove(tx.id)
    await handleSaved(tx.type === 'transfer' ? 'Transferência excluída.' : 'Lançamento excluído.')
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao excluir lançamento.'
  }
}

watch(
  () => workspaceStore.sectionVersions.transactions,
  (nextVer) => {
    if (isActiveTab.value && nextVer !== lastLoadedVersion) {
      void loadTransactions()
    }
  },
)

onActivated(() => {
  isActiveTab.value = true
  if (workspaceStore.sectionVersions.transactions !== lastLoadedVersion) {
    void loadTransactions()
  }
})

onDeactivated(() => {
  isActiveTab.value = false
})

onMounted(async () => {
  await Promise.all([financeStore.ensureMetadataLoaded(), loadTransactions()])
})
</script>

<template>
  <div class="space-y-4 sm:space-y-5">
    <div class="flex flex-col gap-3 border-b border-[#DFE3EA] pb-4 sm:flex-row sm:items-end sm:justify-between">
      <div class="min-w-0">
        <h1 class="break-words text-xl font-bold tracking-tight text-[#12151C] sm:text-2xl">
          Lançamentos
        </h1>
        <p class="mt-1 text-sm text-[#596070]">
          Receitas, despesas e transferências entre contas com atualização imediata de saldos.
        </p>
      </div>

      <div
        v-if="financeStore.activeAccounts.length > 0 && (transactions.length > 0 || hasActiveFilters)"
        class="flex flex-wrap items-center gap-2.5"
      >
        <button
          type="button"
          class="inline-flex min-h-[40px] flex-1 items-center justify-center gap-2 rounded-lg border border-[#DFE3EA] bg-white px-3.5 py-2 text-sm font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1] disabled:opacity-50 sm:min-h-0 sm:flex-none"
          :disabled="financeStore.activeAccounts.length < 2"
          :title="
            financeStore.activeAccounts.length < 2
              ? 'Cadastre ao menos duas contas para transferir'
              : ''
          "
          @click="openCreateTransfer"
        >
          <ArrowLeftRight class="h-4 w-4 text-[#1C3294]" :stroke-width="1.8" />
          Transferência
        </button>
        <button
          type="button"
          class="inline-flex min-h-[40px] flex-1 items-center justify-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#142573] sm:min-h-0 sm:flex-none"
          @click="openCreateTransaction"
        >
          <Plus class="h-4 w-4" :stroke-width="2" />
          Novo lançamento
        </button>
      </div>
    </div>

    <div class="space-y-3 border-b border-[#DFE3EA] pb-4">
      <div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-6">
        <div class="relative sm:col-span-2 lg:col-span-2">
          <Search class="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-[#7B8292]" :stroke-width="1.8" />
          <input
            v-model="filters.search"
            type="text"
            placeholder="Buscar descrição ou observação..."
            class="w-full rounded-lg border border-[#DFE3EA] bg-white py-2 pr-3 pl-9 text-base text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:outline-none sm:text-sm"
            @keyup.enter="loadTransactions"
          />
        </div>

        <select
          v-model="filters.account_id"
          class="w-full rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:outline-none sm:text-sm"
          @change="loadTransactions"
        >
          <option value="">Todas as contas</option>
          <option v-for="acc in financeStore.accounts" :key="acc.id" :value="acc.id">
            {{ acc.name }}
          </option>
        </select>

        <select
          v-model="filters.category_id"
          class="w-full rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:outline-none sm:text-sm"
          @change="loadTransactions"
        >
          <option value="">Todas categorias</option>
          <option v-for="cat in financeStore.categories" :key="cat.id" :value="cat.id">
            {{ cat.parent_name ? `${cat.parent_name}: ${cat.name}` : cat.name }}
          </option>
        </select>

        <select
          v-model="filters.type"
          class="w-full rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:outline-none sm:text-sm"
          @change="loadTransactions"
        >
          <option value="">Todos tipos</option>
          <option value="expense">Despesas</option>
          <option value="income">Receitas</option>
          <option value="transfer">Transferências</option>
        </select>

        <select
          v-model="filters.status"
          class="w-full rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:outline-none sm:text-sm"
          @change="loadTransactions"
        >
          <option value="">Todos status</option>
          <option value="settled">Efetivado</option>
          <option value="pending">Pendente</option>
        </select>
      </div>

      <div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:flex lg:items-center lg:gap-3">
        <div class="flex items-center gap-2 text-xs text-[#596070]">
          <span class="shrink-0">De</span>
          <div class="flex-1 sm:w-40 lg:flex-none">
            <DatePickerField
              v-model="filters.date_from"
              clearable
              aria-label="Filtrar data inicial"
              @update:model-value="loadTransactions"
            />
          </div>
        </div>

        <div class="flex items-center gap-2 text-xs text-[#596070]">
          <span class="shrink-0">Até</span>
          <div class="flex-1 sm:w-40 lg:flex-none">
            <DatePickerField
              v-model="filters.date_to"
              clearable
              aria-label="Filtrar data final"
              @update:model-value="loadTransactions"
            />
          </div>
        </div>

        <button
          type="button"
          class="inline-flex min-h-[38px] items-center justify-center gap-1.5 rounded-lg bg-[#ECEDF1] px-3 py-1.5 text-xs font-medium text-[#596070] hover:bg-[#E4E7EE] hover:text-[#12151C] lg:ml-auto lg:min-h-0"
          @click="resetFilters"
        >
          <RotateCcw class="h-3.5 w-3.5" :stroke-width="1.8" />
          Limpar filtros
        </button>
      </div>
    </div>

    <p
      v-if="errorMessage"
      class="rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-4 py-3 text-sm text-[#B93131]"
    >
      {{ errorMessage }}
    </p>

    <EmptyState
      v-if="!loading && transactions.length === 0"
      :icon="ReceiptText"
      title="Nenhum lançamento encontrado"
      :description="
        financeStore.activeAccounts.length === 0
          ? 'Cadastre uma conta antes de registrar lançamentos.'
          : 'Ajuste os filtros ou registre sua primeira receita, despesa ou transferência.'
      "
    >
      <template #action>
        <div v-if="financeStore.activeAccounts.length > 0" class="flex flex-wrap items-center gap-2">
          <button
            type="button"
            class="inline-flex min-h-[40px] items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
            @click="openCreateTransaction"
          >
            <Plus class="h-4 w-4" :stroke-width="2" />
            Registrar lançamento
          </button>
          <button
            v-if="financeStore.activeAccounts.length >= 2 && !hasActiveFilters"
            type="button"
            class="inline-flex min-h-[40px] items-center gap-2 rounded-lg border border-[#DFE3EA] bg-white px-4 py-2 text-sm font-medium text-[#12151C] hover:bg-[#ECEDF1]"
            @click="openCreateTransfer"
          >
            <ArrowLeftRight class="h-4 w-4 text-[#1C3294]" :stroke-width="1.8" />
            Nova transferência
          </button>
        </div>
        <button
          v-else
          type="button"
          class="inline-flex min-h-[40px] items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
          @click="workspaceStore.openCreateFirstAccount()"
        >
          <Plus class="h-4 w-4" :stroke-width="2" />
          Criar primeira conta
        </button>
      </template>
    </EmptyState>

    <div v-else class="surface-card overflow-hidden rounded-2xl">
      <div class="divide-y divide-[#ECEDF1] md:hidden">
        <article
          v-for="tx in transactions"
          :key="`mob-tx-${tx.id}`"
          class="space-y-2 p-4"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0 flex-1">
              <p class="break-words text-sm font-semibold text-[#12151C]">{{ tx.description }}</p>
              <p v-if="tx.notes" class="mt-0.5 break-words text-xs text-[#596070]">{{ tx.notes }}</p>
            </div>
            <p
              class="font-mono-num shrink-0 text-sm font-bold"
              :class="
                tx.type === 'transfer'
                  ? 'text-[#1C3294]'
                  : tx.direction === 'in'
                    ? 'text-[#157A4B]'
                    : 'text-[#B93131]'
              "
            >
              {{ tx.direction === 'in' ? '+' : '-' }} {{ formatCentsToBRL(tx.amount_cents) }}
            </p>
          </div>

          <div class="flex flex-wrap items-center gap-1.5 text-xs">
            <span
              v-if="tx.type === 'transfer'"
              class="inline-flex items-center gap-1 rounded-md bg-[#1C3294]/10 px-2 py-0.5 font-medium text-[#1C3294]"
            >
              <ArrowLeftRight class="h-3 w-3" :stroke-width="1.8" />
              {{
                tx.direction === 'out'
                  ? `Para ${tx.counterpart_account_name ?? 'outra conta'}`
                  : `De ${tx.counterpart_account_name ?? 'outra conta'}`
              }}
            </span>
            <span
              v-else-if="tx.category_name"
              class="inline-flex items-center gap-1 rounded-md bg-[#ECEDF1] px-2 py-0.5 font-medium text-[#12151C]"
            >
              <span
                class="h-1.5 w-1.5 rounded-full"
                :style="{ backgroundColor: tx.category_color ?? '#596070' }"
              />
              {{ tx.category_name }}
            </span>

            <span class="rounded bg-[#FAFBFD] px-2 py-0.5 text-[#596070]">
              {{ tx.account_name }}
            </span>
            <span class="font-mono-num text-[#596070]">{{ formatDateBR(tx.occurred_on) }}</span>
          </div>

          <div class="flex items-center justify-between pt-1">
            <button
              type="button"
              class="rounded-md px-2.5 py-1 text-xs font-semibold transition-colors"
              :class="
                tx.status === 'settled'
                  ? 'bg-[#157A4B]/10 text-[#157A4B]'
                  : 'bg-[#A16207]/10 text-[#A16207]'
              "
              @click="toggleStatus(tx)"
            >
              {{ tx.status === 'settled' ? 'Efetivado' : 'Pendente' }}
            </button>

            <div class="flex items-center gap-1">
              <button
                type="button"
                class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                aria-label="Editar lançamento"
                @click="openEdit(tx)"
              >
                <Pencil class="h-4 w-4" :stroke-width="1.8" />
              </button>
              <button
                type="button"
                class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                aria-label="Excluir lançamento"
                @click="handleDelete(tx)"
              >
                <Trash2 class="h-4 w-4" :stroke-width="1.8" />
              </button>
            </div>
          </div>
        </article>
      </div>

      <div class="hidden overflow-x-auto md:block">
        <table class="min-w-full divide-y divide-[#DFE3EA] text-left text-sm">
          <thead class="bg-[#FAFBFD] text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            <tr>
              <th class="px-4 py-3">Data</th>
              <th class="px-4 py-3">Descrição</th>
              <th class="px-4 py-3">Categoria ou fluxo</th>
              <th class="px-4 py-3">Conta</th>
              <th class="px-4 py-3">Status</th>
              <th class="px-4 py-3 text-right">Valor</th>
              <th class="px-4 py-3 text-right">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[#ECEDF1]">
            <tr
              v-for="tx in transactions"
              :key="tx.id"
              class="transition-colors hover:bg-[#FAFBFD]"
            >
              <td class="font-mono-num whitespace-nowrap px-4 py-3 text-xs text-[#596070]">
                {{ formatDateBR(tx.occurred_on) }}
              </td>
              <td class="px-4 py-3">
                <div class="font-medium text-[#12151C]">{{ tx.description }}</div>
                <div v-if="tx.notes" class="text-xs text-[#596070]">{{ tx.notes }}</div>
              </td>
              <td class="px-4 py-3">
                <span
                  v-if="tx.type === 'transfer'"
                  class="inline-flex items-center gap-1.5 rounded-md bg-[#1C3294]/10 px-2.5 py-0.5 text-xs font-medium text-[#1C3294]"
                >
                  <ArrowLeftRight class="h-3 w-3" :stroke-width="1.8" />
                  {{
                    tx.direction === 'out'
                      ? `Para ${tx.counterpart_account_name ?? 'outra conta'}`
                      : `De ${tx.counterpart_account_name ?? 'outra conta'}`
                  }}
                </span>
                <span
                  v-else-if="tx.category_name"
                  class="inline-flex items-center gap-1.5 rounded-md bg-[#ECEDF1] px-2.5 py-0.5 text-xs font-medium text-[#12151C]"
                >
                  <span
                    class="h-2 w-2 rounded-full"
                    :style="{ backgroundColor: tx.category_color ?? '#596070' }"
                  />
                  {{ tx.category_name }}
                </span>
                <span v-else class="text-xs text-[#7B8292]">Sem categoria</span>
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-[#596070]">
                {{ tx.account_name }}
              </td>
              <td class="whitespace-nowrap px-4 py-3">
                <button
                  type="button"
                  class="rounded-md px-2 py-0.5 text-xs font-semibold transition-colors"
                  :class="
                    tx.status === 'settled'
                      ? 'bg-[#157A4B]/10 text-[#157A4B] hover:bg-[#157A4B]/15'
                      : 'bg-[#A16207]/10 text-[#A16207] hover:bg-[#A16207]/15'
                  "
                  title="Clique para alternar entre efetivado e pendente"
                  @click="toggleStatus(tx)"
                >
                  {{ tx.status === 'settled' ? 'Efetivado' : 'Pendente' }}
                </button>
              </td>
              <td
                class="font-mono-num whitespace-nowrap px-4 py-3 text-right font-semibold"
                :class="
                  tx.type === 'transfer'
                    ? 'text-[#1C3294]'
                    : tx.direction === 'in'
                      ? 'text-[#157A4B]'
                      : 'text-[#B93131]'
                "
              >
                {{ tx.direction === 'in' ? '+' : '-' }} {{ formatCentsToBRL(tx.amount_cents) }}
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-right">
                <div class="inline-flex items-center gap-1">
                  <button
                    type="button"
                    class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                    aria-label="Editar lançamento"
                    title="Editar"
                    @click="openEdit(tx)"
                  >
                    <Pencil class="h-4 w-4" :stroke-width="1.8" />
                  </button>
                  <button
                    type="button"
                    class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                    aria-label="Excluir lançamento"
                    title="Excluir"
                    @click="handleDelete(tx)"
                  >
                    <Trash2 class="h-4 w-4" :stroke-width="1.8" />
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="border-t border-[#DFE3EA] bg-[#FAFBFD] px-4 py-2.5 text-xs text-[#596070]">
        Mostrando {{ transactions.length }} de {{ total }} lançamento(s)
      </div>
    </div>

    <TransactionFormModal
      :open="txModalOpen"
      :editing="editingTx"
      @close="txModalOpen = false"
      @saved="handleSaved"
    />

    <TransferFormModal
      :open="transferModalOpen"
      :editing-leg="editingTransferLeg"
      @close="transferModalOpen = false"
      @saved="handleSaved"
    />
  </div>
</template>
