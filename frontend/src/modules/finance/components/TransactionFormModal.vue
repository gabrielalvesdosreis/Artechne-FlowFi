<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import { ApiError } from '@/shared/api/client'
import { centsToInputValue, parseBRLInputToCents, todayISODate } from '@/shared/utils/money'
import { transactionsApi } from '../api'
import { useFinanceStore } from '../stores/financeStore'
import type { EntryType, Transaction, TransactionStatus } from '../types'

interface Props {
  open: boolean
  editing?: Transaction | null
}

const props = withDefaults(defineProps<Props>(), {
  editing: null,
})

const emit = defineEmits<{
  close: []
  saved: []
}>()

const financeStore = useFinanceStore()

const type = ref<EntryType>('expense')
const accountId = ref<number | ''>('')
const categoryId = ref<number | ''>('')
const amountInput = ref('')
const occurredOn = ref(todayISODate())
const description = ref('')
const notes = ref('')
const status = ref<TransactionStatus>('settled')
const saving = ref(false)
const formError = ref<string | null>(null)

const availableCategories = computed(() => financeStore.categoriesByKind(type.value))

watch(
  () => [props.open, props.editing] as const,
  ([isOpen]) => {
    if (!isOpen) return
    formError.value = null

    if (props.editing && props.editing.type !== 'transfer') {
      type.value = props.editing.type
      accountId.value = props.editing.account_id
      categoryId.value = props.editing.category_id ?? ''
      amountInput.value = centsToInputValue(props.editing.amount_cents)
      occurredOn.value = props.editing.occurred_on
      description.value = props.editing.description
      notes.value = props.editing.notes ?? ''
      status.value = props.editing.status
      return
    }

    type.value = 'expense'
    accountId.value = financeStore.activeAccounts[0]?.id ?? ''
    categoryId.value = ''
    amountInput.value = ''
    occurredOn.value = todayISODate()
    description.value = ''
    notes.value = ''
    status.value = 'settled'
  },
)

watch(type, () => {
  if (categoryId.value === '') return
  const stillMatches = availableCategories.value.some((c) => c.id === categoryId.value)
  if (!stillMatches) categoryId.value = ''
})

async function handleSubmit() {
  formError.value = null
  if (accountId.value === '') {
    formError.value = 'Selecione uma conta.'
    return
  }

  const cents = parseBRLInputToCents(amountInput.value, false)
  if (cents === null || cents <= 0) {
    formError.value = 'Informe um valor válido maior que zero (ex.: 125,50).'
    return
  }

  if (!description.value.trim()) {
    formError.value = 'Informe uma descrição.'
    return
  }

  saving.value = true
  try {
    const payload = {
      account_id: Number(accountId.value),
      category_id: categoryId.value === '' ? null : Number(categoryId.value),
      type: type.value,
      amount_cents: cents,
      occurred_on: occurredOn.value,
      description: description.value.trim(),
      notes: notes.value.trim() || null,
      status: status.value,
    }

    if (props.editing) {
      await transactionsApi.update(props.editing.id, payload)
    } else {
      await transactionsApi.create(payload)
    }
    emit('saved')
    emit('close')
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Erro ao salvar lançamento.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <BaseModal
    :open="open"
    :title="editing ? 'Editar lançamento' : 'Novo lançamento'"
    @close="emit('close')"
  >
    <form class="space-y-4" @submit.prevent="handleSubmit">
      <div class="grid grid-cols-2 gap-1 rounded-xl bg-[#ECEDF1] p-1">
        <button
          type="button"
          class="rounded-lg py-2 text-sm font-semibold transition-colors"
          :class="
            type === 'expense'
              ? 'bg-white text-[#B93131] shadow-xs'
              : 'text-[#596070] hover:text-[#12151C]'
          "
          @click="type = 'expense'"
        >
          Despesa
        </button>
        <button
          type="button"
          class="rounded-lg py-2 text-sm font-semibold transition-colors"
          :class="
            type === 'income'
              ? 'bg-white text-[#157A4B] shadow-xs'
              : 'text-[#596070] hover:text-[#12151C]'
          "
          @click="type = 'income'"
        >
          Receita
        </button>
      </div>

      <div>
        <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Descrição</label>
        <input
          v-model="description"
          type="text"
          maxlength="255"
          required
          placeholder="Ex.: Supermercado, Salário"
          class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-sm text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:bg-white focus:outline-none"
        />
      </div>

      <div class="grid grid-cols-2 gap-4">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Valor (R$)</label>
          <input
            v-model="amountInput"
            type="text"
            inputmode="decimal"
            required
            placeholder="0,00"
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-sm text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          />
        </div>
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Data</label>
          <input
            v-model="occurredOn"
            type="date"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          />
        </div>
      </div>

      <div class="grid grid-cols-2 gap-4">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Conta</label>
          <select
            v-model="accountId"
            required
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          >
            <option value="" disabled>Selecione...</option>
            <option v-for="acc in financeStore.activeAccounts" :key="acc.id" :value="acc.id">
              {{ acc.name }}
            </option>
          </select>
        </div>

        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Categoria</label>
          <select
            v-model="categoryId"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          >
            <option value="">Sem categoria</option>
            <option v-for="cat in availableCategories" :key="cat.id" :value="cat.id">
              {{ cat.parent_name ? `${cat.parent_name}: ${cat.name}` : cat.name }}
            </option>
          </select>
        </div>
      </div>

      <div class="grid grid-cols-2 gap-4">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Status</label>
          <select
            v-model="status"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          >
            <option value="settled">Efetivado</option>
            <option value="pending">Pendente</option>
          </select>
        </div>
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Observações</label>
          <input
            v-model="notes"
            type="text"
            placeholder="Opcional"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-sm text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:bg-white focus:outline-none"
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
          @click="emit('close')"
        >
          Cancelar
        </button>
        <button
          type="submit"
          :disabled="saving"
          class="rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573] disabled:opacity-50"
        >
          {{ saving ? 'Salvando...' : editing ? 'Salvar alterações' : 'Registrar lançamento' }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
