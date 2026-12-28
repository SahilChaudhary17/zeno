import { Bell, CheckCheck } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { BackgroundAlerts } from '@/shared/components/background-alerts'
import { Button } from '@/shared/components/ui/button'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from '@/shared/components/ui/sheet'
import { useAuth } from '@/shared/hooks/use-auth'
import { useNotifications } from '@/shared/hooks/use-notifications'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { NotificationItem } from '@/shared/types/api'

const t = strings.notifications

export function NotificationBell({ className }: { className?: string }) {
  const { list, markRead, markAllRead } = useNotifications()
  const { user } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const unread = list?.unread ?? 0
  const when = new Intl.DateTimeFormat(user?.locale ?? 'en-US', {
    timeZone: user?.timezone,
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })

  function follow(item: NotificationItem) {
    if (!item.read) markRead(item.id)
    setOpen(false)
    void navigate(item.link)
  }

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className={cn('relative', className)}
          aria-label={unread ? `${t.title}, ${t.unread(unread)}` : t.title}
        >
          <Bell />
          {unread > 0 && (
            <span
              aria-hidden="true"
              className="absolute top-0 right-0 min-w-4 rounded-full bg-primary px-1 text-center text-[9px] leading-4 font-semibold text-primary-foreground tabular-nums"
            >
              {unread > 9 ? '9+' : unread}
            </span>
          )}
        </Button>
      </SheetTrigger>
      <SheetContent>
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <Bell className="size-4" />
            {t.title}
          </SheetTitle>
          <SheetDescription>{t.hint}</SheetDescription>
        </SheetHeader>
        <div className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto px-4 pb-4">
          <BackgroundAlerts />
          {unread > 0 && (
            <Button variant="outline" size="sm" className="self-end" onClick={markAllRead}>
              <CheckCheck />
              {t.readAll}
            </Button>
          )}
          {!list?.items.length && <p className="text-sm text-muted-foreground">{t.empty}</p>}
          <ul className="flex flex-col gap-2">
            {list?.items.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => follow(item)}
                  className={cn(
                    'w-full rounded-lg border p-3 text-left hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none',
                    item.read ? 'text-muted-foreground' : 'border-primary-ink/40 bg-card',
                  )}
                >
                  <span className="flex items-baseline justify-between gap-2">
                    <span className="text-sm font-medium">{item.title}</span>
                    <time dateTime={item.due_at} className="shrink-0 text-xs">
                      {when.format(new Date(item.due_at))}
                    </time>
                  </span>
                  <span className="block text-sm">{item.body}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </SheetContent>
    </Sheet>
  )
}
