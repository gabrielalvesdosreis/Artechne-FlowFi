import { request } from '@/shared/api/client'
import type {
  ExternalRevenue,
  ExternalRevenuePayload,
  MonthlyCommitment,
  MonthlyCommitmentPayload,
  PlanningOverview,
  SalaryProfile,
  SalaryProfileUpsertPayload,
} from './types'

export const planningApi = {
  getOverview(billingMonth?: string, forecastMonths = 6): Promise<PlanningOverview> {
    const query = new URLSearchParams({ forecast_months: String(forecastMonths) })
    if (billingMonth) query.set('billing_month', billingMonth)
    return request<PlanningOverview>(`/planning/overview?${query.toString()}`)
  },

  getSalary(): Promise<SalaryProfile | null> {
    return request<SalaryProfile | null>('/planning/salary')
  },

  upsertSalary(payload: SalaryProfileUpsertPayload): Promise<SalaryProfile> {
    return request<SalaryProfile>('/planning/salary', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  receiveSalary(payload: {
    received_on?: string | null
    amount_cents?: number | null
    account_id?: number | null
    category_id?: number | null
    description?: string | null
  }): Promise<{ transaction_id: number; amount_cents: number; occurred_on: string }> {
    return request('/planning/salary/receive', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  listRevenues(): Promise<ExternalRevenue[]> {
    return request<ExternalRevenue[]>('/planning/revenues')
  },

  createRevenue(payload: ExternalRevenuePayload): Promise<ExternalRevenue> {
    return request<ExternalRevenue>('/planning/revenues', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  updateRevenue(id: number, payload: Partial<ExternalRevenuePayload>): Promise<ExternalRevenue> {
    return request<ExternalRevenue>(`/planning/revenues/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  receiveRevenue(
    id: number,
    payload: { received_on?: string | null; account_id?: number | null; category_id?: number | null },
  ): Promise<ExternalRevenue> {
    return request<ExternalRevenue>(`/planning/revenues/${id}/receive`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  deleteRevenue(id: number): Promise<void> {
    return request<void>(`/planning/revenues/${id}`, { method: 'DELETE' })
  },

  listCommitments(includeInactive = false, billingMonth?: string): Promise<MonthlyCommitment[]> {
    const query = new URLSearchParams({ include_inactive: String(includeInactive) })
    if (billingMonth) query.set('billing_month', billingMonth)
    return request<MonthlyCommitment[]>(`/planning/commitments?${query.toString()}`)
  },

  createCommitment(payload: MonthlyCommitmentPayload): Promise<MonthlyCommitment> {
    return request<MonthlyCommitment>('/planning/commitments', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  updateCommitment(
    id: number,
    payload: Partial<MonthlyCommitmentPayload>,
  ): Promise<MonthlyCommitment> {
    return request<MonthlyCommitment>(`/planning/commitments/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  settleCommitment(
    id: number,
    payload: {
      billing_month?: string | null
      occurred_on?: string | null
      account_id?: number | null
      amount_cents?: number | null
    },
  ): Promise<MonthlyCommitment> {
    return request<MonthlyCommitment>(`/planning/commitments/${id}/settle`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  deleteCommitment(id: number): Promise<void> {
    return request<void>(`/planning/commitments/${id}`, { method: 'DELETE' })
  },
}
