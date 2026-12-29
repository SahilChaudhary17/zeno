import { useEffect, useState } from 'react'
import { useApi } from '@/shared/hooks/use-api'
import type { GooglePending } from '@/shared/types/api'

type PendingState =
  { status: 'loading' } | { status: 'ready'; pending: GooglePending } | { status: 'expired' }

/** The step a Google sign-in in this browser is waiting on, if it is `kind`. */
export function useGooglePending(kind: GooglePending['kind']): PendingState {
  const api = useApi()
  const [state, setState] = useState<PendingState>({ status: 'loading' })
  useEffect(() => {
    let stale = false
    api<GooglePending>('/auth/google/pending')
      .then((pending) => {
        if (!stale)
          setState(pending.kind === kind ? { status: 'ready', pending } : { status: 'expired' })
      })
      .catch(() => {
        if (!stale) setState({ status: 'expired' })
      })
    return () => {
      stale = true
    }
  }, [api, kind])
  return state
}
