import { useEffect } from 'react'
import { toast } from 'sonner'
import { GoogleCalendarSettings } from '@/pages/settings/components/google-calendar'
import { NotificationSettings } from '@/pages/settings/components/notification-settings'
import { Preferences } from '@/pages/settings/components/preferences'
import { PageShell } from '@/shared/components/page-shell'
import { useGoogleResult } from '@/shared/hooks/use-google-result'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { GoogleCalendarStatus, MeResponse } from '@/shared/types/api'

const t = strings.settings

export default function SettingsPage() {
  const { data, error, refresh } = usePage<MeResponse>('/me')
  const calendar = usePage<GoogleCalendarStatus>('/calendar/google')
  const google = useGoogleResult()

  useEffect(() => {
    if (google.error) toast.error(google.error)
    else if (google.ok === 'calendar') toast(strings.googleCalendar.connected)
  }, [google])

  return (
    <PageShell
      scene="settings"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data && !!calendar.data}
      error={error ?? calendar.error}
      onRetry={refresh}
    >
      {() =>
        data &&
        calendar.data && (
          <>
            <Preferences me={data} />
            <GoogleCalendarSettings status={calendar.data} />
            <NotificationSettings />
          </>
        )
      }
    </PageShell>
  )
}
