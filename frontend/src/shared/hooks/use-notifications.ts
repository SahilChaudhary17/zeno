import { useContext } from 'react'
import { NotificationsContext } from '@/shared/lib/notifications-context-object'

export function useNotifications() {
  const value = useContext(NotificationsContext)
  if (!value) throw new Error('useNotifications needs NotificationsProvider')
  return value
}
