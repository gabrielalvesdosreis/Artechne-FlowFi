<script setup lang="ts">
import { ref, watch } from 'vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import ColorPalettePicker from '@/shared/components/ColorPalettePicker.vue'
import { ApiError } from '@/shared/api/client'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import type { OwnershipType } from '@/modules/finance/types'
import { centsToInputValue, parseBRLInputToCents } from '@/shared/utils/money'
import { cardsApi } from '../api'
import type { CreditCard } from '../types'

interface Props {
  open: boolean
  editing: CreditCard | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  close: []
  saved: [card: CreditCard]
}>()

const financeStore = useFinanceStore()

const name = ref('')
const ownershipType = ref<OwnershipType>('pf')
const limitInput = ref('3000,00')
const closingDay = ref(25)
const dueDay = ref(5)
const defaultAccountId = ref<number | ''>('')
const color = ref('#820AD1')
const notes = ref('')
const saving = ref(false)
const errorMsg = ref<string | null>(null)

watch(
  () => [props.open, props.editing] as const,
  ([isOpen, card]) => {
    if (!isOpen) return
    errorMsg.value = null
    if (card) {
      name.value = card.name
      ownershipType.value = card.ownership_type
      limitInput.value = centsToInputValue(card.limit_cents)
      closingDay.value = card.closing_day
      dueDay.value = card.due_day
      defaultAccountId.value = card.default_account_id ?? ''
      color.value = card.color
      notes.value = card.notes ?? ''
    } else {
      name.value = ''
      ownershipType.value = 'pf'
      limitInput.value = '3000,00'
      closingDay.value = 25
      dueDay.value = 5
      defaultAccountId.value = financeStore.activeAccounts[0]?.id ?? ''
      color.value = '#820AD1'
      notes.value = ''
    }
  },
  { immediate: true },
)

async function handleSubmit() {
  errorMsg.value = null
  const limitCents = parseBRLInputToCents(limitInput.value)
  if (limitCents === null || limitCents <= 0) {
    errorMsg.value = 'Informe um limite total válido maior que zero.'
    return
  }

  saving.value = true
  try {
    const payload = {
      name: name.value.trim(),
      ownership_type: ownershipType.value,
      limit_cents: limitCents,
      closing_day: Number(closingDay.value),
      due_day: Number(dueDay.value),
      default_account_id: defaultAccountId.value ? Number(defaultAccountId.value) : null,
      color: color.value,
      notes: notes.value.trim() || null,
    }
    const saved = props.editing
      ? await cardsApi.update(props.editing.id, payload)
      : await cardsApi.create(payload)
    emit('saved', saved)
    emit('close')
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.message : 'Erro ao salvar cartão de crédito.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <BaseModal
    :open="open"
    :title="editing ? 'Editar cartão de crédito' : 'Novo cartão de crédito'"
    max-width-class="max-w-lg"
    @close="emit('close')"
  >
    <form class="space-y-4" @submit.prevent="handleSubmit">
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

      <div class="grid gap-3 sm:grid-cols-2">
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Nome do cartão</label>
          <input
            v-model="name"
            type="text"
            required
            maxlength="80"
            placeholder="Ex.: Nubank, Caixa, Inter PJ"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Limite total (R$)</label>
          <input
            v-model="limitInput"
            type="text"
            inputmode="decimal"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
          />
        </div>
      </div>

      <div class="grid gap-3 sm:grid-cols-3">
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Dia de fechamento</label>
          <input
            v-model.number="closingDay"
            type="number"
            min="1"
            max="31"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Dia de vencimento</label>
          <input
            v-model.number="dueDay"
            type="number"
            min="1"
            max="31"
            required
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Conta padrão débito</label>
          <select
            v-model="defaultAccountId"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
          >
            <option value="">Selecionar ao pagar</option>
            <option v-for="acc in financeStore.activeAccounts" :key="acc.id" :value="acc.id">
              {{ acc.name }}
            </option>
          </select>
        </div>
      </div>

      <ColorPalettePicker v-model="color" label="Cor de identificação do cartão nos gráficos" />

      <div>
        <label class="mb-1 block text-xs font-semibold text-[#596070]">Observações (opcional)</label>
        <input
          v-model="notes"
          type="text"
          maxlength="2000"
          placeholder="Ex.: Melhor dia de compra dia 25"
          class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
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
          {{ saving ? 'Salvando...' : editing ? 'Salvar alterações' : 'Cadastrar cartão' }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
