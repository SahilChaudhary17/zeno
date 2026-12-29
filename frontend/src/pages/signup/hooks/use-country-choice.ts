import { useState } from 'react'
import { useCountries } from '@/pages/signup/hooks/use-countries'

function browserRegion(): string | undefined {
  return new Intl.Locale(navigator.language).region
}

/** The supported countries, and the one chosen: the browser's region until the user picks. */
export function useCountryChoice() {
  const { countries, error } = useCountries()
  const [choice, setChoice] = useState<string | null>(null)
  const country = choice ?? countries.find((c) => c.code === browserRegion())?.code ?? ''
  const currency = countries.find((c) => c.code === country)?.currency
  return { countries, error, country, currency, choose: setChoice }
}

export type CountryChoice = ReturnType<typeof useCountryChoice>
