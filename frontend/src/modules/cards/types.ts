import type { OwnershipType } from '@/modules/finance/types'

export type CardPurchaseAmountMode = 'total' | 'installment'
export type StatementStatus = 'paid' | 'closed_unpaid' | 'open' | 'future'

export interface CreditCard {
  id: number
  name: string
  ownership_type: OwnershipType
  color: string
  limit_cents: number
  closing_day: number
  due_day: number
  default_account_id: number | null
  default_account_name: string | null
  is_archived: boolean
  notes: string | null
  current_statement_month: string
  current_statement_cents: number
  closed_unpaid_cents: number
  future_installments_cents: number
  used_limit_cents: number
  available_limit_cents: number
  created_at: string
  updated_at: string
}

export interface CreditCardPayload {
  name: string
  ownership_type: OwnershipType
  color: string
  limit_cents: number
  closing_day: number
  due_day: number
  default_account_id: number | null
  is_archived?: boolean
  notes?: string | null
}

export interface CardEntry {
  id: number
  credit_card_id: number
  credit_card_name: string
  credit_card_color: string
  category_id: number | null
  category_name: string | null
  category_color: string | null
  commitment_id: number | null
  description: string
  total_purchase_cents: number
  installment_amount_cents: number
  installment_number: number
  installment_total: number
  installment_group_id: string
  purchased_on: string
  statement_month: string
  statement_is_paid: boolean
  notes: string | null
  created_at: string
  updated_at: string
}

export interface CardEntryCreatePayload {
  description: string
  category_id: number
  amount_mode: CardPurchaseAmountMode
  amount_cents: number
  installment_total: number
  purchased_on: string
  statement_month?: string | null
  notes?: string | null
}

export interface CardStatementCycle {
  statement_month: string
  closing_on: string
  due_on: string
  total_cents: number
  installments_cents: number
  single_purchases_cents: number
  status: StatementStatus
  paid_amount_cents: number
  paid_on: string | null
  payment_transaction_id: number | null
  payment_account_id: number | null
  payment_account_name: string | null
}

export interface CardStatementsOverview {
  card: CreditCard
  selected_month: string
  cycles: CardStatementCycle[]
  selected_cycle: CardStatementCycle
  entries: CardEntry[]
}

export interface PayCardStatementPayload {
  account_id: number | null
  paid_on?: string | null
  amount_cents?: number | null
  category_id?: number | null
  notes?: string | null
}
