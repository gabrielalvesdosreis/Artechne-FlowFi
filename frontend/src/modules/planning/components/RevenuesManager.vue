<script setup lang="ts">
import { BriefcaseBusiness, Check, Pencil, Plus, Trash2 } from '@lucide/vue'
import { ref } from 'vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import CategorySelectField from '@/shared/components/CategorySelectField.vue'
import DatePickerField from '@/shared/components/DatePickerField.vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
import { useToastStore } from '@/shared/stores/toastStore'
import {
  centsToInputValue,
  formatCentsToBRL,
  formatDateBR,
  parseBRLInputToCents,
} from '@/shared/utils/money'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { planningApi } from '../api'
import type { ExternalRevenue, ExternalRevenueStatus } from '../types'

interface Props {
  revenues: ExternalRevenue[]
}

defineProps<Props>()

const emit = defineEmits<{
  updated: []
}>()

const financeStore = useFinanceStore()
const toastStore = useToastStore()

const modalOpen = ref(false)
const editing = ref<ExternalRevenue | null>(null)
const saving = ref(false)
const errorMsg = ref<string | null>(null)
const actionError = ref<string | null>(null)

const description = ref('')
const clientName = ref('')
const amountInput = ref('0,00')
const expectedOn = ref(new Date().toISOString().slice(0, 10))
const status = ref<ExternalRevenueStatus>('expected')
const accountId = ref<number | ''>('')
const categoryId = ref<number | null>(null)

const STATUS_BADGE: Record<ExternalRevenueStatus, { label: string; cls: string }> = {
  expected: { label: 'Previsto', cls: 'bg-[#ECEDF1] text-[#596070]' },
  invoiced: { label: 'Faturado', cls: 'bg-[#1C3294]/10 text-[#1C3294]' },
  received: { label: 'Recebido', cls: 'bg-[#157A4B]/10 text-[#157A4B]' },
}

function openCreateModal() {
  editing.value = null
  description.value = ''
  clientName.value = ''
  amountInput.value = '0,00'
  expectedOn.value = new Date().toISOString().slice(0, 10)
  status.value = 'expected'
  accountId.value = financeStore.activeAccounts[0]?.id ?? ''
  categoryId.value = financeStore.categoriesByKind('income')[0]?.id ?? null
  errorMsg.value = null
  modalOpen.value = true
}

function openEditModal(item: ExternalRevenue) {
  editing.value = item
  description.value = item.description
  clientName.value = item.client_name ?? ''
  amountInput.value = centsToInputValue(item.amount_cents)
  expectedOn.value = item.expected_on
  status.value = item.status
  accountId.value = item.account_id
  categoryId.value = item.category_id ?? financeStore.categoriesByKind('income')[0]?.id ?? null
  errorMsg.value = null
  modalOpen.value = true
}

async function handleSave() {
  errorMsg.value = null
  if (!accountId.value) {
    errorMsg.value = 'Selecione uma conta destino.'
    return
  }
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
      client_name: clientName.value.trim() || null,
      amount_cents: amountCents,
      expected_on: expectedOn.value,
      status: status.value,
      account_id: Number(accountId.value),
      category_id: categoryId.value,
    }
    if (editing.value) {
      await planningApi.updateRevenue(editing.value.id, payload)
      toastStore.success('Faturamento externo atualizado.')
    } else {
      await planningApi.createRevenue(payload)
      toastStore.success('Faturamento externo cadastrado.')
    }
    modalOpen.value = false
    emit('updated')
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.message : 'Erro ao salvar faturamento.'
  } finally {
    saving.value = false
  }
}

async function handleReceive(item: ExternalRevenue) {
  actionError.value = null
  try {
    await planningApi.receiveRevenue(item.id, {})
    await financeStore.refreshAccounts(true)
    toastStore.success(`Recebimento de "${item.description}" lançado na conta.`)
    emit('updated')
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao confirmar recebimento.'
  }
}

async function handleDelete(item: ExternalRevenue) {
  if (!window.confirm(`Excluir faturamento externo "${item.description}"?`)) return
  actionError.value = null
  try {
    await planningApi.deleteRevenue(item.id)
    toastStore.success('Faturamento externo excluído.')
    emit('updated')
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao excluir faturamento.'
  }
}
</script>

<template>
  <section class="surface-card rounded-2xl p-4 sm:p-5">
    <div class="flex flex-col gap-3 border-b border-[#ECEDF1] pb-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="min-w-0">
        <h2 class="break-words text-base font-bold text-[#12151C]">Faturamentos externos</h2>
        <p class="mt-0.5 text-xs text-[#596070]">
          Projetos, freelas e serviços avulsos que somam na previsão de entradas e investimentos.
        </p>
      </div>
      <button
        v-if="revenues.length > 0"
        type="button"
        class="inline-flex min-h-[38px] shrink-0 items-center justify-center gap-1.5 rounded-lg border border-[#DFE3EA] bg-white px-3.5 py-2 text-xs font-semibold text-[#12151C] transition-colors hover:bg-[#ECEDF1] sm:min-h-0"
        @click="openCreateModal"
      >
        <Plus class="h-4 w-4 text-[#1C3294]" :stroke-width="2" />
        Novo faturamento
      </button>
    </div>

    <p
      v-if="actionError"
      class="mt-3 rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-3 py-2 text-xs text-[#B93131]"
    >
      {{ actionError }}
    </p>

    <EmptyState
      v-if="revenues.length === 0"
      class="mt-4"
      :icon="BriefcaseBusiness"
      title="Nenhum faturamento externo cadastrado"
      description="Lance projetos ou recebimentos extras para acompanhar o impacto na sua capacidade de aporte."
    >
      <template #action>
        <button
          type="button"
          class="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg bg-[#1C3294] px-4 py-2 text-xs font-semibold text-white hover:bg-[#142573]"
          @click="openCreateModal"
        >
          <Plus class="h-3.5 w-3.5" :stroke-width="2" />
          Novo faturamento
        </button>
      </template>
    </EmptyState>

    <template v-else>
      <div class="mt-4 divide-y divide-[#ECEDF1] md:hidden">
        <article
          v-for="rev in revenues"
          :key="`mob-rev-${rev.id}`"
          class="space-y-2 py-3 first:pt-1 last:pb-1"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0 flex-1">
              <p class="break-words text-sm font-semibold text-[#12151C]">{{ rev.description }}</p>
              <p v-if="rev.client_name" class="text-[11px] text-[#596070]">
                Cliente: {{ rev.client_name }}
              </p>
            </div>
            <p class="font-mono-num shrink-0 text-sm font-bold text-[#157A4B]">
              + {{ formatCentsToBRL(rev.amount_cents) }}
            </p>
          </div>

          <div class="flex flex-wrap items-center gap-1.5 text-xs">
            <span
              class="inline-flex items-center rounded-md px-2 py-0.5 font-medium"
              :class="STATUS_BADGE[rev.status].cls"
            >
              {{ STATUS_BADGE[rev.status].label }}
            </span>
            <span class="font-mono-num text-[#596070]">
              {{ formatDateBR(rev.received_on ?? rev.expected_on) }}
            </span>
            <span class="text-[#596070]">· {{ rev.account_name ?? '-' }}</span>
          </div>

          <div class="flex items-center justify-between pt-1">
            <button
              v-if="rev.transaction_id === null"
              type="button"
              class="inline-flex items-center gap-1 rounded-md border border-[#157A4B]/30 bg-[#157A4B]/10 px-2.5 py-1 text-xs font-semibold text-[#157A4B] hover:bg-[#157A4B]/20"
              @click="handleReceive(rev)"
            >
              <Check class="h-3 w-3" :stroke-width="2" />
              Receber em conta
            </button>
            <span v-else class="text-xs font-medium text-[#157A4B]">Baixado na conta</span>

            <div class="flex items-center gap-1">
              <button
                type="button"
                class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                aria-label="Editar faturamento"
                @click="openEditModal(rev)"
              >
                <Pencil class="h-4 w-4" :stroke-width="1.8" />
              </button>
              <button
                type="button"
                class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                aria-label="Excluir faturamento"
                @click="handleDelete(rev)"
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
              <th class="py-2.5 pr-4">Descrição / Cliente</th>
              <th class="py-2.5 pr-4">Previsão</th>
              <th class="py-2.5 pr-4">Conta</th>
              <th class="py-2.5 pr-4">Status</th>
              <th class="py-2.5 pr-4 text-right">Valor</th>
              <th class="py-2.5 text-right">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[#ECEDF1]">
            <tr v-for="rev in revenues" :key="rev.id" class="transition-colors hover:bg-[#FAFBFD]">
              <td class="py-3 pr-4">
                <p class="font-semibold text-[#12151C]">{{ rev.description }}</p>
                <p v-if="rev.client_name" class="text-[11px] text-[#596070]">
                  Cliente: {{ rev.client_name }}
                </p>
              </td>
              <td class="font-mono-num whitespace-nowrap py-3 pr-4 text-xs text-[#596070]">
                {{ formatDateBR(rev.received_on ?? rev.expected_on) }}
              </td>
              <td class="whitespace-nowrap py-3 pr-4 text-xs text-[#596070]">
                {{ rev.account_name ?? '-' }}
              </td>
              <td class="whitespace-nowrap py-3 pr-4">
                <span
                  class="inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium"
                  :class="STATUS_BADGE[rev.status].cls"
                >
                  {{ STATUS_BADGE[rev.status].label }}
                </span>
              </td>
              <td class="font-mono-num whitespace-nowrap py-3 pr-4 text-right font-semibold text-[#157A4B]">
                + {{ formatCentsToBRL(rev.amount_cents) }}
              </td>
              <td class="whitespace-nowrap py-3 text-right">
                <div class="inline-flex items-center gap-1">
                  <button
                    v-if="rev.transaction_id === null"
                    type="button"
                    class="inline-flex items-center gap-1 rounded-md border border-[#157A4B]/30 bg-[#157A4B]/10 px-2 py-1 text-xs font-semibold text-[#157A4B] hover:bg-[#157A4B]/20"
                    title="Confirmar recebimento em conta"
                    @click="handleReceive(rev)"
                  >
                    <Check class="h-3 w-3" :stroke-width="2" />
                    Receber
                  </button>
                  <button
                    type="button"
                    class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                    title="Editar"
                    @click="openEditModal(rev)"
                  >
                    <Pencil class="h-3.5 w-3.5" :stroke-width="1.8" />
                  </button>
                  <button
                    type="button"
                    class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                    title="Excluir"
                    @click="handleDelete(rev)"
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
      :title="editing ? 'Editar faturamento externo' : 'Novo faturamento externo'"
      @close="modalOpen = false"
    >
      <form class="space-y-4" @submit.prevent="handleSave">
        <div class="grid gap-3 sm:grid-cols-2">
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Descrição</label>
            <input
              v-model="description"
              type="text"
              required
              placeholder="Ex.: Consultoria Web, Sistema Sob Medida"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Cliente (opcional)</label>
            <input
              v-model="clientName"
              type="text"
              placeholder="Ex.: Cliente Alfa"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
            />
          </div>
        </div>

        <div class="grid gap-3 sm:grid-cols-3">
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
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Data prevista</label>
            <DatePickerField v-model="expectedOn" required aria-label="Data prevista de recebimento" />
          </div>
          <div>
            <label class="mb-1 block text-xs font-semibold text-[#596070]">Status</label>
            <select
              v-model="status"
              class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
            >
              <option value="expected">Previsto</option>
              <option value="invoiced">Faturado</option>
              <option value="received">Recebido</option>
            </select>
          </div>
        </div>

        <div>
          <label class="mb-1 block text-xs font-semibold text-[#596070]">Conta destino</label>
          <select
            v-model="accountId"
            required
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] sm:text-sm"
          >
            <option value="" disabled>Selecione uma conta</option>
            <option v-for="acc in financeStore.activeAccounts" :key="acc.id" :value="acc.id">
              {{ acc.name }}
            </option>
          </select>
        </div>

        <CategorySelectField v-model="categoryId" kind="income" label="Categoria" required />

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
            {{ saving ? 'Salvando...' : 'Salvar faturamento' }}
          </button>
        </div>
      </form>
    </BaseModal>
  </section>
</template>
