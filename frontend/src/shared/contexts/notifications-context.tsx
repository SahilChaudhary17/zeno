import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useNavigate } from 'react-router'
import { toast } from 'sonner'
import { useApi } from '@/shared/hooks/use-api'
import { useDay } from '@/shared/hooks/use-day'
import { errorMessage } from '@/shared/lib/error-message'
import { NotificationsContext } from '@/shared/lib/notifications-context-object'
import { strings } from '@/shared/lib/strings'
import { systemNotify } from '@/shared/lib/system-notification'
import type { NotificationItem, NotificationKind, NotificationList } from '@/shared/types/api'

const SOONEST_MS = 5_000 // a clock that runs ahead must not ask in a tight loop
const RETRY_MS = 60_000
const JUST_DUE_MS = 2 * 60_000 // on opening the app, only these are worth a toast

/**
 * No stream and no polling: the server says when the next thing is due and the tab sleeps until
 * then. It also asks after a change to the day, and when the tab is looked at again.
 */
export function NotificationsProvider({ children }: { children: ReactNode }) {
  const api = useApi()
  const { version } = useDay()
  const navigate = useNavigate()
  const [list, setList] = useState<NotificationList | null>(null)
  const [attempt, setAttempt] = useState(0)
  const seen = useRef<Set<number> | null>(null)
  const again = useCallback(() => setAttempt((n) => n + 1), [])

  const markRead = useCallback(
    (id: number) => {
      api(`/notifications/${id}/read`, { method: 'POST' }).then(again, () => {})
    },
    [api, again],
  )

  const announce = useCallback(
    (next: NotificationList) => {
      const hidden = document.visibilityState !== 'visible'
      const first = !seen.current
      const known = seen.current ?? new Set<number>()
      for (const item of [...next.items].reverse()) {
        if (known.has(item.id)) continue
        if (item.read || (first && Date.now() - Date.parse(item.due_at) > JUST_DUE_MS)) {
          known.add(item.id)
          continue
        }
        const open = (target: NotificationItem) => {
          markRead(target.id)
          void navigate(target.link)
        }
        if (hidden) {
          // Without permission it stays unseen, and is toasted when the tab is looked at.
          if (systemNotify(item.id, item.title, item.body, () => open(item))) known.add(item.id)
          continue
        }
        known.add(item.id)
        toast(item.title, {
          id: `notification-${item.id}`,
          description: item.body,
          duration: 12_000,
          action: { label: strings.notifications.view, onClick: () => open(item) },
        })
      }
      // A hidden first look that showed nothing must still count as the first one on return.
      if (!hidden || known.size) seen.current = known
    },
    [markRead, navigate],
  )

  useEffect(() => {
    let stale = false
    let timer: number | undefined
    const wait = (ms: number) => {
      timer = window.setTimeout(again, Math.min(Math.max(ms, SOONEST_MS), 2 ** 31 - 1))
    }
    api<NotificationList>('/notifications')
      .then((next) => {
        if (stale) return
        setList(next)
        announce(next)
        if (next.next_at) wait(Date.parse(next.next_at) - Date.now() + 500)
      })
      .catch(() => {
        if (!stale) wait(RETRY_MS)
      })
    return () => {
      stale = true
      window.clearTimeout(timer)
    }
  }, [api, announce, again, attempt, version])

  useEffect(() => {
    const look = () => document.visibilityState === 'visible' && again()
    document.addEventListener('visibilitychange', look)
    window.addEventListener('online', again)
    return () => {
      document.removeEventListener('visibilitychange', look)
      window.removeEventListener('online', again)
    }
  }, [again])

  const markAllRead = useCallback(() => {
    api('/notifications/read-all', { method: 'POST' }).then(again, (caught: unknown) =>
      toast.error(errorMessage(caught)),
    )
  }, [api, again])

  const setEnabled = useCallback(
    async (kind: NotificationKind, on: boolean) => {
      try {
        await api('/me/settings', { method: 'PATCH', body: { notification_prefs: { [kind]: on } } })
        again()
      } catch (caught) {
        toast.error(errorMessage(caught))
      }
    },
    [api, again],
  )

  const value = useMemo(
    () => ({ list, markRead, markAllRead, setEnabled }),
    [list, markRead, markAllRead, setEnabled],
  )
  return <NotificationsContext value={value}>{children}</NotificationsContext>
}
