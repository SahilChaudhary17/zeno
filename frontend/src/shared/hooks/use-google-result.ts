import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'
import { strings } from '@/shared/lib/strings'

export interface GoogleResult {
  /** What succeeded: `linked` or `confirmed`. */
  ok: string | null
  /** A message for `?google_error=`, or null. */
  error: string | null
}

/** The outcome the server put in the URL after Google, read once, then removed from the
 * address bar so a reload or a shared link doesn't show it again. */
export function useGoogleResult(): GoogleResult {
  const [params, setParams] = useSearchParams()
  const [result] = useState<GoogleResult>(() => {
    const code = params.get('google_error')
    return {
      ok: params.get('google'),
      error: code ? (strings.google.errors[code] ?? strings.google.errors.failed) : null,
    }
  })
  useEffect(() => {
    if (!params.has('google') && !params.has('google_error')) return
    const next = new URLSearchParams(params)
    next.delete('google')
    next.delete('google_error')
    setParams(next, { replace: true })
  }, [params, setParams])
  return result
}
