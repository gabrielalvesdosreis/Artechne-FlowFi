export type PaydayRule = 'fixed_day' | 'business_day' | 'manual'
export type ReserveStrategy = 'surplus' | 'fixed_amount' | 'percent'
export type ExternalRevenueStatus = 'expected' | 'invoiced' | 'received'
export type CommitmentPaymentMethod = 'boleto_debit' | 'credit_card'
export type ExpenseNature = 'fixed' | 'variable'

export interface SalaryProfile {
  id: number
  name: string
  amount_cents: number
  payday_rule: PaydayRule
  payday_value: number | null
  next_payday_on: string | null
  resolved_payday_on: string | null
  target_account_id: number
  target_account_name: string | null
  reserve_strategy: ReserveStrategy
  reserve_value: number
  safety_buffer_cents: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface SalaryProfileUpsertPayload {
  name: string
  amount_cents: number
  payday_rule: PaydayRule
  payday_value: number | null
  next_payday_on: string | null
  target_account_id: number
  reserve_strategy: ReserveStrategy
  reserve_value: number
  safety_buffer_cents: number
  is_active: boolean
}

export interface ExternalRevenue {
  id: number
  description: string
  client_name: string | null
  amount_cents: number
  expected_on: string
  received_on: string | null
  status: ExternalRevenueStatus
  account_id: number
  account_name: string | null
  category_id: number | null
  category_name: string | null
  transaction_id: number | null
  notes: string | null
  created_at: string
  updated_at: string
}

export interface ExternalRevenuePayload {
  description: string
  client_name: string | null
  amount_cents: number
  expected_on: string
  received_on?: string | null
  status: ExternalRevenueStatus
  account_id: number
  category_id: number | null
  notes?: string | null
}

export interface MonthlyCommitment {
  id: number
  description: string
  category_id: number | null
  category_name: string | null
  amount_cents: number
  due_day: number
  payment_method: CommitmentPaymentMethod
  expense_nature: ExpenseNature
  account_id: number | null
  account_name: string | null
  credit_card_id: number | null
  credit_card_name: string | null
  card_label: string | null
  color: string
  is_active: boolean
  notes: string | null
  settled_current_month: boolean
  current_month_tx_id: number | null
  current_month_card_entry_id: number | null
  created_at: string
  updated_at: string
}

export interface MonthlyCommitmentPayload {
  description: string
  category_id: number | null
  amount_cents: number
  due_day: number
  payment_method: CommitmentPaymentMethod
  expense_nature: ExpenseNature
  account_id: number | null
  credit_card_id?: number | null
  card_label: string | null
  color: string
  is_active: boolean
  notes?: string | null
}

export interface AllocationSlice {
  label: string
  group: 'boleto_fixed' | 'credit_card' | 'variable' | 'safety_buffer' | 'investment'
  amount_cents: number
  color: string
  settled_in_month: boolean
}

export interface MonthlyForecastPoint {
  month: string
  salary_cents: number
  external_revenues_cents: number
  boleto_fixed_cents: number
  credit_card_cents: number
  variable_cents: number
  total_expenses_cents: number
  recommended_investment_cents: number
  cumulative_investment_cents: number
}

export interface PlanningOverview {
  billing_month: string
  salary: SalaryProfile | null
  current_balance_cents: number
  expected_salary_cents: number
  expected_external_revenues_cents: number
  total_projected_inflow_cents: number
  boleto_fixed_total_cents: number
  boleto_fixed_remaining_cents: number
  credit_card_total_cents: number
  credit_card_remaining_cents: number
  variable_total_cents: number
  variable_remaining_cents: number
  total_commitments_cents: number
  total_remaining_commitments_cents: number
  safety_buffer_cents: number
  recommended_reserve_to_hold_cents: number
  recommended_investment_cents: number
  allocation_slices: AllocationSlice[]
  forecast_months: MonthlyForecastPoint[]
}
