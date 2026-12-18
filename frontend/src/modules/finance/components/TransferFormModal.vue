<script setup lang="ts">
import { ref, watch } from 'vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import DatePickerField from '@/shared/components/DatePickerField.vue'
import { ApiError } from '@/shared/api/client'
import { centsToInputValue, parseBRLInputToCents, todayISODate } from '@/shared/utils/money'
import { transactionsApi } from '../api'
import { useFinanceStore } from '../stores/financeStore'
import type { Transaction, TransactionStatus } from '../types'

interface Props {
  open: boolean
  editingLeg?: Transaction | null
}

const props = withDefaults(defineProps<Props>(), {
  editingLeg: null,
})

const emit = defineEmits<{
  close: []
  saved: [message: string]
}>()

const financeStore = useFinanceStore()

const sourceAccountId = ref<number | ''>('')
const destinationAccountId = ref<number | ''>('')
const amountInput = ref('')
const occurredOn = ref(todayISODate())
const description = ref('Transferência entre contas')
const notes = ref('')
const status = ref<TransactionStatus>('settled')
const saving = ref(false)
const formError = ref<string | null>(null)

watch(
  () => [props.open, props.editingLeg] as const,
  ([isOpen]) => {
    if (!isOpen) return
    formError.value = null

    if (props.editingLeg && props.editingLeg.type === 'transfer') {
      const leg = props.editingLeg
      const counterpart = leg.counterpart_account_id ?? ''
      if (leg.direction === 'out') {
        sourceAccountId.value = leg.account_id
        destinationAccountId.value = counterpart
      } else {
        sourceAccountId.value = counterpart
        destinationAccountId.value = leg.account_id
      }
      amountInput.value = centsToInputValue(leg.amount_cents)
      occurredOn.value = leg.occurred_on
      description.value = leg.description
      notes.value = leg.notes ?? ''
      status.value = leg.status
      return
    }

    const active = financeStore.activeAccounts
    sourceAccountId.value = active[0]?.id ?? ''
    destinationAccountId.value = active[1]?.id ?? ''
    amountInput.value = ''
    occurredOn.value = todayISODate()
    description.value = 'Transferência entre contas'
    notes.value = ''
    status.value = 'settled'
  },
)

async function handleSubmit() {
  formError.value = null
  if (sourceAccountId.value === '' || destinationAccountId.value === '') {
    formError.value = 'Selecione a conta de origem e a conta de destino.'
    return
  }
  if (sourceAccountId.value === destinationAccountId.value) {
    formError.value = 'Conta de origem e destino devem ser diferentes.'
    return
  }

  const cents = parseBRLInputToCents(amountInput.value, false)
  if (cents === null || cents <= 0) {
    formError.value = 'Informe um valor válido maior que zero.'
    return
  }

  saving.value = true
  try {
    const payload = {
      source_account_id: Number(sourceAccountId.value),
      destination_account_id: Number(destinationAccountId.value),
      amount_cents: cents,
      occurred_on: occurredOn.value,
      description: description.value.trim() || 'Transferência entre contas',
      notes: notes.value.trim() || null,
      status: status.value,
    }

    if (props.editingLeg?.transfer_group_id) {
      await transactionsApi.updateTransfer(props.editingLeg.transfer_group_id, payload)
      emit('saved', 'Transferência atualizada.')
    } else {
      await transactionsApi.createTransfer(payload)
      emit('saved', 'Transferência registrada.')
    }
    emit('close')
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Erro ao salvar transferência.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <BaseModal
    :open="open"
    :title="editingLeg ? 'Editar transferência' : 'Nova transferência'"
    @close="emit('close')"
  >
    <form class="space-y-4" @submit.prevent="handleSubmit">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Conta de origem</label>
          <select
            v-model="sourceAccountId"
            required
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
          >
            <option value="" disabled>Selecione...</option>
            <option v-for="acc in financeStore.activeAccounts" :key="acc.id" :value="acc.id">
              {{ acc.name }}
            </option>
          </select>
        </div>

        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Conta de destino</label>
          <select
            v-model="destinationAccountId"
            required
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
          >
            <option value="" disabled>Selecione...</option>
            <option v-for="acc in financeStore.activeAccounts" :key="acc.id" :value="acc.id">
              {{ acc.name }}
            </option>
          </select>
        </div>
      </div>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Valor (R$)</label>
          <input
            v-model="amountInput"
            type="text"
            inputmode="decimal"
            required
            placeholder="0,00"
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-base text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
          />
        </div>
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Data</label>
          <DatePickerField v-model="occurredOn" required aria-label="Data da transferência" />
        </div>
      </div>

      <div>
        <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Descrição</label>
        <input
          v-model="description"
          type="text"
          maxlength="255"
          required
          class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
        />
      </div>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Status</label>
          <select
            v-model="status"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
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
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-base text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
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
          {{ saving ? 'Salvando...' : editingLeg ? 'Atualizar transferência' : 'Registrar transferência' }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
