<script setup lang="ts">
import { computed } from 'vue'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import { formatCentsToBRL, formatDateBR } from '@/shared/utils/money'
import type { MetricResult, TableResult, VisualConfig } from '../types'

interface Props {
  result: MetricResult
  visualConfig: VisualConfig
  widgetTitle?: string
}

const props = defineProps<Props>()
const workspaceStore = useWorkspaceStore()

const table = computed(() => (props.result.kind === 'table' ? (props.result as TableResult) : null))
</script>

<template>
  <div v-if="table && table.rows.length > 0" class="h-full overflow-y-auto pr-1">
    <div class="space-y-2 sm:hidden">
      <div
        v-for="row in table.rows"
        :key="`mob-${row.id}`"
        class="rounded-xl border border-[#ECEDF1] bg-[#FAFBFD] px-3 py-2.5 text-xs"
      >
        <div class="flex items-start justify-between gap-2">
          <p class="min-w-0 flex-1 break-words font-semibold text-[#12151C]">
            {{ row.description }}
          </p>
          <span
            class="font-mono-num shrink-0 font-bold"
            :class="
              row.type === 'transfer'
                ? 'text-[#1C3294]'
                : row.direction === 'in'
                  ? 'text-[#157A4B]'
                  : 'text-[#B93131]'
            "
          >
            {{ row.direction === 'in' ? '+' : '-' }} {{ formatCentsToBRL(row.amount_cents) }}
          </span>
        </div>
        <div class="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#596070]">
          <span
            v-if="row.category_name"
            class="inline-flex items-center gap-1 rounded bg-white px-1.5 py-0.5 font-medium text-[#12151C]"
          >
            <span
              class="h-1.5 w-1.5 rounded-full"
              :style="{ backgroundColor: row.category_color ?? '#596070' }"
            />
            {{ row.category_name }}
          </span>
          <span v-else class="text-[#7B8292]">
            {{ row.type === 'transfer' ? 'Transferência' : 'Sem categoria' }}
          </span>
          <span class="font-mono-num">{{ formatDateBR(row.occurred_on) }} · {{ row.account_name }}</span>
        </div>
      </div>
    </div>

    <table class="hidden min-w-full divide-y divide-[#ECEDF1] text-left text-xs sm:table">
      <thead class="sticky top-0 bg-white text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
        <tr>
          <th class="py-2 pr-3">Data</th>
          <th class="py-2 pr-3">Descrição</th>
          <th class="py-2 pr-3">Categoria</th>
          <th class="py-2 pr-3">Conta</th>
          <th class="py-2 text-right">Valor</th>
        </tr>
      </thead>
      <tbody class="divide-y divide-[#ECEDF1]">
        <tr v-for="row in table.rows" :key="row.id" class="transition-colors hover:bg-[#FAFBFD]">
          <td class="font-mono-num whitespace-nowrap py-2.5 pr-3 text-[#596070]">
            {{ formatDateBR(row.occurred_on) }}
          </td>
          <td class="max-w-[240px] truncate py-2.5 pr-3 font-medium text-[#12151C]">
            {{ row.description }}
          </td>
          <td class="py-2.5 pr-3">
            <span
              v-if="row.category_name"
              class="inline-flex items-center gap-1.5 rounded-md bg-[#ECEDF1] px-2 py-0.5 text-[11px] font-medium text-[#12151C]"
            >
              <span
                class="h-1.5 w-1.5 rounded-full"
                :style="{ backgroundColor: row.category_color ?? '#596070' }"
              />
              {{ row.category_name }}
            </span>
            <span v-else class="text-[#7B8292]">
              {{ row.type === 'transfer' ? 'Transferência' : 'Sem categoria' }}
            </span>
          </td>
          <td class="whitespace-nowrap py-2.5 pr-3 text-[#596070]">{{ row.account_name }}</td>
          <td
            class="font-mono-num whitespace-nowrap py-2.5 text-right font-semibold"
            :class="
              row.type === 'transfer'
                ? 'text-[#1C3294]'
                : row.direction === 'in'
                  ? 'text-[#157A4B]'
                  : 'text-[#B93131]'
            "
          >
            {{ row.direction === 'in' ? '+' : '-' }} {{ formatCentsToBRL(row.amount_cents) }}
          </td>
        </tr>
      </tbody>
    </table>
  </div>
  <div v-else class="flex h-full flex-col items-start justify-center gap-2 px-1">
    <p class="text-sm font-medium text-[#596070]">
      Nenhum lançamento encontrado para os filtros aplicados.
    </p>
    <button
      type="button"
      class="inline-flex items-center rounded-lg bg-[#ECEDF1] px-3 py-1.5 text-xs font-semibold text-[#1C3294] transition-colors hover:bg-[#E4E7EE]"
      @click="workspaceStore.setSection('transactions')"
    >
      Ir para Lançamentos
    </button>
  </div>
</template>
