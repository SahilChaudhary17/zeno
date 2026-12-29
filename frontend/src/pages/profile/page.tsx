import { About } from '@/pages/profile/components/about'
import { Account } from '@/pages/profile/components/account'
import { PageShell } from '@/shared/components/page-shell'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { MeResponse } from '@/shared/types/api'

const t = strings.profile

export default function ProfilePage() {
  const { data, error, refresh } = usePage<MeResponse>('/me')
  return (
    <PageShell
      scene="home"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
    >
      {() =>
        data && (
          <div className="grid items-start gap-4 lg:grid-cols-2">
            <About user={data.user} />
            <Account demo={data.user.demo} />
          </div>
        )
      }
    </PageShell>
  )
}
