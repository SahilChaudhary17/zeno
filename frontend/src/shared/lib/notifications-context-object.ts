import { createContext } from 'react'
import type { NotificationKind, NotificationList } from '@/shared/types/api'

export interface NotificationsValue {
  list: NotificationList | null
  markRead: (id: number) => void
  markAllRead: () => void
  setEnabled: (kind: NotificationKind, on: boolean) => Promise<void>
}

export const NotificationsContext = createContext<NotificationsValue | null>(null)
