import { useState } from 'react'
import { useCountries } from '@/shared/hooks/use-countries'

const DEFAULT_COUNTRY = 'IN'

/** The supported countries, and the one chosen: `initial` (India unless given) until the user
 * picks. */
export function useCountryChoice(initial: string = DEFAULT_COUNTRY) {
  const { countries, error } = useCountries()
  const [choice, setChoice] = useState<string | null>(null)
  const country = choice ?? countries.find((c) => c.code === initial)?.code ?? ''
  const currency = countries.find((c) => c.code === country)?.currency
  return { countries, error, country, currency, choose: setChoice }
}

export type CountryChoice = ReturnType<typeof useCountryChoice>
