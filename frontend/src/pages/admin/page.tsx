import { useEffect, useState } from 'react'
import { Navigate, NavLink, useParams } from 'react-router'
import { LinkBuilder } from '@/pages/admin/components/link-builder'
import {
  AcquisitionSection,
  CompanionSection,
  HealthSection,
  OverviewSection,
  ProductSection,
} from '@/pages/admin/components/sections'
import { PageShell } from '@/shared/components/page-shell'
import { NativeSelect, NativeSelectOption } from '@/shared/components/ui/native-select'
import { Skeleton } from '@/shared/components/ui/skeleton'
import { useApi } from '@/shared/hooks/use-api'
import { useAuth } from '@/shared/hooks/use-auth'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'

const t = strings.admin
const TABS = ['overview', 'acquisition', 'product', 'companion', 'health'] as const
type Tab = (typeof TABS)[number]
const RANGES = [7, 30, 90]
const REFRESH_MS = 30_000

/** One tab's report, reloaded every half minute. */
function useReport(tab: Tab, query: string) {
  const api = useApi()
  const [loaded, setLoaded] = useState<{ tab: Tab; data: unknown } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let stale = false
    const load = () =>
      api(`/admin/${tab}?${query}`)
        .then((data) => {
          if (stale) return
          setLoaded({ tab, data })
          setError(null)
        })
        .catch((caught: unknown) => {
          if (!stale) setError(errorMessage(caught))
        })
    void load()
    const timer = window.setInterval(load, REFRESH_MS)
    return () => {
      stale = true
      window.clearInterval(timer)
    }
  }, [api, tab, query, attempt])

  // Never one tab's data under another's name; a new range keeps the old numbers until it lands.
  const data = loaded?.tab === tab ? loaded.data : null
  return { data, error, retry: () => setAttempt((n) => n + 1) }
}

export default function Admin() {
  const { user } = useAuth()
  const { tab = 'overview' } = useParams()
  const [days, setDays] = useState(30)
  const current = (TABS as readonly string[]).includes(tab) ? (tab as Tab) : 'overview'
  const { data, error, retry } = useReport(current, `days=${days}`)

  if (user?.role !== 'admin') return <Navigate to="/" replace />

  return (
    <PageShell
      scene="review"
      title={t.title}
      subtitle={t.subtitle}
      actions={
        <NativeSelect
          aria-label={t.range}
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
        >
          {RANGES.map((n) => (
            <NativeSelectOption key={n} value={n}>
              {t.lastDays(n)}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      }
      // The tabs stay put while a report loads.
      ready
      error={error}
      onRetry={retry}
    >
      {() => (
        <>
          <nav aria-label={t.title} className="flex flex-wrap gap-1 rounded-2xl border bg-card p-1">
            {TABS.map((name) => (
              <NavLink
                key={name}
                to={name === 'overview' ? '/admin' : `/admin/${name}`}
                end
                className="rounded-xl px-3 py-1.5 text-sm text-muted-foreground hover:bg-accent aria-[current=page]:bg-primary aria-[current=page]:text-primary-foreground"
              >
                {t.tabs[name]}
              </NavLink>
            ))}
          </nav>
          {data === null && !error && <Skeleton className="h-64" />}
          {data !== null && current === 'overview' && <OverviewSection data={data as never} />}
          {data !== null && current === 'acquisition' && (
            <>
              <AcquisitionSection data={data as never} />
              <LinkBuilder />
            </>
          )}
          {data !== null && current === 'product' && <ProductSection data={data as never} />}
          {data !== null && current === 'companion' && <CompanionSection data={data as never} />}
          {data !== null && current === 'health' && <HealthSection data={data as never} />}
        </>
      )}
    </PageShell>
  )
}
