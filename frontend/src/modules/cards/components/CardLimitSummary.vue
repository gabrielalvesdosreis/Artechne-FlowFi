<script setup lang="ts">
import { computed } from 'vue'
import { formatCentsToBRL } from '@/shared/utils/money'
import type { CreditCard } from '../types'
import { formatStatementMonthPT } from '../utils'

interface Props {
  card: CreditCard
}

const props = defineProps<Props>()

const limitSegments = computed(() => {
  const limit = Math.max(1, props.card.limit_cents)
  const currentActive = props.card.closed_unpaid_cents + props.card.current_statement_cents
  const currentPct = Math.min(100, (currentActive / limit) * 100)
  const futurePct = Math.min(
    Math.max(0, 100 - currentPct),
    (props.card.future_installments_cents / limit) * 100,
  )
  const usedPct = Math.min(100, Math.round((props.card.used_limit_cents / limit) * 100))
  return {
    currentActive,
    currentPct: Number(currentPct.toFixed(1)),
    futurePct: Number(futurePct.toFixed(1)),
    usedPct,
  }
})
</script>

<template>
  <section class="surface-card rounded-2xl p-4 sm:p-5">
    <div class="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
      <div class="flex min-w-0 items-start gap-3">
        <span
          class="mt-0.5 h-10 w-2.5 shrink-0 rounded-full"
          :style="{ backgroundColor: card.color }"
        />
        <div class="min-w-0">
          <div class="flex flex-wrap items-center gap-2">
            <h2 class="break-words text-lg font-bold text-[#12151C]">{{ card.name }}</h2>
            <span
              class="rounded px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider"
              :class="
                card.ownership_type === 'pj'
                  ? 'bg-[#1C3294]/10 text-[#1C3294]'
                  : 'bg-[#ECEDF1] text-[#596070]'
              "
            >
              {{ card.ownership_type.toUpperCase() }}
            </span>
            <span class="rounded-md bg-[#ECEDF1] px-2 py-0.5 text-[11px] font-semibold text-[#596070]">
              Fecha dia {{ card.closing_day }} / Vence dia {{ card.due_day }}
            </span>
          </div>
          <p class="mt-1 text-xs text-[#596070]">
            Ciclo aberto:
            <strong class="font-mono-num text-[#12151C]">{{ formatStatementMonthPT(card.current_statement_month) }}</strong>
            <template v-if="card.default_account_name">
              · Debita em <strong class="text-[#12151C]">{{ card.default_account_name }}</strong>
            </template>
          </p>
        </div>
      </div>

      <div class="grid grid-cols-1 gap-3 border-t border-[#ECEDF1] pt-3 sm:grid-cols-3 sm:gap-6 lg:border-t-0 lg:pt-0">
        <div class="min-w-0">
          <span class="block text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            Fatura atual
          </span>
          <span class="font-mono-num block truncate text-lg font-bold" :style="{ color: card.color }">
            {{ formatCentsToBRL(card.current_statement_cents) }}
          </span>
        </div>
        <div class="min-w-0">
          <span class="block text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            Parcelas futuras
          </span>
          <span class="font-mono-num block truncate text-lg font-bold text-[#596070]">
            {{ formatCentsToBRL(card.future_installments_cents) }}
          </span>
        </div>
        <div class="min-w-0">
          <span class="block text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            Limite disponível
          </span>
          <span
            class="font-mono-num block truncate text-lg font-bold"
            :class="card.available_limit_cents >= 0 ? 'text-[#157A4B]' : 'text-[#B93131]'"
          >
            {{ formatCentsToBRL(card.available_limit_cents) }}
          </span>
        </div>
      </div>
    </div>

    <div class="mt-4">
      <div class="mb-1.5 flex flex-wrap items-center justify-between gap-2 text-xs text-[#596070]">
        <span>
          Limite utilizado:
          <strong class="font-mono-num text-[#12151C]">{{ formatCentsToBRL(card.used_limit_cents) }}</strong>
          de
          <strong class="font-mono-num text-[#12151C]">{{ formatCentsToBRL(card.limit_cents) }}</strong>
          ({{ limitSegments.usedPct }}%)
        </span>
        <div class="flex flex-wrap items-center gap-3 text-[11px]">
          <span class="inline-flex items-center gap-1.5">
            <span class="h-2 w-2 rounded-sm" :style="{ backgroundColor: card.color }" />
            Fatura em aberto
          </span>
          <span class="inline-flex items-center gap-1.5">
            <span class="h-2 w-2 rounded-sm bg-[#94A3B8]" />
            Próximas parcelas
          </span>
          <span class="inline-flex items-center gap-1.5">
            <span class="h-2 w-2 rounded-sm bg-[#E2E6EE]" />
            Disponível
          </span>
        </div>
      </div>

      <div class="flex h-3 w-full overflow-hidden rounded-full bg-[#E2E6EE]">
        <div
          class="h-full transition-all duration-300"
          :style="{ width: `${limitSegments.currentPct}%`, backgroundColor: card.color }"
        />
        <div
          class="h-full bg-[#94A3B8] transition-all duration-300"
          :style="{ width: `${limitSegments.futurePct}%` }"
        />
      </div>
    </div>
  </section>
</template>
