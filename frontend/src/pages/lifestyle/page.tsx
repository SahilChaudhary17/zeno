import { useState } from 'react'
import { Athlete } from '@/pages/lifestyle/components/athlete'
import { Garden } from '@/pages/lifestyle/components/garden'
import { Student } from '@/pages/lifestyle/components/student'
import { Travel } from '@/pages/lifestyle/components/travel'
import { Yoga } from '@/pages/lifestyle/components/yoga'
import { PageShell } from '@/shared/components/page-shell'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useApi } from '@/shared/hooks/use-api'
import { useAuth } from '@/shared/hooks/use-auth'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { Lifestyle, LifestylePage } from '@/shared/types/planner'

const t = strings.lifestyle

export default function LifestylePageView() {
  const api = useApi()
  const { user } = useAuth()
  const { data, error, refresh } = usePage<LifestylePage>('/pages/lifestyle')
  const [picked, setPicked] = useState<Lifestyle | null>(null)
  const locale = user?.locale ?? 'en-US'
  const choice = picked ?? data?.choice ?? 'yoga'

  const choose = (next: Lifestyle) => {
    setPicked(next)
    // A preference, not content: it goes through settings so it's still here next time.
    void api('/me/settings', { method: 'PATCH', body: { lifestyle: next } }).catch(() => undefined)
  }

  return (
    <PageShell
      scene="lifestyle"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
      actions={
        <ToggleGroup
          type="single"
          variant="outline"
          className="flex-wrap"
          value={choice}
          onValueChange={(v) => v && choose(v as Lifestyle)}
        >
          {Object.entries(t.choices).map(([value, label]) => (
            <ToggleGroupItem key={value} value={value}>
              {label}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      }
    >
      {() =>
        data && (
          <>
            {choice === 'yoga' && <Yoga data={data} locale={locale} />}
            {choice === 'athlete' && <Athlete data={data} locale={locale} />}
            {choice === 'garden' && <Garden data={data} locale={locale} />}
            {choice === 'student' && <Student data={data} locale={locale} />}
            {choice === 'travel' && <Travel data={data} locale={locale} />}
          </>
        )
      }
    </PageShell>
  )
}
