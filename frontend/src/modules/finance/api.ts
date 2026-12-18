import { request } from '@/shared/api/client'
import type {
  Account,
  AccountCreatePayload,
  AccountUpdatePayload,
  Category,
  CategoryCreatePayload,
  CategoryKind,
  CategoryUpdatePayload,
  OwnershipType,
  PaginatedResponse,
  Transaction,
  TransactionCreatePayload,
  TransactionFilters,
  TransactionUpdatePayload,
  TransferCreatePayload,
  TransferRead,
  TransferUpdatePayload,
} from './types'

function buildQuery(params: Record<string, string | number | boolean | null | undefined>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, String(value))
    }
  }
  const serialized = search.toString()
  return serialized ? `?${serialized}` : ''
}

export const accountsApi = {
  list(includeArchived = false, ownershipType?: OwnershipType): Promise<Account[]> {
    return request<Account[]>(
      `/accounts${buildQuery({ include_archived: includeArchived, ownership_type: ownershipType })}`,
    )
  },
  create(payload: AccountCreatePayload): Promise<Account> {
    return request<Account>('/accounts', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  update(accountId: number, payload: AccountUpdatePayload): Promise<Account> {
    return request<Account>(`/accounts/${accountId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  remove(accountId: number): Promise<void> {
    return request<void>(`/accounts/${accountId}`, { method: 'DELETE' })
  },
}

export const categoriesApi = {
  list(kind?: CategoryKind, includeArchived = false): Promise<Category[]> {
    return request<Category[]>(
      `/categories${buildQuery({ kind, include_archived: includeArchived })}`,
    )
  },
  create(payload: CategoryCreatePayload): Promise<Category> {
    return request<Category>('/categories', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  update(categoryId: number, payload: CategoryUpdatePayload): Promise<Category> {
    return request<Category>(`/categories/${categoryId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  remove(categoryId: number): Promise<void> {
    return request<void>(`/categories/${categoryId}`, { method: 'DELETE' })
  },
}

export const transactionsApi = {
  list(filters: TransactionFilters = {}): Promise<PaginatedResponse<Transaction>> {
    return request<PaginatedResponse<Transaction>>(
      `/transactions${buildQuery({
        date_from: filters.date_from,
        date_to: filters.date_to,
        account_id: filters.account_id,
        category_id: filters.category_id,
        type: filters.type,
        status: filters.status,
        search: filters.search,
        limit: filters.limit,
        offset: filters.offset,
      })}`,
    )
  },
  create(payload: TransactionCreatePayload): Promise<Transaction> {
    return request<Transaction>('/transactions', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  update(transactionId: number, payload: TransactionUpdatePayload): Promise<Transaction> {
    return request<Transaction>(`/transactions/${transactionId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  remove(transactionId: number): Promise<void> {
    return request<void>(`/transactions/${transactionId}`, { method: 'DELETE' })
  },
  createTransfer(payload: TransferCreatePayload): Promise<TransferRead> {
    return request<TransferRead>('/transactions/transfers', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  updateTransfer(transferGroupId: string, payload: TransferUpdatePayload): Promise<TransferRead> {
    return request<TransferRead>(`/transactions/transfers/${transferGroupId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  removeTransfer(transferGroupId: string): Promise<void> {
    return request<void>(`/transactions/transfers/${transferGroupId}`, { method: 'DELETE' })
  },
}
