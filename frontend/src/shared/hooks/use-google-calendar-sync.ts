import { useEffect } from 'react'
import { useApi } from '@/shared/hooks/use-api'
import { useDay } from '@/shared/hooks/use-day'
import type { GoogleSyncResult } from '@/shared/types/api'

/**
 * Brings in Google Calendar changes when a page that shows events opens. The server decides
 * whether a sync is due, so this is cheap when it isn't, and silent when it fails: the
 * Settings card is where a failed sync shows.
 */
export function useGoogleCalendarSync() {
  const api = useApi()
  const { refresh } = useDay()
  useEffect(() => {
    let stale = false
    api<GoogleSyncResult>('/calendar/google/sync', { method: 'POST', body: { force: false } })
      .then((result) => {
        if (!stale && (result.added || result.updated || result.removed)) refresh()
      })
      .catch(() => {})
    return () => {
      stale = true
    }
  }, [api, refresh])
}
