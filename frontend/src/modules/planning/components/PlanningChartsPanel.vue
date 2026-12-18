<script setup lang="ts">
import { computed } from 'vue'
import { formatCentsToBRL } from '@/shared/utils/money'
import EChartCanvas from '@/modules/dashboards/widgets/EChartCanvas.vue'
import { buildEChartsOption } from '@/modules/dashboards/widgets/echartsMapper'
import type { PlanningOverview } from '../types'

interface Props {
  overview: PlanningOverview
}

const props = defineProps<Props>()

const allocationOption = computed(() => {
  const slices = props.overview.allocation_slices.filter((s) => s.amount_cents > 0)
  if (!slices.length) return null
  return buildEChartsOption(
    {
      kind: 'breakdown',
      metric: 'salary_allocation_breakdown',
      total_cents: slices.reduce((acc, s) => acc + s.amount_cents, 0),
      items: slices.map((s, idx) => ({
        key: `slice-${idx}`,
        label: s.label,
        value_cents: s.amount_cents,
        color: s.color,
      })),
    },
    { chart_type: 'donut', show_legend: true, palette: 'default' },
  )
})

const forecastOption = computed(() => {
  const pts = props.overview.forecast_months
  if (!pts.length) return null
  return buildEChartsOption(
    {
      kind: 'time_series',
      metric: 'investment_forecast_series',
      labels: pts.map((p) => p.month),
      series: [
        {
          name: 'Contas Fixas (Boleto)',
          color: '#0284C7',
          values_cents: pts.map((p) => p.boleto_fixed_cents),
        },
        {
          name: 'Cartão de Crédito',
          color: '#820AD1',
          values_cents: pts.map((p) => p.credit_card_cents),
        },
        {
          name: 'Gastos Variáveis',
          color: '#B45309',
          values_cents: pts.map((p) => p.variable_cents),
        },
        {
          name: 'Aporte em Investimentos',
          color: '#157A4B',
          values_cents: pts.map((p) => p.recommended_investment_cents),
        },
      ],
    },
    { chart_type: 'bar', show_legend: true, palette: 'default' },
  )
})

const sixMonthCumulativeInvestment = computed(() => {
  const pts = props.overview.forecast_months
  return pts.length ? pts[pts.length - 1].cumulative_investment_cents : 0
})
</script>

<template>
  <div class="space-y-4 sm:space-y-5">
    <div class="grid gap-4 sm:gap-5 lg:grid-cols-12">
      <section class="surface-card flex min-w-0 flex-col justify-between rounded-2xl p-4 sm:p-5 lg:col-span-5">
        <div>
          <p class="text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            Alocação recomendada no recebimento ({{ overview.billing_month }})
          </p>
          <div class="mt-3 flex flex-wrap items-baseline justify-between gap-4 border-b border-[#ECEDF1] pb-4">
            <div>
              <span class="text-xs font-medium text-[#596070]">Manter guardado p/ contas</span>
              <p class="font-mono-num mt-0.5 text-xl font-bold text-[#12151C] sm:text-2xl">
                {{ formatCentsToBRL(overview.recommended_reserve_to_hold_cents) }}
              </p>
            </div>
            <div class="sm:text-right">
              <span class="text-xs font-medium text-[#596070]">Livre para investir</span>
              <p class="font-mono-num mt-0.5 text-xl font-bold text-[#157A4B] sm:text-2xl">
                {{ formatCentsToBRL(overview.recommended_investment_cents) }}
              </p>
            </div>
          </div>

          <dl class="mt-4 space-y-2.5 text-xs">
            <div class="flex items-center justify-between">
              <dt class="flex items-center gap-2 text-[#596070]">
                <span class="h-2.5 w-2.5 rounded-sm bg-[#0284C7]" />
                Contas fixas (Boleto / Débito)
              </dt>
              <dd class="font-mono-num font-semibold text-[#12151C]">
                {{ formatCentsToBRL(overview.boleto_fixed_remaining_cents) }}
                <span
                  v-if="overview.boleto_fixed_remaining_cents !== overview.boleto_fixed_total_cents"
                  class="text-[11px] font-normal text-[#7B8292]"
                >
                  / {{ formatCentsToBRL(overview.boleto_fixed_total_cents) }}
                </span>
              </dd>
            </div>

            <div class="flex items-center justify-between">
              <dt class="flex items-center gap-2 text-[#596070]">
                <span class="h-2.5 w-2.5 rounded-sm bg-[#820AD1]" />
                Reserva para Cartão de Crédito
              </dt>
              <dd class="font-mono-num font-semibold text-[#6D28D9]">
                {{ formatCentsToBRL(overview.credit_card_remaining_cents) }}
                <span
                  v-if="overview.credit_card_remaining_cents !== overview.credit_card_total_cents"
                  class="text-[11px] font-normal text-[#7B8292]"
                >
                  / {{ formatCentsToBRL(overview.credit_card_total_cents) }}
                </span>
              </dd>
            </div>

            <div class="flex items-center justify-between">
              <dt class="flex items-center gap-2 text-[#596070]">
                <span class="h-2.5 w-2.5 rounded-sm bg-[#B45309]" />
                Gastos variáveis previstos
              </dt>
              <dd class="font-mono-num font-semibold text-[#12151C]">
                {{ formatCentsToBRL(overview.variable_remaining_cents) }}
              </dd>
            </div>

            <div
              v-if="overview.safety_buffer_cents > 0"
              class="flex items-center justify-between"
            >
              <dt class="flex items-center gap-2 text-[#596070]">
                <span class="h-2.5 w-2.5 rounded-sm bg-[#475569]" />
                Margem mínima em conta
              </dt>
              <dd class="font-mono-num font-semibold text-[#12151C]">
                {{ formatCentsToBRL(overview.safety_buffer_cents) }}
              </dd>
            </div>
          </dl>
        </div>

        <div class="mt-4 flex items-center justify-between border-t border-[#ECEDF1] pt-3 text-xs">
          <span class="text-[#596070]">Entradas previstas no ciclo</span>
          <span class="font-mono-num font-bold text-[#1C3294]">
            {{ formatCentsToBRL(overview.total_projected_inflow_cents) }}
          </span>
        </div>
      </section>

      <section class="surface-card min-w-0 rounded-2xl p-4 sm:p-5 lg:col-span-7">
        <div class="flex items-center justify-between border-b border-[#ECEDF1] pb-3">
          <div>
            <h3 class="text-sm font-bold text-[#12151C]">
              Distribuição do salário com cores por gasto
            </h3>
            <p class="text-xs text-[#596070]">
              Cada gasto e cartão aparece com a cor escolhida por você
            </p>
          </div>
        </div>
        <div class="mt-3 h-72">
          <EChartCanvas v-if="allocationOption" :option="allocationOption" />
          <div
            v-else
            class="flex h-full items-center text-sm text-[#596070]"
          >
            Configure o salário ou gastos mensais para visualizar a distribuição.
          </div>
        </div>
      </section>
    </div>

    <section class="surface-card min-w-0 rounded-2xl p-4 sm:p-5">
      <div class="flex flex-col gap-2.5 border-b border-[#ECEDF1] pb-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="min-w-0">
          <h3 class="break-words text-sm font-bold text-[#12151C]">
            Previsão de gastos (fixo, cartão e variável) e capacidade de investimentos (6 meses)
          </h3>
          <p class="text-xs text-[#596070]">
            Cruza salário, faturamentos externos cadastrados e compromissos mensais por modalidade
          </p>
        </div>
        <div class="shrink-0 sm:text-right">
          <span class="block text-[11px] font-medium uppercase tracking-wider text-[#596070]">
            Acumulado projetado em 6 meses
          </span>
          <span class="font-mono-num text-base font-bold text-[#157A4B]">
            {{ formatCentsToBRL(sixMonthCumulativeInvestment) }}
          </span>
        </div>
      </div>

      <div class="mt-3 h-64">
        <EChartCanvas v-if="forecastOption" :option="forecastOption" />
      </div>

      <div v-if="overview.forecast_months.length" class="mt-4 divide-y divide-[#ECEDF1] border-t border-[#ECEDF1] pt-3 sm:hidden">
        <div v-for="pt in overview.forecast_months" :key="`mob-fc-${pt.month}`" class="space-y-1.5 py-2.5 text-xs">
          <div class="flex items-center justify-between">
            <span class="font-mono-num font-bold text-[#12151C]">{{ pt.month }}</span>
            <span class="font-mono-num font-bold text-[#157A4B]">
              Aporte: {{ formatCentsToBRL(pt.recommended_investment_cents) }}
            </span>
          </div>
          <div class="grid grid-cols-2 gap-x-3 gap-y-1 text-[11px] text-[#596070]">
            <div class="flex justify-between">
              <span>Entradas:</span>
              <span class="font-mono-num text-[#12151C]">{{ formatCentsToBRL(pt.salary_cents + pt.external_revenues_cents) }}</span>
            </div>
            <div class="flex justify-between">
              <span>Fixos:</span>
              <span class="font-mono-num text-[#12151C]">{{ formatCentsToBRL(pt.boleto_fixed_cents) }}</span>
            </div>
            <div class="flex justify-between">
              <span>Cartão:</span>
              <span class="font-mono-num text-[#6D28D9]">{{ formatCentsToBRL(pt.credit_card_cents) }}</span>
            </div>
            <div class="flex justify-between">
              <span>Acumulado:</span>
              <span class="font-mono-num font-semibold text-[#1C3294]">{{ formatCentsToBRL(pt.cumulative_investment_cents) }}</span>
            </div>
          </div>
        </div>
      </div>

      <div v-if="overview.forecast_months.length" class="mt-4 hidden overflow-x-auto border-t border-[#ECEDF1] pt-3 sm:block">
        <table class="min-w-full divide-y divide-[#ECEDF1] text-left text-xs">
          <thead class="font-semibold uppercase tracking-wider text-[#596070]">
            <tr>
              <th class="py-2 pr-3">Mês</th>
              <th class="py-2 pr-3 text-right">Entradas</th>
              <th class="py-2 pr-3 text-right text-[#0284C7]">Fixos Boleto</th>
              <th class="py-2 pr-3 text-right text-[#820AD1]">Cartão Crédito</th>
              <th class="py-2 pr-3 text-right text-[#B45309]">Variáveis</th>
              <th class="py-2 pr-3 text-right text-[#157A4B]">Aporte Previsto</th>
              <th class="py-2 text-right">Acumulado</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[#ECEDF1]">
            <tr v-for="pt in overview.forecast_months" :key="pt.month" class="hover:bg-[#FAFBFD]">
              <td class="font-mono-num py-2 pr-3 font-medium text-[#12151C]">{{ pt.month }}</td>
              <td class="font-mono-num py-2 pr-3 text-right text-[#12151C]">
                {{ formatCentsToBRL(pt.salary_cents + pt.external_revenues_cents) }}
              </td>
              <td class="font-mono-num py-2 pr-3 text-right text-[#12151C]">
                {{ formatCentsToBRL(pt.boleto_fixed_cents) }}
              </td>
              <td class="font-mono-num py-2 pr-3 text-right font-medium text-[#6D28D9]">
                {{ formatCentsToBRL(pt.credit_card_cents) }}
              </td>
              <td class="font-mono-num py-2 pr-3 text-right text-[#12151C]">
                {{ formatCentsToBRL(pt.variable_cents) }}
              </td>
              <td class="font-mono-num py-2 pr-3 text-right font-semibold text-[#157A4B]">
                {{ formatCentsToBRL(pt.recommended_investment_cents) }}
              </td>
              <td class="font-mono-num py-2 text-right font-semibold text-[#1C3294]">
                {{ formatCentsToBRL(pt.cumulative_investment_cents) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>
