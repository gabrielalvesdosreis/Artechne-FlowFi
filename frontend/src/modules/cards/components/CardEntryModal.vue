<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import { ApiError } from '@/shared/api/client'
import { formatCentsToBRL, parseBRLInputToCents } from '@/shared/utils/money'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { cardsApi } from '../api'
import type { CardPurchaseAmountMode, CreditCard } from '../types'
import { formatStatementMonthPT, previewInstallmentSummary, resolveStatementMonthClient } from '../utils'

interface Props {
  open: boolean
  cards: CreditCard[]
  defaultCardId: number | null
  defaultMonth: string | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  close: []
  saved: [cardId: number, statementMonth: string]
}>()

const financeStore = useFinanceStore()

const cardId = ref<number>(0)
const description = ref('')
const categoryId = ref<number | ''>('')
const amountMode = ref<CardPurchaseAmountMode>('total')
const amountInput = ref('0,00')
const installmentTotal = ref(1)
const purchasedOn = ref(new Date().toISOString().slice(0, 10))
const statementMonth = ref('')
const manualMonthEdited = ref(false)
const notes = ref('')
const saving = ref(false)
const errorMsg = ref<string | null>(null)

const expenseCategories = computed(() => financeStore.categoriesByKind('expense'))
const selectedCard = computed(
  () => props.cards.find((c) => c.id === cardId.value) ?? props.cards[0] ?? null,
)

const livePreview = computed(() => {
  const cents = parseBRLInputToCents(amountInput.value)
  if (cents === null || cents <= 0) return null
  const parcels = Math.max(1, Math.min(48, Number(installmentTotal.value) || 1))
  return previewInstallmentSummary(amountMode.value, cents, parcels)
})

function recalculateStatementMonth() {
  if (!selectedCard.value) return
  statementMonth.value = resolveStatementMonthClient(
    purchasedOn.value,
    selectedCard.value.closing_day,
    selectedCard.value.due_day,
  )
}

watch(
  () => props.open,
  (isOpen) => {
    if (!isOpen) return
    errorMsg.value = null
    cardId.value = props.defaultCardId ?? props.cards[0]?.id ?? 0
    description.value = ''
    categoryId.value = ''
    amountMode.value = 'total'
    amountInput.value = '0,00'
    installmentTotal.value = 1
    purchasedOn.value = new Date().toISOString().slice(0, 10)
    notes.value = ''
    if (props.defaultMonth) {
      statementMonth.value = props.defaultMonth
      manualMonthEdited.value = true
    } else {
      manualMonthEdited.value = false
      recalculateStatementMonth()
    }
  },
)

watch([cardId, purchasedOn], () => {
  if (props.open && !manualMonthEdited.value) {
    recalculateStatementMonth()
  }
})

async function handleSubmit() {
  errorMsg.value = null
  if (!selectedCard.value) {
    errorMsg.value = 'Cadastre um cartão antes de registrar compras.'
    return
  }
  const cents = parseBRLInputToCents(amountInput.value)
  if (cents === null || cents <= 0) {
    errorMsg.value = 'Informe um valor válido maior que zero.'
    return
  }
  const parcels = Math.max(1, Math.min(48, Number(installmentTotal.value) || 1))
  if (amountMode.value === 'total' && cents < parcels) {
    errorMsg.value = 'O valor total precisa ser suficiente para ao menos R$ 0,01 por parcela.'
    return
  }

  saving.value = true
  try {
    const created = await cardsApi.createEntry(selectedCard.value.id, {
      description: description.value.trim(),
      category_id: categoryId.value ? Number(categoryId.value) : null,
      amount_mode: amountMode.value,
      amount_cents: cents,
      installment_total: parcels,
      purchased_on: purchasedOn.value,
      statement_month: statementMonth.value || null,
      notes: notes.value.trim() || null,
    })
    emit('saved', selectedCard.value.id, created[0]?.statement_month ?? statementMonth.value)
    emit('close')
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.message : 'Erro ao lançar compra no cartão.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <BaseModal
    :open="open"
    title="Nova compra no cartão de crédito"
    max-width-class="max-w-xl"
    @close="emit('close')"
  >
    <form class="space-y-4" @submit.prevent="handleSubmit">
      <div class="grid gap-3 sm:grid-cols-2">
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Cartão</label>
          <select
            v-model="cardId"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          >
            <option v-for="c in cards" :key="c.id" :value="c.id">
              {{ c.name }} (fecha dia {{ c.closing_day }})
            </option>
          </select>
        </div>
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Descrição</label>
          <input
            v-model="description"
            type="text"
            required
            maxlength="255"
            placeholder="Ex.: Notebook, Mercado, Assinatura"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          />
        </div>
      </div>

      <div>
        <span class="mb-1.5 block text-xs font-semibold text-[#596070]">Modo de entrada do valor</span>
        <div class="grid grid-cols-2 gap-1.5 rounded-xl bg-[#ECEDF1] p-1">
          <button
            type="button"
            class="rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors"
            :class="
              amountMode === 'total'
                ? 'bg-white text-[#1C3294] shadow-xs'
                : 'text-[#596070] hover:text-[#12151C]'
            "
            @click="amountMode = 'total'"
          >
            Valor Total da Compra
          </button>
          <button
            type="button"
            class="rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors"
            :class="
              amountMode === 'installment'
                ? 'bg-white text-[#1C3294] shadow-xs'
                : 'text-[#596070] hover:text-[#12151C]'
            "
            @click="amountMode = 'installment'"
          >
            Valor de Cada Parcela
          </button>
        </div>
      </div>

      <div class="grid gap-3 sm:grid-cols-3">
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">
            {{ amountMode === 'total' ? 'Valor total (R$)' : 'Valor da parcela (R$)' }}
          </label>
          <input
            v-model="amountInput"
            type="text"
            inputmode="decimal"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Quantidade de parcelas</label>
          <input
            v-model.number="installmentTotal"
            type="number"
            min="1"
            max="48"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Categoria (opcional)</label>
          <select
            v-model="categoryId"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          >
            <option value="">Sem categoria</option>
            <option v-for="cat in expenseCategories" :key="cat.id" :value="cat.id">
              {{ cat.parent_name ? `${cat.parent_name}: ${cat.name}` : cat.name }}
            </option>
          </select>
        </div>
      </div>

      <div
        v-if="livePreview"
        class="rounded-xl border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2.5 text-xs text-[#596070]"
      >
        <template v-if="installmentTotal <= 1">
          Lançamento à vista de
          <strong class="font-mono-num text-[#12151C]">{{ formatCentsToBRL(livePreview.totalCents) }}</strong>
          na fatura de
          <strong class="font-mono-num text-[#12151C]">{{ formatStatementMonthPT(statementMonth) }}</strong>.
        </template>
        <template v-else-if="amountMode === 'installment'">
          Serão geradas
          <strong class="font-mono-num text-[#12151C]">{{ installmentTotal }}x</strong> de
          <strong class="font-mono-num text-[#12151C]">{{ formatCentsToBRL(livePreview.regularParcelCents) }}</strong>
          (total da compra:
          <strong class="font-mono-num text-[#1C3294]">{{ formatCentsToBRL(livePreview.totalCents) }}</strong>),
          iniciando em <strong class="font-mono-num text-[#12151C]">{{ formatStatementMonthPT(statementMonth) }}</strong>.
        </template>
        <template v-else>
          Total de
          <strong class="font-mono-num text-[#1C3294]">{{ formatCentsToBRL(livePreview.totalCents) }}</strong>
          dividido em <strong class="font-mono-num text-[#12151C]">{{ installmentTotal }}x</strong> de
          <strong class="font-mono-num text-[#12151C]">{{ formatCentsToBRL(livePreview.regularParcelCents) }}</strong>
          <template v-if="livePreview.firstParcelCents !== livePreview.regularParcelCents">
            (1ª parcela de {{ formatCentsToBRL(livePreview.firstParcelCents) }})
          </template>
          iniciando em <strong class="font-mono-num text-[#12151C]">{{ formatStatementMonthPT(statementMonth) }}</strong>.
        </template>
      </div>

      <div class="grid gap-3 sm:grid-cols-2">
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Data da compra</label>
          <input
            v-model="purchasedOn"
            type="date"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          />
        </div>
        <div>
          <div class="mb-1 flex items-center justify-between">
            <label class="text-xs font-semibold text-[#596070]">Mês da 1ª fatura</label>
            <button
              v-if="manualMonthEdited"
              type="button"
              class="text-[11px] font-semibold text-[#1C3294] hover:underline"
              @click="manualMonthEdited = false; recalculateStatementMonth()"
            >
              Calcular automático
            </button>
          </div>
          <input
            v-model="statementMonth"
            type="month"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
            @input="manualMonthEdited = true"
          />
        </div>
      </div>

      <div>
        <label class="mb-1 block text-xs font-semibold text-[#596070]">Observações (opcional)</label>
        <input
          v-model="notes"
          type="text"
          maxlength="2000"
          class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
        />
      </div>

      <p
        v-if="errorMsg"
        class="rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-3 py-2 text-xs text-[#B93131]"
      >
        {{ errorMsg }}
      </p>

      <div class="flex justify-end gap-2 pt-2">
        <button
          type="button"
          class="rounded-lg border border-[#DFE3EA] bg-white px-4 py-2 text-sm font-medium text-[#596070] hover:bg-[#ECEDF1]"
          @click="emit('close')"
        >
          Cancelar
        </button>
        <button
          type="submit"
          :disabled="saving"
          class="rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573] disabled:opacity-50"
        >
          {{ saving ? 'Lançando...' : 'Confirmar compra' }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
