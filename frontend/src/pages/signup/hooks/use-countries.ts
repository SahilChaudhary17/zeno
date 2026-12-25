import { useEffect, useState } from 'react'
import { useApi } from '@/shared/hooks/use-api'
import { errorMessage } from '@/shared/lib/error-message'
import type { Country } from '@/shared/types/api'

export function useCountries() {
  const api = useApi()
  const [countries, setCountries] = useState<(Country & { name: string })[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let stale = false
    const names = new Intl.DisplayNames(['en'], { type: 'region' })
    api<Country[]>('/auth/countries')
      .then((list) => {
        if (stale) return
        const named = list.map((c) => ({ ...c, name: names.of(c.code) ?? c.code }))
        setCountries(named.sort((a, b) => a.name.localeCompare(b.name)))
      })
      .catch((caught: unknown) => {
        if (!stale) setError(errorMessage(caught))
      })
    return () => {
      stale = true
    }
  }, [api])

  return { countries, error }
}
