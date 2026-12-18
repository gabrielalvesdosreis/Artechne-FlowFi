<script setup lang="ts">
import {
  Check,
  CreditCard as CreditCardIcon,
  Pencil,
  Plus,
  RotateCcw,
  Trash2,
} from '@lucide/vue'
import { computed, onActivated, onDeactivated, onMounted, ref, watch } from 'vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
import { useToastStore } from '@/shared/stores/toastStore'
import { formatCentsToBRL, formatDateBR } from '@/shared/utils/money'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { usePlanningStore } from '@/modules/planning/planningStore'
import { cardsApi } from '../api'
import { useCardsStore } from '../cardsStore'
import type { CardEntry, CreditCard } from '../types'
import { formatStatementMonthPT } from '../utils'
import CardEntryModal from '../components/CardEntryModal.vue'
import CardFormModal from '../components/CardFormModal.vue'
import CardLimitSummary from '../components/CardLimitSummary.vue'
import CardStatementChart from '../components/CardStatementChart.vue'
import PayStatementModal from '../components/PayStatementModal.vue'

const cardsStore = useCardsStore()
const financeStore = useFinanceStore()
const planningStore = usePlanningStore()
const workspaceStore = useWorkspaceStore()
const toastStore = useToastStore()

const isActiveTab = ref(true)
let lastLoadedVersion = workspaceStore.sectionVersions.cards

const cardModalOpen = ref(false)
const editingCard = ref<CreditCard | null>(null)
const entryModalOpen = ref(false)
const payModalOpen = ref(false)
const actionError = ref<string | null>(null)

const overview = computed(() => cardsStore.overview)
const selectedCycle = computed(() => overview.value?.selected_cycle ?? null)

async function loadCurrentCards() {
  await cardsStore.loadCards(false)
  lastLoadedVersion = workspaceStore.sectionVersions.cards
}

async function syncAllAfterCardChange(
  preferredCardId?: number,
  preferredMonth?: string,
  toastMessage?: string,
) {
  await Promise.all([financeStore.refreshAccounts(true), planningStore.refreshAll()])
  if (preferredCardId) {
    await cardsStore.loadCards(false)
    await cardsStore.selectCard(preferredCardId, preferredMonth ?? cardsStore.selectedMonth)
  } else {
    await cardsStore.refreshAll()
  }
  lastLoadedVersion = workspaceStore.sectionVersions.cards
  workspaceStore.markDirty(['overview', 'planning', 'transactions'], 'cards')
  if (toastMessage) toastStore.success(toastMessage)
}

function openCreateCard() {
  editingCard.value = null
  cardModalOpen.value = true
}

function openEditCard(card: CreditCard) {
  editingCard.value = card
  cardModalOpen.value = true
}

async function handleDeleteCard(card: CreditCard) {
  if (!window.confirm(`Excluir o cartão "${card.name}"?`)) return
  actionError.value = null
  try {
    await cardsApi.remove(card.id)
    await syncAllAfterCardChange(undefined, undefined, 'Cartão excluído.')
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao excluir cartão.'
  }
}

async function handleDeleteEntry(entry: CardEntry, scope: 'single' | 'group') {
  const msg =
    scope === 'group' && entry.installment_total > 1
      ? `Remover todas as ${entry.installment_total} parcelas de "${entry.description}"?`
      : `Remover "${entry.description}" desta fatura?`
  if (!window.confirm(msg)) return

  actionError.value = null
  try {
    await cardsApi.deleteEntry(entry.id, scope)
    await syncAllAfterCardChange(
      cardsStore.activeCardId ?? undefined,
      cardsStore.selectedMonth ?? undefined,
      scope === 'group' ? 'Parcelamento removido.' : 'Item removido da fatura.',
    )
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao excluir item da fatura.'
  }
}

async function handleUnpayStatement() {
  if (!overview.value) return
  if (
    !window.confirm('Estornar a quitação desta fatura e excluir o débito correspondente na conta?')
  ) {
    return
  }
  actionError.value = null
  try {
    await cardsApi.unpayStatement(overview.value.card.id, overview.value.selected_month)
    await syncAllAfterCardChange(
      overview.value.card.id,
      overview.value.selected_month,
      'Quitação da fatura estornada.',
    )
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao estornar pagamento.'
  }
}

watch(
  () => workspaceStore.sectionVersions.cards,
  (nextVer) => {
    if (isActiveTab.value && nextVer !== lastLoadedVersion) {
      void loadCurrentCards()
    }
  },
)

onActivated(() => {
  isActiveTab.value = true
  if (workspaceStore.sectionVersions.cards !== lastLoadedVersion) {
    void loadCurrentCards()
  }
})

onDeactivated(() => {
  isActiveTab.value = false
})

onMounted(async () => {
  await Promise.all([financeStore.ensureMetadataLoaded(), loadCurrentCards()])
})
</script>

<template>
  <div class="space-y-5 sm:space-y-6">
    <div class="flex flex-col gap-3 border-b border-[#DFE3EA] pb-4 sm:flex-row sm:items-end sm:justify-between">
      <div class="min-w-0">
        <h1 class="break-words text-xl font-bold tracking-tight text-[#12151C] sm:text-2xl">
          Cartões de Crédito, Parcelamentos e Faturas
        </h1>
        <p class="mt-1 text-sm text-[#596070]">
          Controle limite, compras em Nx (por total ou por parcela) e acompanhe a evolução das
          faturas mês a mês com cores próprias.
        </p>
      </div>

      <div v-if="cardsStore.activeCards.length > 0" class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="inline-flex min-h-[38px] flex-1 items-center justify-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-3.5 py-2 text-xs font-semibold text-[#12151C] transition-colors hover:bg-[#ECEDF1] sm:min-h-0 sm:flex-none"
          @click="openCreateCard"
        >
          <Plus class="h-3.5 w-3.5" :stroke-width="2" />
          Novo cartão
        </button>

        <button
          type="button"
          class="inline-flex min-h-[38px] flex-1 items-center justify-center gap-1.5 rounded-lg bg-[#1C3294] px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#142573] sm:min-h-0 sm:flex-none"
          @click="entryModalOpen = true"
        >
          <Plus class="h-3.5 w-3.5" :stroke-width="2" />
          Nova compra no cartão
        </button>
      </div>
    </div>

    <p
      v-if="cardsStore.error || actionError"
      class="rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-4 py-3 text-sm text-[#B93131]"
    >
      {{ cardsStore.error ?? actionError }}
    </p>

    <div
      v-if="cardsStore.activeCards.length > 0"
      class="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between"
    >
      <div class="flex flex-wrap items-center gap-2">
        <button
          v-for="card in cardsStore.activeCards"
          :key="card.id"
          type="button"
          class="inline-flex min-h-[38px] items-center gap-2 rounded-xl border px-3 py-1.5 text-xs font-semibold transition-colors sm:min-h-0 sm:px-3.5 sm:py-2"
          :class="
            cardsStore.activeCard?.id === card.id
              ? 'border-[#12151C] bg-[#12151C] text-white'
              : 'border-[#DFE3EA] bg-white text-[#12151C] hover:bg-[#ECEDF1]'
          "
          @click="cardsStore.selectCard(card.id)"
        >
          <span
            class="h-2.5 w-2.5 shrink-0 rounded-full ring-1"
            :class="cardsStore.activeCard?.id === card.id ? 'ring-white/60' : 'ring-black/10'"
            :style="{ backgroundColor: card.color }"
          />
          <span>{{ card.name }}</span>
          <span
            class="rounded px-1 py-0.5 text-[9px] font-bold uppercase"
            :class="
              cardsStore.activeCard?.id === card.id
                ? 'bg-white/15 text-white'
                : 'bg-[#ECEDF1] text-[#596070]'
            "
          >
            {{ card.ownership_type.toUpperCase() }}
          </span>
          <span class="font-mono-num text-[11px] opacity-80">
            {{ formatCentsToBRL(card.current_statement_cents) }}
          </span>
        </button>
      </div>

      <div v-if="cardsStore.activeCard" class="flex items-center gap-1.5">
        <button
          type="button"
          class="inline-flex min-h-[36px] items-center gap-1 rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs font-medium text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C] sm:min-h-0"
          @click="openEditCard(cardsStore.activeCard)"
        >
          <Pencil class="h-3.5 w-3.5" :stroke-width="1.8" />
          Editar cartão
        </button>
        <button
          type="button"
          class="inline-flex min-h-[36px] items-center gap-1 rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1.5 text-xs font-medium text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131] sm:min-h-0"
          @click="handleDeleteCard(cardsStore.activeCard)"
        >
          <Trash2 class="h-3.5 w-3.5" :stroke-width="1.8" />
          Excluir
        </button>
      </div>
    </div>

    <div v-if="cardsStore.loading && !overview" class="py-12 text-sm text-[#596070]">
      Carregando cartões e faturas...
    </div>

    <EmptyState
      v-else-if="cardsStore.activeCards.length === 0"
      title="Nenhum cartão de crédito cadastrado"
      description="Cadastre cartões como Nubank ou Caixa, escolha suas cores e acompanhe faturas abertas, fechadas e parcelas futuras."
    >
      <template #action>
        <button
          type="button"
          class="inline-flex min-h-[40px] items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573]"
          @click="openCreateCard"
        >
          <CreditCardIcon class="h-4 w-4" :stroke-width="1.8" />
          Cadastrar primeiro cartão
        </button>
      </template>
    </EmptyState>

    <template v-else-if="overview && selectedCycle">
      <CardLimitSummary :card="overview.card" />

      <CardStatementChart
        :card="overview.card"
        :cycles="overview.cycles"
        :selected-month="overview.selected_month"
        @select-month="cardsStore.selectMonth"
      />

      <section class="surface-card rounded-2xl p-4 sm:p-5">
        <div class="flex flex-col gap-3 border-b border-[#ECEDF1] pb-4 sm:flex-row sm:items-center sm:justify-between">
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-2">
              <h3 class="text-base font-bold text-[#12151C]">
                Fatura {{ formatStatementMonthPT(selectedCycle.statement_month) }}
              </h3>
              <span
                class="rounded-md px-2 py-0.5 text-[11px] font-semibold"
                :class="
                  selectedCycle.status === 'paid'
                    ? 'bg-[#157A4B]/10 text-[#157A4B]'
                    : selectedCycle.status === 'closed_unpaid'
                      ? 'bg-[#B93131]/10 text-[#B93131]'
                      : selectedCycle.status === 'open'
                        ? 'bg-[#1C3294]/10 text-[#1C3294]'
                        : 'bg-[#ECEDF1] text-[#596070]'
                "
              >
                {{
                  selectedCycle.status === 'paid'
                    ? 'Quitada'
                    : selectedCycle.status === 'closed_unpaid'
                      ? 'Fechada em aberto'
                      : selectedCycle.status === 'open'
                        ? 'Aberta atual'
                        : 'Projeção futura'
                }}
              </span>
            </div>
            <p class="mt-1 text-xs text-[#596070]">
              Fecha em <strong class="font-mono-num">{{ formatDateBR(selectedCycle.closing_on) }}</strong>
              · Vence em <strong class="font-mono-num">{{ formatDateBR(selectedCycle.due_on) }}</strong>
              <template v-if="selectedCycle.paid_on">
                · Paga em <strong class="font-mono-num">{{ formatDateBR(selectedCycle.paid_on) }}</strong>
                <template v-if="selectedCycle.payment_account_name">
                  por {{ selectedCycle.payment_account_name }}
                </template>
              </template>
            </p>
          </div>

          <div class="flex flex-wrap items-center justify-between gap-3 sm:justify-end">
            <div class="sm:text-right">
              <span class="block text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
                Total do ciclo
              </span>
              <span class="font-mono-num text-lg font-bold text-[#12151C]">
                {{ formatCentsToBRL(selectedCycle.total_cents) }}
              </span>
            </div>

            <button
              v-if="selectedCycle.payment_transaction_id !== null"
              type="button"
              class="inline-flex min-h-[38px] items-center justify-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-xs font-semibold text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C] sm:min-h-0"
              @click="handleUnpayStatement"
            >
              <RotateCcw class="h-3.5 w-3.5" :stroke-width="1.8" />
              Estornar quitação
            </button>

            <button
              v-else-if="selectedCycle.total_cents > 0"
              type="button"
              class="inline-flex min-h-[38px] w-full items-center justify-center gap-1.5 rounded-lg bg-[#157A4B] px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#11643D] sm:min-h-0 sm:w-auto"
              @click="payModalOpen = true"
            >
              <Check class="h-3.5 w-3.5" :stroke-width="2" />
              Registrar pagamento da fatura
            </button>
          </div>
        </div>

        <EmptyState
          v-if="overview.entries.length === 0"
          class="mt-4"
          title="Nenhum lançamento nesta fatura"
          description="Adicione compras à vista ou parceladas nesta competência ou clique em outro mês acima."
        >
          <template #action>
            <button
              type="button"
              class="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg bg-[#1C3294] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#142573]"
              @click="entryModalOpen = true"
            >
              <Plus class="h-3.5 w-3.5" :stroke-width="2" />
              Lançar compra em {{ formatStatementMonthPT(overview.selected_month) }}
            </button>
          </template>
        </EmptyState>

        <template v-else>
          <div class="mt-4 divide-y divide-[#ECEDF1] md:hidden">
            <article
              v-for="entry in overview.entries"
              :key="`mob-entry-${entry.id}`"
              class="space-y-2 py-3 first:pt-1 last:pb-1"
            >
              <div class="flex items-start justify-between gap-2">
                <div class="min-w-0 flex-1">
                  <p class="break-words text-sm font-semibold text-[#12151C]">
                    {{ entry.description }}
                  </p>
                  <p v-if="entry.installment_total > 1" class="text-[11px] text-[#7B8292]">
                    Compra total: <span class="font-mono-num">{{ formatCentsToBRL(entry.total_purchase_cents) }}</span>
                  </p>
                </div>
                <p class="font-mono-num shrink-0 text-sm font-bold text-[#12151C]">
                  {{ formatCentsToBRL(entry.installment_amount_cents) }}
                </p>
              </div>

              <div class="flex flex-wrap items-center gap-1.5 text-xs">
                <span class="font-mono-num text-[#596070]">{{ formatDateBR(entry.purchased_on) }}</span>
                <span
                  v-if="entry.category_name"
                  class="inline-flex items-center gap-1 rounded-md bg-[#ECEDF1] px-2 py-0.5 text-[11px] font-medium text-[#12151C]"
                >
                  <span
                    class="h-1.5 w-1.5 rounded-full"
                    :style="{ backgroundColor: entry.category_color ?? '#596070' }"
                  />
                  {{ entry.category_name }}
                </span>
                <span
                  class="font-mono-num rounded-md px-2 py-0.5 text-[11px] font-semibold"
                  :class="
                    entry.installment_total > 1
                      ? 'bg-[#1C3294]/10 text-[#1C3294]'
                      : 'bg-[#ECEDF1] text-[#596070]'
                  "
                >
                  {{
                    entry.installment_total > 1
                      ? `${entry.installment_number}/${entry.installment_total}`
                      : 'À vista'
                  }}
                </span>
              </div>

              <div class="flex items-center justify-end gap-2 pt-1">
                <template v-if="!entry.statement_is_paid">
                  <button
                    type="button"
                    class="rounded-lg px-2 py-1 text-xs font-medium text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                    @click="handleDeleteEntry(entry, 'single')"
                  >
                    Excluir
                  </button>
                  <button
                    v-if="entry.installment_total > 1"
                    type="button"
                    class="rounded-lg px-2 py-1 text-xs font-medium text-[#B93131] hover:bg-[#B93131]/10"
                    @click="handleDeleteEntry(entry, 'group')"
                  >
                    Série ({{ entry.installment_total }}x)
                  </button>
                </template>
                <span v-else class="text-[11px] font-medium text-[#157A4B]">Fatura paga</span>
              </div>
            </article>
          </div>

          <div class="mt-4 hidden overflow-x-auto md:block">
            <table class="min-w-full divide-y divide-[#ECEDF1] text-left text-xs">
              <thead class="text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
                <tr>
                  <th class="py-2.5 pr-4">Compra</th>
                  <th class="py-2.5 pr-4">Descrição</th>
                  <th class="py-2.5 pr-4">Categoria</th>
                  <th class="py-2.5 pr-4">Parcela</th>
                  <th class="py-2.5 pr-4 text-right">Valor</th>
                  <th class="py-2.5 text-right">Ações</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-[#ECEDF1]">
                <tr
                  v-for="entry in overview.entries"
                  :key="entry.id"
                  class="transition-colors hover:bg-[#FAFBFD]"
                >
                  <td class="font-mono-num whitespace-nowrap py-3 pr-4 text-[#596070]">
                    {{ formatDateBR(entry.purchased_on) }}
                  </td>
                  <td class="py-3 pr-4">
                    <span class="font-semibold text-[#12151C]">{{ entry.description }}</span>
                    <span
                      v-if="entry.installment_total > 1"
                      class="block text-[11px] text-[#7B8292]"
                    >
                      Compra total: <span class="font-mono-num">{{ formatCentsToBRL(entry.total_purchase_cents) }}</span>
                    </span>
                  </td>
                  <td class="py-3 pr-4">
                    <span
                      v-if="entry.category_name"
                      class="inline-flex items-center gap-1.5 rounded-md bg-[#ECEDF1] px-2 py-0.5 text-[11px] font-medium text-[#12151C]"
                    >
                      <span
                        class="h-1.5 w-1.5 rounded-full"
                        :style="{ backgroundColor: entry.category_color ?? '#596070' }"
                      />
                      {{ entry.category_name }}
                    </span>
                    <span v-else class="text-[#7B8292]">Sem categoria</span>
                  </td>
                  <td class="whitespace-nowrap py-3 pr-4">
                    <span
                      class="font-mono-num rounded-md px-2 py-0.5 text-[11px] font-semibold"
                      :class="
                        entry.installment_total > 1
                          ? 'bg-[#1C3294]/10 text-[#1C3294]'
                          : 'bg-[#ECEDF1] text-[#596070]'
                      "
                    >
                      {{
                        entry.installment_total > 1
                          ? `${entry.installment_number}/${entry.installment_total}`
                          : 'À vista'
                      }}
                    </span>
                  </td>
                  <td class="font-mono-num whitespace-nowrap py-3 pr-4 text-right font-semibold text-[#12151C]">
                    {{ formatCentsToBRL(entry.installment_amount_cents) }}
                  </td>
                  <td class="whitespace-nowrap py-3 text-right">
                    <div v-if="!entry.statement_is_paid" class="inline-flex items-center gap-1">
                      <button
                        type="button"
                        class="rounded-lg px-2 py-1 text-[11px] font-medium text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                        title="Excluir somente esta parcela"
                        @click="handleDeleteEntry(entry, 'single')"
                      >
                        Excluir
                      </button>
                      <button
                        v-if="entry.installment_total > 1"
                        type="button"
                        class="rounded-lg px-2 py-1 text-[11px] font-medium text-[#B93131] hover:bg-[#B93131]/10"
                        title="Excluir todas as parcelas desta compra"
                        @click="handleDeleteEntry(entry, 'group')"
                      >
                        Série ({{ entry.installment_total }}x)
                      </button>
                    </div>
                    <span v-else class="text-[11px] font-medium text-[#157A4B]">Fatura paga</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </template>
      </section>
    </template>

    <CardFormModal
      :open="cardModalOpen"
      :editing="editingCard"
      @close="cardModalOpen = false"
      @saved="(card) => syncAllAfterCardChange(card.id, undefined, editingCard ? 'Cartão atualizado.' : 'Cartão cadastrado.')"
    />

    <CardEntryModal
      :open="entryModalOpen"
      :cards="cardsStore.activeCards"
      :default-card-id="cardsStore.activeCard?.id ?? null"
      :default-month="overview?.selected_month ?? null"
      @close="entryModalOpen = false"
      @saved="(cid, month) => syncAllAfterCardChange(cid, month, 'Compra registrada na fatura.')"
    />

    <PayStatementModal
      :open="payModalOpen"
      :card="overview?.card ?? null"
      :cycle="selectedCycle"
      @close="payModalOpen = false"
      @paid="() => syncAllAfterCardChange(overview?.card.id, overview?.selected_month, 'Fatura quitada com sucesso.')"
    />
  </div>
</template>
