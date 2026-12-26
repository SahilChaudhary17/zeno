import { useContext } from 'react'
import { DayContext } from '@/shared/lib/day-context-object'

export function useDay() {
  const value = useContext(DayContext)
  if (!value) throw new Error('useDay needs a DayProvider')
  return value
}
