const SHORT_MONTHS_PT = [
  'jan',
  'fev',
  'mar',
  'abr',
  'mai',
  'jun',
  'jul',
  'ago',
  'set',
  'out',
  'nov',
  'dez',
]

export function formatStatementMonthPT(ym: string): string {
  const match = /^(\d{4})-(\d{2})$/.exec(ym)
  if (!match) return ym
  const monthIdx = Number(match[2]) - 1
  if (monthIdx < 0 || monthIdx > 11) return ym
  return `${SHORT_MONTHS_PT[monthIdx]}/${match[1].slice(2)}`
}

function addMonthsYM(year: number, month: number, delta: number): [number, number] {
  const total = year * 12 + (month - 1) + delta
  return [Math.floor(total / 12), (total % 12) + 1]
}

function daysInMonth(year: number, month: number): number {
  return new Date(year, month, 0).getDate()
}

export function resolveStatementMonthClient(
  purchasedOnISO: string,
  closingDay: number,
  dueDay: number,
): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(purchasedOnISO)
  if (!match) return new Date().toISOString().slice(0, 7)
  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])

  const effectiveClosing = Math.min(closingDay, daysInMonth(year, month))
  const [closingYear, closingMonth] =
    day < effectiveClosing ? [year, month] : addMonthsYM(year, month, 1)

  const [dueYear, dueMonth] =
    closingDay > dueDay
      ? addMonthsYM(closingYear, closingMonth, 1)
      : [closingYear, closingMonth]

  return `${String(dueYear).padStart(4, '0')}-${String(dueMonth).padStart(2, '0')}`
}

export function previewInstallmentSummary(
  mode: 'total' | 'installment',
  amountCents: number,
  installmentTotal: number,
): { totalCents: number; firstParcelCents: number; regularParcelCents: number } {
  const count = Math.max(1, installmentTotal)
  if (mode === 'installment') {
    return {
      totalCents: amountCents * count,
      firstParcelCents: amountCents,
      regularParcelCents: amountCents,
    }
  }
  const base = Math.floor(amountCents / count)
  const remainder = amountCents % count
  return {
    totalCents: amountCents,
    firstParcelCents: remainder > 0 ? base + 1 : base,
    regularParcelCents: base,
  }
}
