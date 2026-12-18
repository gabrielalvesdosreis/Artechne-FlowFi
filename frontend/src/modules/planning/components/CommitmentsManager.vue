<script setup lang="ts">
import { Check, CreditCard, Pencil, Plus, Receipt, Trash2 } from '@lucide/vue'
import { ref } from 'vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import CategorySelectField from '@/shared/components/CategorySelectField.vue'
import ColorPalettePicker from '@/shared/components/ColorPalettePicker.vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
import { useToastStore } from '@/shared/stores/toastStore'
import { centsToInputValue, formatCentsToBRL, parseBRLInputToCents } from '@/shared/utils/money'
import { useCardsStore } from '@/modules/cards/cardsStore'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { planningApi } from '../api'
import type { CommitmentPaymentMethod, ExpenseNature, MonthlyCommitment } from '../types'

interface Props {
  commitments: MonthlyCommitment[]
  billingMonth: string
}

const props = defineProps<Props>()

const emit = defineEmits<{
  updated: []
}>()

const financeStore = useFinanceStore()
const cardsStore = useCardsStore()
const toastStore = useToastStore()

const modalOpen = ref(false)
const editing = ref<MonthlyCommitment | null>(null)
const saving = ref(false)
const errorMsg = ref<string | null>(null)
const actionError = ref<string | null>(null)

const description = ref('')
const amountInput = ref('0,00')
const dueDay = ref(10)
const paymentMethod = ref<CommitmentPaymentMethod>('boleto_debit')
const expenseNature = ref<ExpenseNature>('fixed')
const categoryId = ref<number | null>(null)
const accountId = ref<number | ''>('')
const creditCardId = ref<number | ''>('')
const cardLabel = ref('')
const color = ref('#0284C7')
const isActive = ref(true)

function openCreateModal() {
  editing.value = null
  description.value = ''
  amountInput.value = '0,00'
  dueDay.value = 10
  paymentMethod.value = 'boleto_debit'
  expenseNature.value = 'fixed'
  categoryId.value = financeStore.categoriesByKind('expense')[0]?.id ?? null
  accountId.value = financeStore.activeAccounts[0]?.id ?? ''
  creditCardId.value = ''
  cardLabel.value = ''
  color.value = '#0284C7'
  isActive.value = true
  errorMsg.value = null
  modalOpen.value = true
}

function openEditModal(item: MonthlyCommitment) {
  editing.value = item
  description.value = item.description
  amountInput.value = centsToInputValue(item.amount_cents)
  dueDay.value = item.due_day
  paymentMethod.value = item.payment_method
  expenseNature.value = item.expense_nature
  categoryId.value = item.category_id ?? financeStore.categoriesByKind('expense')[0]?.id ?? null
  accountId.value = item.account_id ?? ''
  creditCardId.value = item.credit_card_id ?? ''
  cardLabel.value = item.card_label ?? ''
  color.value = item.color
  isActive.value = item.is_active
  errorMsg.value = null
  modalOpen.value = true
}

function onPaymentMethodChange(method: CommitmentPaymentMethod) {
  paymentMethod.value = method
  if (method !== 'credit_card') {
    creditCardId.value = ''
  }
  if (!editing.value) {
    color.value = method === 'credit_card' ? '#820AD1' : '#0284C7'
  }
}

function onCardSelectChange(selectedValue: string) {
  creditCardId.value = selectedValue ? Number(selectedValue) : ''
  const selected = cardsStore.activeCards.find((c) => c.id === Number(selectedValue))
  if (selected) {
    if (!cardLabel.value.trim()) cardLabel.value = selected.name
    if (!editing.value) color.value = selected.color
  }
}

async function handleSave() {
  errorMsg.value = null
  if (categoryId.value === null) {
    errorMsg.value = 'Selecione ou crie uma categoria obrigatória.'
    return
  }

  const amountCents = parseBRLInputToCents(amountInput.value)
  if (amountCents === null || amountCents <= 0) {
    errorMsg.value = 'Informe um valor válido maior que zero.'
    return
  }

  saving.value = true
  try {
    const payload = {
      description: description.value.trim(),
      category_id: categoryId.value,
      amount_cents: amountCents,
      due_day: Number(dueDay.value),
      payment_method: paymentMethod.value,
      expense_nature: expenseNature.value,
      account_id: accountId.value ? Number(accountId.value) : null,
      credit_card_id:
        paymentMethod.value === 'credit_card' && creditCardId.value
          ? Number(creditCardId.value)
          : null,
      card_label: paymentMethod.value === 'credit_card' ? cardLabel.value.trim() || null : null,
      color: color.value,
      is_active: isActive.value,
    }
    if (editing.value) {
      await planningApi.updateCommitment(editing.value.id, payload)
      toastStore.success('Gasto mensal atualizado.')
    } else {
      await planningApi.createCommitment(payload)
      toastStore.success('Gasto mensal criado.')
    }
    modalOpen.value = false
    emit('updated')
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.message : 'Erro ao salvar gasto mensal.'
  } finally {
    saving.value = false
  }
}

async function handleSettle(item: MonthlyCommitment) {
  actionError.value = null
  try {
    await planningApi.settleCommitment(item.id, { billing_month: props.billingMonth })
    await financeStore.refreshAccounts(true)
    toastStore.success(`Gasto "${item.description}" efetivado em ${props.billingMonth}.`)
    emit('updated')
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Não foi possível efetivar o gasto.'
  }
}

async function handleDelete(item: MonthlyCommitment) {
  if (!window.confirm(`Remover o gasto recorrente "${item.description}"?`)) return
  actionError.value = null
  try {
    await planningApi.deleteCommitment(item.id)
    toastStore.success('Gasto mensal removido.')
    emit('updated')
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao excluir gasto.'
  }
}
</script>

<template>
  <section class="surface-card rounded-2xl p-4 sm:p-5">
    <div class="flex flex-col gap-3 border-b border-[#ECEDF1] pb-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="min-w-0">
        <h2 class="break-words text-base font-bold text-[#12151C]">Gastos mensais e contas recorrentes</h2>
        <p class="mt-0.5 text-xs text-[#596070]">
          Aluguel, luz, água, alimentação e reservas de cartão com dia do desconto e cor própria
          nos gráficos.
        </p>
      </div>
      <button
        v-if="commitments.length > 0"
        type="button"
        class="inline-flex min-h-[38px] shrink-0 items-center justify-center gap-1.5 rounded-lg bg-[#1C3294] px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#142573] sm:min-h-0"
        @click="openCreateModal"
      >
        <Plus class="h-4 w-4" :stroke-width="2" />
        Novo gasto mensal
      </button>
    </div>

    <p
      v-if="actionError"
      class="mt-3 rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-3 py-2 text-xs text-[#B93131]"
    >
      {{ actionError }}
    </p>

    <EmptyState
      v-if="commitments.length === 0"
      class="mt-4"
      :icon="Receipt"
      title="Nenhum gasto mensal cadastrado"
      description="Adicione suas contas fixas, gastos variáveis e faturas previstas para calcular quanto guardar ao receber o salário."
    >
      <template #action>
        <button
          type="button"
          class="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg bg-[#1C3294] px-4 py-2 text-xs font-semibold text-white hover:bg-[#142573]"
          @click="openCreateModal"
        >
          <Plus class="h-3.5 w-3.5" :stroke-width="2" />
          Adicionar primeiro gasto
        </button>
      </template>
    </EmptyState>

    <template v-else>
      <div class="mt-4 divide-y divide-[#ECEDF1] md:hidden">
        <article
          v-for="item in commitments"
          :key="`mob-comm-${item.id}`"
          class="space-y-2 py-3 first:pt-1 last:pb-1"
          :class="{ 'opacity-55': !item.is_active }"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="flex min-w-0 items-start gap-2">
              <span
                class="mt-1 h-3 w-3 shrink-0 rounded-sm border border-black/10"
                :style="{ backgroundColor: item.color }"
              />
              <div class="min-w-0">
                <p class="break-words text-sm font-semibold text-[#12151C]">{{ item.description }}</p>
                <p
                  v-if="item.credit_card_name || item.card_label || item.category_name"
                  class="text-[11px] text-[#596070]"
                >
                  {{
                    [item.credit_card_name ?? item.card_label, item.category_name]
                      .filter(Boolean)
                      .join(' · ')
                  }}
                </p>
              </div>
            </div>
            <p class="font-mono-num shrink-0 text-sm font-bold text-[#12151C]">
              {{ formatCentsToBRL(item.amount_cents) }}
            </p>
          </div>

          <div class="flex flex-wrap items-center gap-1.5 text-xs">
            <span class="font-mono-num rounded bg-[#ECEDF1] px-2 py-0.5 font-medium text-[#12151C]">
              Dia {{ String(item.due_day).padStart(2, '0') }}
            </span>
            <span
              class="inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-medium"
              :class="
                item.payment_method === 'credit_card'
                  ? 'bg-[#820AD1]/10 text-[#6D28D9]'
                  : 'bg-[#0284C7]/10 text-[#0369A1]'
              "
            >
              <CreditCard
                v-if="item.payment_method === 'credit_card'"
                class="h-3 w-3"
                :stroke-width="1.8"
              />
              {{ item.payment_method === 'credit_card' ? 'Cartão' : 'Boleto / Débito' }}
            </span>
            <span class="text-[#596070]">
              {{ item.expense_nature === 'fixed' ? 'Fixo' : 'Variável' }}
            </span>
          </div>

          <div class="flex items-center justify-between pt-1">
            <span
              v-if="item.settled_current_month"
              class="inline-flex items-center gap-1 rounded-md bg-[#157A4B]/10 px-2 py-0.5 text-xs font-semibold text-[#157A4B]"
            >
              <Check class="h-3 w-3" :stroke-width="2" />
              Efetivado no mês
            </span>
            <button
              v-else
              type="button"
              class="rounded-md border border-[#DFE3EA] bg-white px-2.5 py-1 text-xs font-semibold text-[#1C3294] transition-colors hover:bg-[#ECEDF1]"
              @click="handleSettle(item)"
            >
              Efetivar no mês
            </button>

            <div class="flex items-center gap-1">
              <button
                type="button"
                class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                title="Editar"
                aria-label="Editar gasto"
                @click="openEditModal(item)"
              >
                <Pencil class="h-4 w-4" :stroke-width="1.8" />
              </button>
              <button
                type="button"
                class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                title="Excluir"
                aria-label="Excluir gasto"
                @click="handleDelete(item)"
              >
                <Trash2 class="h-4 w-4" :stroke-width="1.8" />
              </button>
            </div>
          </div>
        </article>
      </div>

      <div class="mt-4 hidden overflow-x-auto md:block">
        <table class="min-w-full divide-y divide-[#ECEDF1] text-left text-sm">
          <thead class="text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            <tr>
              <th class="py-2.5 pr-4">Gasto / Conta</th>
              <th class="py-2.5 pr-4">Dia</th>
              <th class="py-2.5 pr-4">Forma</th>
              <th class="py-2.5 pr-4">Natureza</th>
              <th class="py-2.5 pr-4 text-right">Valor</th>
              <th class="py-2.5 pr-4">Mês atual</th>
              <th class="py-2.5 text-right">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[#ECEDF1]">
            <tr
              v-for="item in commitments"
              :key="item.id"
              class="transition-colors hover:bg-[#FAFBFD]"
              :class="{ 'opacity-55': !item.is_active }"
            >
              <td class="py-3 pr-4">
                <div class="flex items-center gap-2.5">
                  <span
                    class="h-3 w-3 shrink-0 rounded-sm border border-black/10"
                    :style="{ backgroundColor: item.color }"
                  />
                  <div class="min-w-0">
                    <p class="truncate font-semibold text-[#12151C]">{{ item.description }}</p>
                    <p
                      v-if="item.credit_card_name || item.card_label || item.category_name"
                      class="text-[11px] text-[#596070]"
                    >
                      {{
                        [item.credit_card_name ?? item.card_label, item.category_name]
                          .filter(Boolean)
                          .join(' · ')
                      }}
                    </p>
                  </div>
                </div>
              </td>

              <td class="font-mono-num whitespace-nowrap py-3 pr-4 text-xs text-[#12151C]">
                Dia {{ String(item.due_day).padStart(2, '0') }}
              </td>

              <td class="whitespace-nowrap py-3 pr-4">
                <span
                  class="inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs font-medium"
                  :class="
                    item.payment_method === 'credit_card'
                      ? 'bg-[#820AD1]/10 text-[#6D28D9]'
                      : 'bg-[#0284C7]/10 text-[#0369A1]'
                  "
                >
                  <CreditCard
                    v-if="item.payment_method === 'credit_card'"
                    class="h-3 w-3"
                    :stroke-width="1.8"
                  />
                  {{ item.payment_method === 'credit_card' ? 'Cartão de Crédito' : 'Boleto / Débito' }}
                </span>
              </td>

              <td class="whitespace-nowrap py-3 pr-4 text-xs text-[#596070]">
                {{ item.expense_nature === 'fixed' ? 'Fixo' : 'Variável' }}
              </td>

              <td class="font-mono-num whitespace-nowrap py-3 pr-4 text-right font-semibold text-[#12151C]">
                {{ formatCentsToBRL(item.amount_cents) }}
              </td>

              <td class="whitespace-nowrap py-3 pr-4">
                <span
                  v-if="item.settled_current_month"
                  class="inline-flex items-center gap-1 rounded-md bg-[#157A4B]/10 px-2 py-0.5 text-xs font-semibold text-[#157A4B]"
                >
                  <Check class="h-3 w-3" :stroke-width="2" />
                  Efetivado
                </span>
                <button
                  v-else
                  type="button"
                  class="rounded-md border border-[#DFE3EA] bg-white px-2.5 py-1 text-xs font-semibold text-[#1C3294] transition-colors hover:bg-[#ECEDF1]"
                  @click="handleSettle(item)"
                >
                  Efetivar no mês
                </button>
              </td>

              <td class="whitespace-nowrap py-3 text-right">
                <div class="inline-flex items-center gap-1">
                  <button
                    type="button"
                    class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                    title="Editar"
                    @click="openEditModal(item)"
                  >
                    <Pencil class="h-3.5 w-3.5" :stroke-width="1.8" />
                  </button>
                  <button
                    type="button"
                    class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                    title="Excluir"
                    @click="handleDelete(item)"
                  >
                    <Trash2 class="h-3.5 w-3.5" :stroke-width="1.8" />
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <BaseModal
      :open="modalOpen"
      :title="editing ? 'Editar gasto mensal' : 'Novo gasto mensal'"
      max-width-class="max-w-xl"
      @close="modalOpen = false"
    >
      <form class="space-y-4" @submit.prevent="handleSave">
        <div class="grid gap-3 sm:grid-cols-3">
          <div class="sm:col-span-2">
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Descrição</label>
            <input
              v-model="description"
              type="text"
              required
              placeholder="Ex.: Aluguel, Luz, Água, Cartão Nubank"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Valor (R$)</label>
            <input
              v-model="amountInput"
              type="text"
              inputmode="decimal"
              required
              class="font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
            />
          </div>
        </div>

        <div class="grid gap-3 sm:grid-cols-3">
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Dia do desconto</label>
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
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Forma de pagamento</label>
            <select
              :value="paymentMethod"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
              @change="onPaymentMethodChange(($event.target as HTMLSelectElement).value as CommitmentPaymentMethod)"
            >
              <option value="boleto_debit">Boleto / Débito em conta</option>
              <option value="credit_card">Cartão de Crédito</option>
            </select>
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Natureza</label>
            <select
              v-model="expenseNature"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
            >
              <option value="fixed">Gasto Fixo</option>
              <option value="variable">Gasto Variável</option>
            </select>
          </div>
        </div>

        <div class="grid gap-3 sm:grid-cols-2">
          <div v-if="paymentMethod === 'credit_card' && cardsStore.activeCards.length > 0">
            <label class="mb-1 block text-xs font-semibold text-[#596070]">
              Cartão vinculado (opcional)
            </label>
            <select
              :value="creditCardId"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
              @change="onCardSelectChange(($event.target as HTMLSelectElement).value)"
            >
              <option value="">Somente previsão sem cartão vinculado</option>
              <option v-for="card in cardsStore.activeCards" :key="card.id" :value="card.id">
                {{ card.name }}
              </option>
            </select>
          </div>
          <div v-if="paymentMethod === 'credit_card'">
            <label class="mb-1 block text-xs font-semibold text-[#596070]">
              Rótulo do cartão (opcional)
            </label>
            <input
              v-model="cardLabel"
              type="text"
              placeholder="Ex.: Nubank, Caixa, Inter"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
            />
          </div>
          <div class="sm:col-span-2">
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Conta de pagamento</label>
            <select
              v-model="accountId"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
            >
              <option value="">Usar conta do salário</option>
              <option v-for="acc in financeStore.activeAccounts" :key="acc.id" :value="acc.id">
                {{ acc.name }}
              </option>
            </select>
          </div>
        </div>

        <CategorySelectField v-model="categoryId" kind="expense" label="Categoria" required />

        <ColorPalettePicker v-model="color" label="Cor deste gasto nos gráficos" />

        <label class="flex items-center gap-2 text-xs font-medium text-[#596070]">
          <input
            v-model="isActive"
            type="checkbox"
            class="h-4 w-4 rounded border-[#DFE3EA] text-[#1C3294]"
          />
          Incluir nas previsões mensais e no cálculo do próximo salário
        </label>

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
            @click="modalOpen = false"
          >
            Cancelar
          </button>
          <button
            type="submit"
            :disabled="saving"
            class="rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573] disabled:opacity-50"
          >
            {{ saving ? 'Salvando...' : 'Salvar gasto' }}
          </button>
        </div>
      </form>
    </BaseModal>
  </section>
</template>
