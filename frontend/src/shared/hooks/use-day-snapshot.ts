import { useCallback, useEffect, useState } from 'react'
import { useApi } from '@/shared/hooks/use-api'
import { errorMessage } from '@/shared/lib/error-message'
import type { DaySnapshot } from '@/shared/types/api'

/** Loads one day. Keeps the previous day on screen while the next one loads. */
export function useDaySnapshot(date: string) {
  const api = useApi()
  const [day, setDay] = useState<DaySnapshot | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let stale = false
    api<DaySnapshot>(`/day/${date}`)
      .then((loaded) => {
        if (stale) return
        setDay(loaded)
        setError(null)
      })
      .catch((caught: unknown) => {
        if (!stale) setError(errorMessage(caught))
      })
    return () => {
      stale = true
    }
  }, [api, date, attempt])

  const refresh = useCallback(() => setAttempt((n) => n + 1), [])
  return { day, error, refresh, version: attempt }
}
