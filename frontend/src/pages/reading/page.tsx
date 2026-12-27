import { Languages } from 'lucide-react'
import { CurrentBook } from '@/pages/reading/components/current-book'
import { Progress } from '@/pages/reading/components/progress'
import { Shelf } from '@/pages/reading/components/shelf'
import { FlipCards } from '@/shared/components/flip-cards'
import { PageShell } from '@/shared/components/page-shell'
import { SectionCard } from '@/shared/components/section-card'
import { useAuth } from '@/shared/hooks/use-auth'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { ReadingPage } from '@/shared/types/planner'

const t = strings.reading

export default function ReadingPageView() {
  const { user } = useAuth()
  const { data, error, refresh } = usePage<ReadingPage>('/pages/reading')
  const locale = user?.locale ?? 'en-US'

  return (
    <PageShell
      scene="reading"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
    >
      {() =>
        data && (
          <div className="grid items-start gap-4 lg:grid-cols-2">
            <CurrentBook data={data} />
            <Progress data={data} locale={locale} />
            <Shelf data={data} />
            <SectionCard title={t.practice} icon={Languages} description={t.xp(data.xp)}>
              <FlipCards cards={data.cards} target={{ deck: 'language' }} />
            </SectionCard>
          </div>
        )
      }
    </PageShell>
  )
}
