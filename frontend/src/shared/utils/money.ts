const brlFormatterCache = new Map<string, Intl.NumberFormat>()

function getCurrencyFormatter(currency: string): Intl.NumberFormat {
  let formatter = brlFormatterCache.get(currency)
  if (!formatter) {
    formatter = new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency,
    })
    brlFormatterCache.set(currency, formatter)
  }
  return formatter
}

export function formatCentsToBRL(cents: number, currency = 'BRL'): string {
  return getCurrencyFormatter(currency).format(cents / 100)
}

export function centsToInputValue(cents: number): string {
  const abs = Math.abs(cents)
  const integer = Math.floor(abs / 100)
  const fraction = String(abs % 100).padStart(2, '0')
  const prefix = cents < 0 ? '-' : ''
  return `${prefix}${integer},${fraction}`
}

/**
 * Converte texto monetário (ex.: "1.234,56", "123.45", "-50,00") para centavos inteiros
 * sem usar multiplicação em ponto flutuante.
 */
export function parseBRLInputToCents(raw: string, allowNegative = false): number | null {
  const trimmed = raw.trim().replace(/R\$/gi, '').replace(/\s+/g, '')
  if (!trimmed) return null

  const isNegative = trimmed.startsWith('-')
  if (isNegative && !allowNegative) return null

  const unsigned = isNegative ? trimmed.slice(1) : trimmed
  if (!/^[0-9.,]+$/.test(unsigned)) return null

  let normalized = unsigned
  const lastComma = unsigned.lastIndexOf(',')
  const lastDot = unsigned.lastIndexOf('.')

  if (lastComma > -1 && lastDot > -1) {
    if (lastComma > lastDot) {
      normalized = unsigned.replace(/\./g, '').replace(',', '.')
    } else {
      normalized = unsigned.replace(/,/g, '')
    }
  } else if (lastComma > -1) {
    normalized = unsigned.replace(',', '.')
  } else if (lastDot > -1) {
    const parts = unsigned.split('.')
    if (parts.length > 2 || (parts[1] && parts[1].length === 3)) {
      normalized = unsigned.replace(/\./g, '')
    }
  }

  if (!/^\d+(\.\d+)?$/.test(normalized)) return null

  const [intPart = '0', fracPart = ''] = normalized.split('.')
  if (fracPart.length > 2) return null

  const paddedFrac = fracPart.padEnd(2, '0')
  const cents = Number.parseInt(intPart, 10) * 100 + Number.parseInt(paddedFrac, 10)
  if (!Number.isSafeInteger(cents)) return null

  return isNegative ? -cents : cents
}

export function formatBasisPointsToPercent(bps: number, showPlusSign = false): string {
  const pct = bps / 100
  const formatted = new Intl.NumberFormat('pt-BR', {
    minimumFractionDigits: 1,
    maximumFractionDigits: 2,
  }).format(pct)
  const prefix = showPlusSign && bps > 0 ? '+' : ''
  return `${prefix}${formatted}%`
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function formatDateBR(isoDate: string): string {
  const [year, month, day] = isoDate.split('-')
  if (!year || !month || !day) return isoDate
  return `${day}/${month}/${year}`
}

export function todayISODate(): string {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}
