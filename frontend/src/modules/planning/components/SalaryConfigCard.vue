<script setup lang="ts">
import { CalendarClock, CheckCircle2, Pencil, Wallet } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import { ApiError } from '@/shared/api/client'
import { centsToInputValue, formatCentsToBRL, formatDateBR, parseBRLInputToCents } from '@/shared/utils/money'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import { planningApi } from '../api'
import type { PaydayRule, ReserveStrategy, SalaryProfile } from '../types'

interface Props {
  salary: SalaryProfile | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  updated: []
}>()

const financeStore = useFinanceStore()
const workspaceStore = useWorkspaceStore()

const editOpen = ref(false)
const receiveOpen = ref(false)
const saving = ref(false)
const errorMsg = ref<string | null>(null)
const receiveSuccess = ref<string | null>(null)

const name = ref('Salário Principal')
const amountInput = ref('0,00')
const paydayRule = ref<PaydayRule>('manual')
const paydayValue = ref<number>(5)
const nextPaydayOn = ref<string>('')
const targetAccountId = ref<number | ''>('')
const reserveStrategy = ref<ReserveStrategy>('surplus')
const reserveInput = ref('0,00')
const safetyBufferInput = ref('0,00')

const receiveDate = ref(new Date().toISOString().slice(0, 10))
const receiveAmountInput = ref('0,00')
const receiveAccountId = ref<number | ''>('')
const receiveCategoryId = ref<number | ''>('')

const incomeCategories = computed(() => financeStore.categoriesByKind('income'))

const paydaySummary = computed(() => {
  if (!props.salary) return 'Não configurado'
  if (props.salary.payday_rule === 'manual') {
    return props.salary.next_payday_on
      ? `Manual (previsto ${formatDateBR(props.salary.next_payday_on)})`
      : 'Em aberto (preencher quando cair)'
  }
  if (props.salary.payday_rule === 'business_day') {
    const resolved = props.salary.resolved_payday_on
      ? ` (${formatDateBR(props.salary.resolved_payday_on)})`
      : ''
    return `${props.salary.payday_value}º dia útil${resolved}`
  }
  const resolved = props.salary.resolved_payday_on
    ? ` (${formatDateBR(props.salary.resolved_payday_on)})`
    : ''
  return `Todo dia ${props.salary.payday_value}${resolved}`
})

const reserveStrategyLabel = computed(() => {
  if (!props.salary) return 'Toda a sobra após compromissos'
  if (props.salary.reserve_strategy === 'fixed_amount') {
    return `Meta fixa de ${formatCentsToBRL(props.salary.reserve_value)}`
  }
  if (props.salary.reserve_strategy === 'percent') {
    return `${(props.salary.reserve_value / 100).toFixed(1).replace('.', ',')}% do salário`
  }
  return 'Toda a sobra após contas e margem'
})

watch(
  () => props.salary,
  (val) => {
    if (!val) return
    name.value = val.name
    amountInput.value = centsToInputValue(val.amount_cents)
  },
  { immediate: true },
)

function openEditModal() {
  errorMsg.value = null
  if (props.salary) {
    name.value = props.salary.name
    amountInput.value = centsToInputValue(props.salary.amount_cents)
    paydayRule.value = props.salary.payday_rule
    paydayValue.value = props.salary.payday_value ?? 5
    nextPaydayOn.value = props.salary.next_payday_on ?? ''
    targetAccountId.value = props.salary.target_account_id
    reserveStrategy.value = props.salary.reserve_strategy
    reserveInput.value =
      props.salary.reserve_strategy === 'percent'
        ? (props.salary.reserve_value / 100).toFixed(2).replace('.', ',')
        : centsToInputValue(props.salary.reserve_value)
    safetyBufferInput.value = centsToInputValue(props.salary.safety_buffer_cents)
  } else {
    name.value = 'Salário Principal'
    amountInput.value = '0,00'
    paydayRule.value = 'manual'
    paydayValue.value = 5
    nextPaydayOn.value = ''
    targetAccountId.value = financeStore.activeAccounts[0]?.id ?? ''
    reserveStrategy.value = 'surplus'
    reserveInput.value = '0,00'
    safetyBufferInput.value = '0,00'
  }
  editOpen.value = true
}

function openReceiveModal() {
  if (!props.salary) return
  errorMsg.value = null
  receiveDate.value = new Date().toISOString().slice(0, 10)
  receiveAmountInput.value = centsToInputValue(props.salary.amount_cents)
  receiveAccountId.value = props.salary.target_account_id
  receiveCategoryId.value = ''
  receiveOpen.value = true
}

async function handleSaveSalary() {
  errorMsg.value = null
  if (!targetAccountId.value) {
    errorMsg.value = 'Cadastre e selecione uma conta bancária primeiro.'
    return
  }
  const amountCents = parseBRLInputToCents(amountInput.value)
  const safetyCents = parseBRLInputToCents(safetyBufferInput.value || '0')
  const parsedReserve =
    reserveStrategy.value !== 'surplus' ? parseBRLInputToCents(reserveInput.value || '0') : 0

  if (amountCents === null || amountCents <= 0) {
    errorMsg.value = 'Informe um salário válido maior que zero.'
    return
  }
  if (safetyCents === null || safetyCents < 0) {
    errorMsg.value = 'Margem mínima inválida.'
    return
  }
  if (parsedReserve === null || parsedReserve < 0) {
    errorMsg.value = 'Meta de reserva inválida.'
    return
  }
  const reserveVal = parsedReserve

  saving.value = true
  try {
    await planningApi.upsertSalary({
      name: name.value.trim() || 'Salário Principal',
      amount_cents: amountCents,
      payday_rule: paydayRule.value,
      payday_value: paydayRule.value === 'manual' ? null : Number(paydayValue.value),
      next_payday_on: nextPaydayOn.value ? nextPaydayOn.value : null,
      target_account_id: Number(targetAccountId.value),
      reserve_strategy: reserveStrategy.value,
      reserve_value: reserveVal,
      safety_buffer_cents: Math.max(0, safetyCents),
      is_active: true,
    })
    editOpen.value = false
    emit('updated')
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.message : 'Erro ao salvar salário.'
  } finally {
    saving.value = false
  }
}

async function handleReceiveSalary() {
  errorMsg.value = null
  const amountCents = parseBRLInputToCents(receiveAmountInput.value)
  if (amountCents === null || amountCents <= 0) {
    errorMsg.value = 'Informe um valor positivo válido.'
    return
  }

  saving.value = true
  try {
    await planningApi.receiveSalary({
      received_on: receiveDate.value,
      amount_cents: amountCents,
      account_id: receiveAccountId.value ? Number(receiveAccountId.value) : null,
      category_id: receiveCategoryId.value ? Number(receiveCategoryId.value) : null,
    })
    receiveOpen.value = false
    receiveSuccess.value = `Recebimento de ${formatCentsToBRL(amountCents)} registrado na conta.`
    window.setTimeout(() => {
      receiveSuccess.value = null
    }, 3500)
    await financeStore.refreshAccounts(true)
    emit('updated')
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.message : 'Erro ao registrar recebimento.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="surface-card rounded-2xl p-5">
    <div class="flex flex-wrap items-start justify-between gap-3 border-b border-[#ECEDF1] pb-4">
      <div>
        <p class="text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
          Renda principal
        </p>
        <h2 class="mt-0.5 text-base font-bold text-[#12151C]">
          {{ salary ? salary.name : 'Salário não configurado' }}
        </h2>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <button
          v-if="salary"
          type="button"
          class="inline-flex items-center gap-1.5 rounded-lg bg-[#157A4B] px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-[#11633D]"
          @click="openReceiveModal"
        >
          <CheckCircle2 class="h-3.5 w-3.5" :stroke-width="2" />
          Caiu o salário
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-3 py-1.5 text-xs font-semibold text-[#12151C] transition-colors hover:bg-[#ECEDF1]"
          @click="openEditModal"
        >
          <Pencil class="h-3.5 w-3.5 text-[#1C3294]" :stroke-width="1.8" />
          {{ salary ? 'Editar salário' : 'Configurar salário' }}
        </button>
      </div>
    </div>

    <p
      v-if="receiveSuccess"
      class="mt-3 rounded-lg border border-[#157A4B]/30 bg-[#157A4B]/10 px-3 py-2 text-xs font-medium text-[#157A4B]"
    >
      {{ receiveSuccess }}
    </p>

    <div v-if="salary" class="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <div>
        <span class="text-[11px] font-medium text-[#596070]">Valor base</span>
        <p class="font-mono-num mt-0.5 text-xl font-bold text-[#12151C]">
          {{ formatCentsToBRL(salary.amount_cents) }}
        </p>
      </div>

      <div>
        <span class="inline-flex items-center gap-1 text-[11px] font-medium text-[#596070]">
          <CalendarClock class="h-3.5 w-3.5" :stroke-width="1.8" />
          Quando cai
        </span>
        <p class="mt-0.5 text-sm font-semibold text-[#12151C]">{{ paydaySummary }}</p>
      </div>

      <div>
        <span class="inline-flex items-center gap-1 text-[11px] font-medium text-[#596070]">
          <Wallet class="h-3.5 w-3.5" :stroke-width="1.8" />
          Conta destino
        </span>
        <p class="mt-0.5 text-sm font-semibold text-[#12151C]">
          {{ salary.target_account_name ?? 'Não definida' }}
        </p>
      </div>

      <div>
        <span class="text-[11px] font-medium text-[#596070]">Estratégia de investimento</span>
        <p class="mt-0.5 text-sm font-semibold text-[#157A4B]">{{ reserveStrategyLabel }}</p>
        <p v-if="salary.safety_buffer_cents > 0" class="font-mono-num text-[11px] text-[#596070]">
          Margem em conta: {{ formatCentsToBRL(salary.safety_buffer_cents) }}
        </p>
      </div>
    </div>

    <div v-else class="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-[#FAFBFD] p-4">
      <p class="text-sm text-[#596070]">
        Cadastre seu salário base, escolha se a data fica em aberto para preencher quando cair e
        defina sua margem de segurança.
      </p>
      <button
        v-if="financeStore.activeAccounts.length === 0"
        type="button"
        class="rounded-lg bg-[#1C3294] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#142573]"
        @click="workspaceStore.openDrawer('accounts')"
      >
        Cadastrar conta primeiro
      </button>
    </div>

    <BaseModal :open="editOpen" title="Configurar salário e recebimento" @close="editOpen = false">
      <form class="space-y-4" @submit.prevent="handleSaveSalary">
        <div class="grid gap-3 sm:grid-cols-2">
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Descrição</label>
            <input
              v-model="name"
              type="text"
              required
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Valor líquido (R$)</label>
            <input
              v-model="amountInput"
              type="text"
              inputmode="decimal"
              required
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        <div class="grid gap-3 sm:grid-cols-2">
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Conta de recebimento</label>
            <select
              v-model="targetAccountId"
              required
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            >
              <option value="" disabled>Selecione uma conta</option>
              <option v-for="acc in financeStore.activeAccounts" :key="acc.id" :value="acc.id">
                {{ acc.name }}
              </option>
            </select>
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">
              Regra do dia do pagamento
            </label>
            <select
              v-model="paydayRule"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none"
            >
              <option value="manual">Em aberto (preencher quando cair)</option>
              <option value="fixed_day">Dia fixo do mês</option>
              <option value="business_day">N-ésimo dia útil</option>
            </select>
          </div>
        </div>

        <div v-if="paydayRule !== 'manual'" class="grid gap-3 sm:grid-cols-2">
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">
              {{ paydayRule === 'business_day' ? 'Qual dia útil (1 a 23)?' : 'Qual dia do mês (1 a 31)?' }}
            </label>
            <input
              v-model.number="paydayValue"
              type="number"
              min="1"
              :max="paydayRule === 'business_day' ? 23 : 31"
              required
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">
              Data prevista opcional
            </label>
            <input
              v-model="nextPaydayOn"
              type="date"
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
            />
          </div>
        </div>

        <div v-else>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">
            Data prevista manual (pode deixar em branco e preencher depois)
          </label>
          <input
            v-model="nextPaydayOn"
            type="date"
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
          />
        </div>

        <div class="grid gap-3 sm:grid-cols-2">
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">
              Quanto investir ao receber
            </label>
            <select
              v-model="reserveStrategy"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
            >
              <option value="surplus">Investir toda a sobra após compromissos</option>
              <option value="fixed_amount">Separar meta fixa em R$</option>
              <option value="percent">Separar percentual (%) do salário</option>
            </select>
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">
              Margem mínima em conta (R$)
            </label>
            <input
              v-model="safetyBufferInput"
              type="text"
              inputmode="decimal"
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
            />
          </div>
        </div>

        <div v-if="reserveStrategy !== 'surplus'">
          <label class="mb-1 block text-xs font-semibold text-[#596070]">
            {{
              reserveStrategy === 'percent'
                ? 'Percentual alvo de investimento (ex.: 20,00)'
                : 'Valor alvo mensal para investir (R$)'
            }}
          </label>
          <input
            v-model="reserveInput"
            type="text"
            inputmode="decimal"
            class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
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
            @click="editOpen = false"
          >
            Cancelar
          </button>
          <button
            type="submit"
            :disabled="saving"
            class="rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573] disabled:opacity-50"
          >
            {{ saving ? 'Salvando...' : 'Salvar salário' }}
          </button>
        </div>
      </form>
    </BaseModal>

    <BaseModal :open="receiveOpen" title="Registrar recebimento do salário" @close="receiveOpen = false">
      <form class="space-y-4" @submit.prevent="handleReceiveSalary">
        <div class="grid gap-3 sm:grid-cols-2">
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Data em que caiu</label>
            <input
              v-model="receiveDate"
              type="date"
              required
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Valor recebido (R$)</label>
            <input
              v-model="receiveAmountInput"
              type="text"
              inputmode="decimal"
              required
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
            />
          </div>
        </div>

        <div class="grid gap-3 sm:grid-cols-2">
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Conta</label>
            <select
              v-model="receiveAccountId"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
            >
              <option v-for="acc in financeStore.activeAccounts" :key="acc.id" :value="acc.id">
                {{ acc.name }}
              </option>
            </select>
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Categoria (opcional)</label>
            <select
              v-model="receiveCategoryId"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-sm text-[#12151C]"
            >
              <option value="">Sem categoria</option>
              <option v-for="cat in incomeCategories" :key="cat.id" :value="cat.id">
                {{ cat.name }}
              </option>
            </select>
          </div>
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
            @click="receiveOpen = false"
          >
            Cancelar
          </button>
          <button
            type="submit"
            :disabled="saving"
            class="rounded-lg bg-[#157A4B] px-4 py-2 text-sm font-semibold text-white hover:bg-[#11633D] disabled:opacity-50"
          >
            {{ saving ? 'Lançando...' : 'Confirmar entrada em conta' }}
          </button>
        </div>
      </form>
    </BaseModal>
  </section>
</template>
