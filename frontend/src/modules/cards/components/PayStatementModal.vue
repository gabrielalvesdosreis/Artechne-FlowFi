<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import { ApiError } from '@/shared/api/client'
import { centsToInputValue, parseBRLInputToCents } from '@/shared/utils/money'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { cardsApi } from '../api'
import type { CardStatementCycle, CreditCard } from '../types'
import { formatStatementMonthPT } from '../utils'

interface Props {
  open: boolean
  card: CreditCard | null
  cycle: CardStatementCycle | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  close: []
  paid: []
}>()

const financeStore = useFinanceStore()

const accountId = ref<number | ''>('')
const paidOn = ref(new Date().toISOString().slice(0, 10))
const amountInput = ref('0,00')
const categoryId = ref<number | ''>('')
const notes = ref('')
const saving = ref(false)
const errorMsg = ref<string | null>(null)

const expenseCategories = computed(() => financeStore.categoriesByKind('expense'))

watch(
  () => [props.open, props.card, props.cycle] as const,
  ([isOpen, card, cycle]) => {
    if (!isOpen || !card || !cycle) return
    errorMsg.value = null
    accountId.value = card.default_account_id ?? financeStore.activeAccounts[0]?.id ?? ''
    paidOn.value = new Date().toISOString().slice(0, 10)
    amountInput.value = centsToInputValue(cycle.total_cents)
    categoryId.value = ''
    notes.value = ''
  },
  { immediate: true },
)

async function handleSubmit() {
  if (!props.card || !props.cycle) return
  errorMsg.value = null
  const amountCents = parseBRLInputToCents(amountInput.value)
  if (amountCents === null || amountCents <= 0) {
    errorMsg.value = 'Informe um valor válido maior que zero para pagar a fatura.'
    return
  }
  if (!accountId.value) {
    errorMsg.value = 'Selecione a conta bancária de origem do pagamento.'
    return
  }

  saving.value = true
  try {
    await cardsApi.payStatement(props.card.id, props.cycle.statement_month, {
      account_id: Number(accountId.value),
      paid_on: paidOn.value,
      amount_cents: amountCents,
      category_id: categoryId.value ? Number(categoryId.value) : null,
      notes: notes.value.trim() || null,
    })
    emit('paid')
    emit('close')
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.message : 'Erro ao registrar pagamento da fatura.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <BaseModal
    :open="open"
    :title="
      card && cycle
        ? `Pagar fatura ${card.name} · ${formatStatementMonthPT(cycle.statement_month)}`
        : 'Pagar fatura'
    "
    max-width-class="max-w-lg"
    @close="emit('close')"
  >
    <form class="space-y-4" @submit.prevent="handleSubmit">
      <p class="rounded-xl border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2.5 text-xs text-[#596070]">
        O pagamento cria um lançamento único de saída na conta selecionada e marca esta competência
        como quitada, liberando o limite sem duplicar nos seus gastos.
      </p>

      <div class="grid gap-3 sm:grid-cols-2">
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Conta debitada</label>
          <select
            v-model="accountId"
            required
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          >
            <option value="">Selecione uma conta</option>
            <option v-for="acc in financeStore.activeAccounts" :key="acc.id" :value="acc.id">
              {{ acc.name }}
            </option>
          </select>
        </div>
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Data do pagamento</label>
          <input
            v-model="paidOn"
            type="date"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          />
        </div>
      </div>

      <div class="grid gap-3 sm:grid-cols-2">
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Valor pago (R$)</label>
          <input
            v-model="amountInput"
            type="text"
            inputmode="decimal"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Categoria bancária (opcional)</label>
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
          class="rounded-lg bg-[#157A4B] px-4 py-2 text-sm font-semibold text-white hover:bg-[#11643D] disabled:opacity-50"
        >
          {{ saving ? 'Registrando...' : 'Confirmar pagamento' }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
