import { minorDigits } from '@/shared/lib/format'

/** "12.50" typed by the user -> 1250. Returns 0 for anything that isn't a positive amount. */
export function toMinor(value: string, currency: string): number {
  const amount = Number(value)
  return Number.isFinite(amount) && amount > 0
    ? Math.round(amount * 10 ** minorDigits(currency))
    : 0
}

export function clock(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
}
