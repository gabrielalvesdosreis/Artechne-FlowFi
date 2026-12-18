export type AccountType = 'checking' | 'cash' | 'savings' | 'investment'
export type OwnershipType = 'pf' | 'pj'
export type CategoryKind = 'income' | 'expense'
export type TransactionType = 'income' | 'expense' | 'transfer'
export type EntryType = 'income' | 'expense'
export type TransactionDirection = 'in' | 'out'
export type TransactionStatus = 'settled' | 'pending'

export interface Account {
  id: number
  name: string
  type: AccountType
  ownership_type: OwnershipType
  initial_balance_cents: number
  current_balance_cents: number
  projected_balance_cents: number
  currency: string
  color: string
  is_archived: boolean
  created_at: string
  updated_at: string
}

export interface AccountCreatePayload {
  name: string
  type: AccountType
  ownership_type: OwnershipType
  initial_balance_cents: number
  currency?: string
  color: string
}

export interface AccountUpdatePayload {
  name?: string
  type?: AccountType
  ownership_type?: OwnershipType
  initial_balance_cents?: number
  color?: string
  is_archived?: boolean
}

export interface Category {
  id: number
  parent_id: number | null
  parent_name: string | null
  name: string
  kind: CategoryKind
  color: string
  icon: string | null
  is_archived: boolean
  created_at: string
  updated_at: string
}

export interface CategoryCreatePayload {
  name: string
  kind: CategoryKind
  parent_id: number | null
  color: string
  icon?: string | null
}

export interface CategoryUpdatePayload {
  name?: string
  parent_id?: number | null
  color?: string
  icon?: string | null
  is_archived?: boolean
}

export interface Transaction {
  id: number
  account_id: number
  account_name: string
  category_id: number | null
  category_name: string | null
  category_color: string | null
  type: TransactionType
  direction: TransactionDirection
  amount_cents: number
  occurred_on: string
  description: string
  notes: string | null
  status: TransactionStatus
  transfer_group_id: string | null
  counterpart_account_id: number | null
  counterpart_account_name: string | null
  created_at: string
  updated_at: string
}

export interface TransactionCreatePayload {
  account_id: number
  category_id: number
  type: EntryType
  amount_cents: number
  occurred_on: string
  description: string
  notes: string | null
  status: TransactionStatus
}

export interface TransactionUpdatePayload {
  account_id?: number
  category_id?: number | null
  type?: EntryType
  amount_cents?: number
  occurred_on?: string
  description?: string
  notes?: string | null
  status?: TransactionStatus
}

export interface TransferCreatePayload {
  source_account_id: number
  destination_account_id: number
  amount_cents: number
  occurred_on: string
  description: string
  notes: string | null
  status: TransactionStatus
}

export interface TransferUpdatePayload {
  source_account_id?: number
  destination_account_id?: number
  amount_cents?: number
  occurred_on?: string
  description?: string
  notes?: string | null
  status?: TransactionStatus
}

export interface TransferRead {
  transfer_group_id: string
  outgoing: Transaction
  incoming: Transaction
}

export interface TransactionFilters {
  date_from?: string
  date_to?: string
  account_id?: number | null
  category_id?: number | null
  type?: TransactionType | null
  status?: TransactionStatus | null
  search?: string
  limit?: number
  offset?: number
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}
