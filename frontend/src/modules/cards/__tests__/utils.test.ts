import { describe, expect, it } from 'vitest'
import {
  formatStatementMonthPT,
  previewInstallmentSummary,
  resolveStatementMonthClient,
} from '../utils'

describe('cards utils', () => {
  it('resolve fatura pelo fechamento estilo Nubank e estilo Caixa', () => {
    expect(resolveStatementMonthClient('2026-12-18', 28, 5)).toBe('2027-01')
    expect(resolveStatementMonthClient('2026-12-28', 28, 5)).toBe('2027-02')
    expect(resolveStatementMonthClient('2026-12-04', 5, 12)).toBe('2026-12')
    expect(resolveStatementMonthClient('2026-12-05', 5, 12)).toBe('2027-01')
  })

  it('calcula prévia de parcelamento por valor total e por valor da parcela', () => {
    expect(previewInstallmentSummary('total', 10_000, 3)).toEqual({
      totalCents: 10_000,
      firstParcelCents: 3_334,
      regularParcelCents: 3_333,
    })

    expect(previewInstallmentSummary('installment', 15_000, 4)).toEqual({
      totalCents: 60_000,
      firstParcelCents: 15_000,
      regularParcelCents: 15_000,
    })
  })

  it('formata competência AAAA-MM em português', () => {
    expect(formatStatementMonthPT('2026-12')).toBe('dez/26')
    expect(formatStatementMonthPT('2027-01')).toBe('jan/27')
  })
})
