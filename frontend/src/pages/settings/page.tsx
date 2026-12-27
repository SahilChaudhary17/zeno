import { Account } from '@/pages/settings/components/account'
import { Preferences } from '@/pages/settings/components/preferences'
import { PageShell } from '@/shared/components/page-shell'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { MeResponse } from '@/shared/types/api'

const t = strings.settings

export default function SettingsPage() {
  const { data, error, refresh } = usePage<MeResponse>('/me')
  return (
    <PageShell
      scene="settings"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
    >
      {() =>
        data && (
          <div className="grid items-start gap-4 lg:grid-cols-2">
            <Preferences me={data} />
            <Account />
          </div>
        )
      }
    </PageShell>
  )
}
