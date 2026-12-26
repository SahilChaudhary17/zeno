import { createContext } from 'react'
import type { DaySnapshot } from '@/shared/types/api'

export interface DayContextValue {
  day: DaySnapshot | null
  error: string | null
  refresh: () => void
}

export const DayContext = createContext<DayContextValue | null>(null)
