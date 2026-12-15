import { describe, expect, it } from 'vitest'
import {
  centsToInputValue,
  formatBasisPointsToPercent,
  formatBytes,
  formatCentsToBRL,
  formatDateBR,
  parseBRLInputToCents,
} from '../money'

describe('money utilities', () => {
  it('formats cents to pt-BR currency string', () => {
    expect(formatCentsToBRL(123456).replace(/\u00a0/g, ' ')).toBe('R$ 1.234,56')
    expect(formatCentsToBRL(-5000).replace(/\u00a0/g, ' ')).toBe('-R$ 50,00')
  })

  it('parses Brazilian and dot-decimal inputs safely without float drift', () => {
    expect(parseBRLInputToCents('19,99')).toBe(1999)
    expect(parseBRLInputToCents('1.234,56')).toBe(123456)
    expect(parseBRLInputToCents('R$ 250,5')).toBe(25050)
    expect(parseBRLInputToCents('100.25')).toBe(10025)
    expect(parseBRLInputToCents('1.000')).toBe(100000)
    expect(parseBRLInputToCents('-150,00', false)).toBeNull()
    expect(parseBRLInputToCents('-150,00', true)).toBe(-15000)
    expect(parseBRLInputToCents('10,123')).toBeNull()
  })

  it('converts cents back to editable input string and formats ISO date', () => {
    expect(centsToInputValue(1050)).toBe('10,50')
    expect(centsToInputValue(-2505)).toBe('-25,05')
    expect(formatDateBR('2026-12-07')).toBe('07/12/2026')
    expect(formatBasisPointsToPercent(7750)).toBe('77,5%')
    expect(formatBasisPointsToPercent(1250, true)).toBe('+12,5%')
    expect(formatBytes(2048)).toBe('2.0 KB')
  })
})
