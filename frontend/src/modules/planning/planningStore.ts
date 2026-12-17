import { defineStore } from 'pinia'
import { ref } from 'vue'
import { planningApi } from './api'
import type { ExternalRevenue, MonthlyCommitment, PlanningOverview } from './types'

export const usePlanningStore = defineStore('planning', () => {
  const overview = ref<PlanningOverview | null>(null)
  const commitments = ref<MonthlyCommitment[]>([])
  const revenues = ref<ExternalRevenue[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function refreshAll(billingMonth?: string): Promise<void> {
    loading.value = true
    error.value = null
    try {
      const [ov, coms, revs] = await Promise.all([
        planningApi.getOverview(billingMonth, 6),
        planningApi.listCommitments(true, billingMonth),
        planningApi.listRevenues(),
      ])
      overview.value = ov
      commitments.value = coms
      revenues.value = revs
    } catch (err) {
      error.value =
        err instanceof Error ? err.message : 'Não foi possível carregar o planejamento financeiro.'
    } finally {
      loading.value = false
    }
  }

  return {
    overview,
    commitments,
    revenues,
    loading,
    error,
    refreshAll,
  }
})
