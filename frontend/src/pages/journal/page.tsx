import { Entries } from '@/pages/journal/components/entries'
import { Garden } from '@/pages/journal/components/garden'
import { Moods } from '@/pages/journal/components/moods'
import { Writer } from '@/pages/journal/components/writer'
import { PageShell } from '@/shared/components/page-shell'
import { useAuth } from '@/shared/hooks/use-auth'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { JournalPage } from '@/shared/types/planner'

const t = strings.journal

export default function JournalPageView() {
  const { user } = useAuth()
  const { data, error, refresh } = usePage<JournalPage>('/pages/journal')
  const locale = user?.locale ?? 'en-US'

  return (
    <PageShell
      scene="journal"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
    >
      {() =>
        data && (
          <div className="grid items-start gap-4 lg:grid-cols-2">
            <Writer data={data} locale={locale} />
            <Entries data={data} locale={locale} />
            <Moods data={data} locale={locale} />
            <Garden data={data} locale={locale} />
          </div>
        )
      }
    </PageShell>
  )
}
