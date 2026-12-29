import { CalendarDays, RefreshCw } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'
import { GoogleButton } from '@/shared/components/google/google-button'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { Field, FieldContent, FieldDescription, FieldLabel } from '@/shared/components/ui/field'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/components/ui/dialog'
import { Label } from '@/shared/components/ui/label'
import { Switch } from '@/shared/components/ui/switch'
import { useApi } from '@/shared/hooks/use-api'
import { useAuth } from '@/shared/hooks/use-auth'
import { useDay } from '@/shared/hooks/use-day'
import { errorMessage } from '@/shared/lib/error-message'
import { relativeTime } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { GoogleCalendarItem, GoogleCalendarStatus, GoogleSyncResult } from '@/shared/types/api'

const t = strings.googleCalendar

/** Google's public holiday calendars: `<language>.<region>#holiday@group.v.calendar.google.com`. */
const HOLIDAY_CALENDAR =
  /^([a-z]{2,3}(?:-[a-z]{2})?)\.[a-z_]+#holiday@group\.v\.calendar\.google\.com$/i

/** What sets apart a calendar whose name another one has too: for Google's holiday calendars
 * their language ("English (India)"), otherwise their address. */
function telling(calendar: GoogleCalendarItem, locale: string): string {
  const tag = HOLIDAY_CALENDAR.exec(calendar.address)?.[1]
  if (tag) {
    try {
      const [canonical] = Intl.getCanonicalLocales(tag)
      return new Intl.DisplayNames(locale, { type: 'language' }).of(canonical) ?? calendar.address
    } catch {
      return calendar.address
    }
  }
  return calendar.address
}

/** Names that more than one calendar has. */
function sharedNames(calendars: GoogleCalendarItem[]): Set<string> {
  const seen = new Set<string>()
  const shared = new Set<string>()
  for (const { name } of calendars) (seen.has(name) ? shared : seen).add(name)
  return shared
}

/** Runs one request at a time; a failure becomes a toast and the page reloads either way. */
function useAction() {
  const api = useApi()
  const { refresh } = useDay()
  const [pending, setPending] = useState(false)
  const run = async <T,>(path: string, init: Parameters<typeof api>[1]): Promise<T | null> => {
    setPending(true)
    try {
      return await api<T>(path, init)
    } catch (caught) {
      toast.error(errorMessage(caught))
      return null
    } finally {
      setPending(false)
      refresh()
    }
  }
  return { pending, run }
}

/** Disconnecting asks each time whether the imported events go too. */
function Disconnect() {
  const { pending, run } = useAction()
  const [open, setOpen] = useState(false)
  const disconnect = async (removeEvents: boolean) => {
    const done = await run('/calendar/google', {
      method: 'DELETE',
      body: { remove_events: removeEvents },
    })
    if (done === null) return
    setOpen(false)
    toast(t.disconnected)
  }
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline">
          {t.disconnect}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t.disconnectTitle}</DialogTitle>
          <DialogDescription>{t.disconnectHint}</DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" disabled={pending} onClick={() => void disconnect(false)}>
            {t.keep}
          </Button>
          <Button variant="destructive" disabled={pending} onClick={() => void disconnect(true)}>
            {t.remove}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export function GoogleCalendarSettings({ status }: { status: GoogleCalendarStatus }) {
  const { user } = useAuth()
  const { pending, run } = useAction()
  const locale = user?.locale ?? 'en-US'

  if (!status.available) {
    return (
      <SectionCard title={t.title} icon={CalendarDays} description={t.hint}>
        <p className="text-sm text-muted-foreground">{t.unavailable}</p>
      </SectionCard>
    )
  }
  if (!status.connected) {
    return (
      <SectionCard title={t.title} icon={CalendarDays} description={t.hint}>
        <GoogleButton intent="calendar" label={t.connect} />
      </SectionCard>
    )
  }

  const syncNow = async () => {
    const result = await run<GoogleSyncResult>('/calendar/google/sync', {
      method: 'POST',
      body: { force: true },
    })
    // Lost access shows in the card itself; another sync running isn't "up to date".
    if (!result || result.skipped === 'reconnect') return
    if (result.skipped === 'running') return toast(t.running)
    const changed = result.added || result.updated || result.removed
    toast(changed ? t.changes(result.added, result.updated, result.removed) : t.upToDate)
  }
  const select = (id: number, selected: boolean) =>
    void run(`/calendar/google/calendars/${id}`, { method: 'PATCH', body: { selected } })
  const reconnect = status.status === 'reconnect'
  const shared = sharedNames(status.calendars)

  return (
    <SectionCard title={t.title} icon={CalendarDays} description={t.hint}>
      <div className="flex flex-col gap-4 text-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-col">
            {status.email && <span className="font-medium">{t.connectedAs(status.email)}</span>}
            <span className="text-muted-foreground">
              {status.last_synced_at
                ? t.lastSynced(relativeTime(status.last_synced_at, new Date(), locale))
                : t.never}
            </span>
          </div>
          {!reconnect && (
            <Button size="sm" variant="outline" disabled={pending} onClick={() => void syncNow()}>
              <RefreshCw className={pending ? 'animate-spin' : undefined} />
              {pending ? t.syncing : t.syncNow}
            </Button>
          )}
        </div>
        {reconnect ? (
          <div className="flex flex-col gap-2" role="alert">
            <p className="text-destructive">{t.reconnectHint}</p>
            <GoogleButton intent="calendar" label={t.reconnect} />
          </div>
        ) : (
          status.failed && (
            <p className="text-destructive" role="alert">
              {t.failed}
            </p>
          )
        )}
        {status.calendars.length > 0 && (
          <fieldset className="flex flex-col gap-2">
            <legend className="mb-2 font-medium">{t.calendars}</legend>
            {status.calendars.map((calendar) => (
              <div key={calendar.id} className="flex items-center gap-2">
                <Checkbox
                  id={`google-calendar-${calendar.id}`}
                  checked={calendar.selected}
                  disabled={pending || reconnect}
                  onCheckedChange={(on) => select(calendar.id, on === true)}
                />
                {calendar.color && (
                  <span
                    aria-hidden="true"
                    className="size-2.5 shrink-0 rounded-full"
                    style={{ backgroundColor: calendar.color }}
                  />
                )}
                <Label htmlFor={`google-calendar-${calendar.id}`} className="min-w-0">
                  <span className="truncate">{calendar.name}</span>
                  {calendar.primary && (
                    <span className="text-xs text-muted-foreground">{t.primary}</span>
                  )}
                  {shared.has(calendar.name) && (
                    <span className="truncate text-xs font-normal text-muted-foreground">
                      {telling(calendar, locale)}
                    </span>
                  )}
                </Label>
              </div>
            ))}
          </fieldset>
        )}
        <Field orientation="horizontal">
          <FieldContent>
            <FieldLabel htmlFor="google-calendar-sort">{t.sort}</FieldLabel>
            <FieldDescription>{t.sortHint}</FieldDescription>
          </FieldContent>
          <Switch
            id="google-calendar-sort"
            checked={status.auto_categorise}
            disabled={pending}
            onCheckedChange={(on) =>
              void run('/calendar/google', { method: 'PATCH', body: { auto_categorise: on } })
            }
          />
        </Field>
        <div className="self-end">
          <Disconnect />
        </div>
      </div>
    </SectionCard>
  )
}
