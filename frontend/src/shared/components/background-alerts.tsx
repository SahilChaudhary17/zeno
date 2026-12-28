import { useState } from 'react'
import { Button } from '@/shared/components/ui/button'
import { strings } from '@/shared/lib/strings'
import { canNotify } from '@/shared/lib/system-notification'

const t = strings.notifications.background

/** Asks, from a click, to show pop-ups while Zeno is in a background tab. */
export function BackgroundAlerts() {
  const [permission, setPermission] = useState(() =>
    canNotify() ? Notification.permission : null,
  )
  if (!permission) return null
  return (
    <div className="flex flex-col items-start gap-2 rounded-lg border p-3">
      <p className="text-xs text-muted-foreground">{t[permission]}</p>
      {permission === 'default' && (
        <Button
          variant="outline"
          size="sm"
          onClick={() => void Notification.requestPermission().then(setPermission)}
        >
          {t.allow}
        </Button>
      )}
    </div>
  )
}
