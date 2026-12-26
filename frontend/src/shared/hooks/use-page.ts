import { useEffect, useState } from 'react'
import { useApi } from '@/shared/hooks/use-api'
import { useDay } from '@/shared/hooks/use-day'
import { errorMessage } from '@/shared/lib/error-message'

/**
 * A page's read model. Reloads whenever the day does, which every write (button, voice, undo)
 * triggers. The previous data stays on screen while the next loads.
 */
export function usePage<T>(path: string) {
  const api = useApi()
  const { version, refresh } = useDay()
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let stale = false
    api<T>(path)
      .then((loaded) => {
        if (stale) return
        setData(loaded)
        setError(null)
      })
      .catch((caught: unknown) => {
        if (!stale) setError(errorMessage(caught))
      })
    return () => {
      stale = true
    }
  }, [api, path, version])

  return { data, error, refresh }
}
