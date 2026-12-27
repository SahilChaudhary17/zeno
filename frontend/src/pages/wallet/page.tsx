import { Bills } from '@/pages/wallet/components/bills'
import { Expenses } from '@/pages/wallet/components/expenses'
import { Jars } from '@/pages/wallet/components/jars'
import { MonthSummary } from '@/pages/wallet/components/month-summary'
import { PageShell } from '@/shared/components/page-shell'
import { useAuth } from '@/shared/hooks/use-auth'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { WalletPage } from '@/shared/types/planner'

const t = strings.wallet

export default function WalletPageView() {
  const { user } = useAuth()
  const { data, error, refresh } = usePage<WalletPage>('/pages/wallet')
  const locale = user?.locale ?? 'en-US'

  return (
    <PageShell
      scene="wallet"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
    >
      {() =>
        data && (
          <div className="grid gap-4 lg:grid-cols-2">
            <MonthSummary data={data} locale={locale} />
            <Expenses data={data} locale={locale} />
            <Bills data={data} locale={locale} />
            <Jars data={data} locale={locale} />
          </div>
        )
      }
    </PageShell>
  )
}
