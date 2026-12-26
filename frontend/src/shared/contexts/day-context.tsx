import { useMemo, type ReactNode } from 'react'
import { useDaySnapshot } from '@/shared/hooks/use-day-snapshot'
import { DayContext } from '@/shared/lib/day-context-object'

interface DayProviderProps {
  date: string
  children: ReactNode
}

export function DayProvider({ date, children }: DayProviderProps) {
  const { day, error, refresh, version } = useDaySnapshot(date)
  const value = useMemo(() => ({ day, error, refresh, version }), [day, error, refresh, version])
  return <DayContext value={value}>{children}</DayContext>
}
