<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { ArrowLeftRight, Pencil, Plus, ReceiptText, RotateCcw, Search, Trash2 } from '@lucide/vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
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

async function handleSaved() {
  await Promise.all([
    loadTransactions(),
    financeStore.refreshAccounts(true),
    planningStore.refreshAll(),
  ])
  workspaceStore.notifyDataChanged()
}

async function toggleStatus(tx: Transaction) {
  const nextStatus: TransactionStatus = tx.status === 'settled' ? 'pending' : 'settled'
  try {
    await transactionsApi.update(tx.id, { status: nextStatus })
    await handleSaved()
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
    await handleSaved()
  } catch (err) {
    errorMessage.value = err instanceof ApiError ? err.message : 'Erro ao excluir lançamento.'
  }
}

onMounted(async () => {
  await Promise.all([
    financeStore.accounts.length ? Promise.resolve() : financeStore.loadMetadata(),
    loadTransactions(),
  ])
})

watch(
  () => workspaceStore.dataVersion,
  () => {
    void loadTransactions()
  },
)
</script>

<template>
  <div class="space-y-5">
    <div class="flex flex-wrap items-end justify-between gap-4 border-b border-[#DFE3EA] pb-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight text-[#12151C]">Lançamentos</h1>
        <p class="mt-1 text-sm text-[#596070]">
          Receitas, despesas e transferências entre contas com atualização imediata de saldos.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2.5">
        <button
          type="button"
          class="inline-flex items-center gap-2 rounded-lg border border-[#DFE3EA] bg-white px-3.5 py-2 text-sm font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1] disabled:opacity-50"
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
          class="inline-flex items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#142573] disabled:opacity-50"
          :disabled="financeStore.activeAccounts.length === 0"
          @click="openCreateTransaction"
        >
          <Plus class="h-4 w-4" :stroke-width="2" />
          Novo lançamento
        </button>
      </div>
    </div>

    <div class="space-y-3 border-b border-[#DFE3EA] pb-4">
      <div class="flex flex-wrap gap-2.5">
        <div class="relative min-w-[220px] flex-[2]">
          <Search class="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-[#7B8292]" :stroke-width="1.8" />
          <input
            v-model="filters.search"
            type="text"
            placeholder="Buscar descrição ou observação..."
            class="w-full rounded-lg border border-[#DFE3EA] bg-white py-2 pr-3 pl-9 text-sm text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:outline-none"
            @keyup.enter="loadTransactions"
          />
        </div>

        <select
          v-model="filters.account_id"
          class="min-w-[165px] flex-1 rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:outline-none"
          @change="loadTransactions"
        >
          <option value="">Todas as contas</option>
          <option v-for="acc in financeStore.accounts" :key="acc.id" :value="acc.id">
            {{ acc.name }}
          </option>
        </select>

        <select
          v-model="filters.category_id"
          class="min-w-[175px] flex-1 rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:outline-none"
          @change="loadTransactions"
        >
          <option value="">Todas categorias</option>
          <option v-for="cat in financeStore.categories" :key="cat.id" :value="cat.id">
            {{ cat.parent_name ? `${cat.parent_name}: ${cat.name}` : cat.name }}
          </option>
        </select>

        <select
          v-model="filters.type"
          class="min-w-[130px] flex-1 rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:outline-none"
          @change="loadTransactions"
        >
          <option value="">Todos tipos</option>
          <option value="expense">Despesas</option>
          <option value="income">Receitas</option>
          <option value="transfer">Transferências</option>
        </select>

        <select
          v-model="filters.status"
          class="min-w-[135px] flex-1 rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:outline-none"
          @change="loadTransactions"
        >
          <option value="">Todos status</option>
          <option value="settled">Efetivado</option>
          <option value="pending">Pendente</option>
        </select>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <div class="flex items-center gap-2 text-xs text-[#596070]">
          <span>De</span>
          <input
            v-model="filters.date_from"
            type="date"
            class="font-mono-num rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs text-[#12151C]"
            @change="loadTransactions"
          />
          <span>até</span>
          <input
            v-model="filters.date_to"
            type="date"
            class="font-mono-num rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs text-[#12151C]"
            @change="loadTransactions"
          />
        </div>

        <button
          type="button"
          class="ml-auto inline-flex items-center gap-1.5 rounded-lg bg-[#ECEDF1] px-3 py-1.5 text-xs font-medium text-[#596070] hover:bg-[#E4E7EE] hover:text-[#12151C]"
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
        <button
          v-if="financeStore.activeAccounts.length > 0"
          type="button"
          class="inline-flex items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
          @click="openCreateTransaction"
        >
          <Plus class="h-4 w-4" :stroke-width="2" />
          Registrar lançamento
        </button>
        <button
          v-else
          type="button"
          class="inline-flex items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
          @click="workspaceStore.openDrawer('accounts')"
        >
          Criar primeira conta
        </button>
      </template>
    </EmptyState>

    <div v-else class="surface-card overflow-hidden rounded-2xl">
      <div class="overflow-x-auto">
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
