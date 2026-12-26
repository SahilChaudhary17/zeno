import { createContext } from 'react'
import type { DaySnapshot } from '@/shared/types/api'

export interface DayContextValue {
  day: DaySnapshot | null
  error: string | null
  refresh: () => void
  /** Bumped by every refresh, so page read models reload with the day. */
  version: number
}

export const DayContext = createContext<DayContextValue | null>(null)
