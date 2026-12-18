import type { OwnershipType } from '@/modules/finance/types'
import { request } from '@/shared/api/client'
import type {
  CardEntry,
  CardEntryCreatePayload,
  CardStatementsOverview,
  CreditCard,
  CreditCardPayload,
  PayCardStatementPayload,
} from './types'

export const cardsApi = {
  list(includeArchived = false, ownershipType?: OwnershipType): Promise<CreditCard[]> {
    const q = new URLSearchParams({ include_archived: String(includeArchived) })
    if (ownershipType) q.set('ownership_type', ownershipType)
    return request<CreditCard[]>(`/cards?${q.toString()}`)
  },

  create(payload: CreditCardPayload): Promise<CreditCard> {
    return request<CreditCard>('/cards', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  update(cardId: number, payload: Partial<CreditCardPayload>): Promise<CreditCard> {
    return request<CreditCard>(`/cards/${cardId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  remove(cardId: number): Promise<void> {
    return request<void>(`/cards/${cardId}`, { method: 'DELETE' })
  },

  getStatements(
    cardId: number,
    selectedMonth?: string | null,
    monthsPast = 2,
    monthsFuture = 10,
  ): Promise<CardStatementsOverview> {
    const q = new URLSearchParams({
      months_past: String(monthsPast),
      months_future: String(monthsFuture),
    })
    if (selectedMonth) q.set('selected_month', selectedMonth)
    return request<CardStatementsOverview>(`/cards/${cardId}/statements?${q.toString()}`)
  },

  createEntry(cardId: number, payload: CardEntryCreatePayload): Promise<CardEntry[]> {
    return request<CardEntry[]>(`/cards/${cardId}/entries`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  deleteEntry(entryId: number, scope: 'single' | 'group' = 'single'): Promise<void> {
    const q = new URLSearchParams({ scope })
    return request<void>(`/cards/entries/${entryId}?${q.toString()}`, { method: 'DELETE' })
  },

  payStatement(
    cardId: number,
    statementMonth: string,
    payload: PayCardStatementPayload,
  ): Promise<CardStatementsOverview> {
    return request<CardStatementsOverview>(`/cards/${cardId}/statements/${statementMonth}/pay`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  unpayStatement(cardId: number, statementMonth: string): Promise<CardStatementsOverview> {
    return request<CardStatementsOverview>(`/cards/${cardId}/statements/${statementMonth}/pay`, {
      method: 'DELETE',
    })
  },
}
