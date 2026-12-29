import {
  Activity,
  CalendarRange,
  Filter,
  Globe,
  Link2,
  MousePointerClick,
  MessageCircle,
  Undo2,
  TriangleAlert,
  TrendingUp,
  UserPlus,
} from 'lucide-react'
import {
  CohortGrid,
  DataTable,
  Funnel,
  Ranked,
  Tile,
  Tiles,
  Trend,
} from '@/pages/admin/components/parts'
import { SectionCard } from '@/shared/components/section-card'
import { strings } from '@/shared/lib/strings'
import type { Acquisition, Companion, Health, Overview, Product } from '@/shared/types/admin'

const t = strings.admin
const percent = (value: number | null) => (value === null ? '–' : `${value}%`)
const PAIR = 'grid gap-4 lg:grid-cols-2'

export function OverviewSection({ data }: { data: Overview }) {
  return (
    <>
      <Tiles>
        <Tile
          label={t.users}
          value={data.users}
          hint={t.onboardedOf(data.onboarded)}
          trend={data.signups}
        />
        <Tile
          label={t.activeToday}
          value={data.dau}
          hint={t.activeHint(data.wau, data.mau)}
          trend={data.active}
        />
        <Tile label={t.stickiness} value={percent(data.stickiness)} hint={t.stickinessHint} />
        <Tile
          label={t.d1}
          value={percent(data.d1.rate)}
          hint={t.retentionHint(data.d1.retained, data.d1.eligible, percent(data.d7.rate))}
        />
      </Tiles>
      <div className={PAIR}>
        <SectionCard title={t.activePerDay} icon={TrendingUp}>
          <Trend data={data.active} label={t.activeUsers} />
        </SectionCard>
        <SectionCard title={t.signupsPerDay} icon={UserPlus}>
          <Trend data={data.signups} label={t.signups} />
        </SectionCard>
      </div>
      <SectionCard title={t.cohorts} description={t.cohortsHint} icon={CalendarRange}>
        <CohortGrid cohorts={data.cohorts} />
      </SectionCard>
      <SectionCard title={t.countries} icon={Globe}>
        <Ranked data={data.countries} />
      </SectionCard>
    </>
  )
}

export function AcquisitionSection({ data }: { data: Acquisition }) {
  return (
    <>
      <Tiles>
        <Tile
          label={t.visits}
          value={data.visits}
          hint={t.visitsHint}
          trend={data.visits_per_day}
        />
        <Tile label={t.signups} value={data.signups} trend={data.signups_per_day} />
        <Tile label={t.conversion} value={percent(data.conversion)} hint={t.conversionHint} />
      </Tiles>
      <div className={PAIR}>
        <SectionCard title={t.channels} description={t.channelsHint} icon={Filter}>
          <Ranked
            data={data.channels.map((r) => ({
              label: t.channelLine(r.channel ?? '', percent(r.conversion)),
              count: r.visits,
            }))}
          />
        </SectionCard>
        <SectionCard title={t.visitsPerDay} icon={TrendingUp}>
          <Trend data={data.visits_per_day} label={t.visits} />
        </SectionCard>
      </div>
      <SectionCard title={t.campaigns} icon={Link2}>
        <DataTable
          head={[t.source, t.medium, t.campaign, t.visits, t.signups, t.conversion]}
          rows={data.campaigns.map((r) => [
            r.source || '–',
            r.medium || '–',
            r.campaign || '–',
            r.visits,
            r.signups,
            percent(r.conversion),
          ])}
        />
      </SectionCard>
      <SectionCard title={t.touches} description={t.touchesHint} icon={MousePointerClick}>
        <p className="rounded-xl bg-muted p-3 text-sm">{t.touchesExample}</p>
        <DataTable
          head={[t.channel, t.firstAccounts, t.firstActivated, t.lastAccounts, t.lastActivated]}
          rows={data.touches.map((r) => [
            r.channel,
            r.first_accounts,
            r.first_activated,
            r.last_accounts,
            r.last_activated,
          ])}
        />
      </SectionCard>
    </>
  )
}

export function ProductSection({ data }: { data: Product }) {
  return (
    <>
      <SectionCard title={t.funnel} description={t.funnelHint} icon={Filter}>
        <Funnel steps={data.funnel} />
      </SectionCard>
      <div className={PAIR}>
        <SectionCard
          title={t.features}
          description={t.consented(data.consented_accounts)}
          icon={Activity}
        >
          <Ranked data={data.tools} />
        </SectionCard>
        <SectionCard title={t.pagesSeen} icon={MousePointerClick}>
          <Ranked data={data.pages} />
          <h3 className="text-sm font-medium">{t.via}</h3>
          <Ranked data={data.sources} />
        </SectionCard>
      </div>
    </>
  )
}

export function CompanionSection({ data }: { data: Companion }) {
  const named = (rows: Companion['outcomes'], names: Record<string, string>) =>
    rows.map((r) => ({ ...r, label: names[r.label] ?? r.label.replaceAll('_', ' ') }))
  return (
    <>
      <p className="rounded-xl border bg-card p-3 text-sm">{t.companionNote}</p>
      <Tiles>
        <Tile label={t.turns} value={data.turns} trend={data.turns_per_day} />
        <Tile label={t.understood} value={percent(data.understood)} hint={t.understoodHint} />
        <Tile label={t.undoRate} value={percent(data.undo_rate)} hint={t.undoHint(data.actions)} />
        <Tile label={t.refused} value={data.rejected} hint={t.refusedHint} />
      </Tiles>
      <div className={PAIR}>
        <SectionCard title={t.outcomes} icon={MessageCircle}>
          <Ranked data={named(data.outcomes, t.outcomeNames)} />
        </SectionCard>
        <SectionCard title={t.turnsPerDay} icon={TrendingUp}>
          <Trend data={data.turns_per_day} label={t.turns} />
        </SectionCard>
        <SectionCard title={t.actionsDone} icon={Activity}>
          <Ranked data={named(data.tools, {})} />
        </SectionCard>
        <SectionCard title={t.undoneTools} description={t.undoneHint} icon={Undo2}>
          <Ranked data={named(data.undone_tools, {})} />
        </SectionCard>
        <SectionCard title={t.askedFor} icon={Filter}>
          <Ranked data={named(data.intents, t.intentNames)} />
        </SectionCard>
        <SectionCard title={t.refusedWhy} icon={TriangleAlert}>
          <Ranked data={named(data.rejections, {})} />
        </SectionCard>
      </div>
    </>
  )
}

export function HealthSection({ data }: { data: Health }) {
  return (
    <>
      <SectionCard title={t.reports} description={t.reportsHint} icon={MessageCircle}>
        <DataTable
          head={[t.date, t.kind, t.report]}
          rows={data.reports.map((r) => [r.date, t.kinds[r.kind] ?? r.kind, r.message])}
        />
      </SectionCard>
      <Tiles>
        <Tile label={t.calls} value={data.calls} trend={data.per_day} />
        <Tile label={t.failRate} value={percent(data.error_rate)} hint={t.failHint} />
        <Tile label={t.errors} value={data.app_errors} />
      </Tiles>
      <SectionCard title={t.byProduct} description={t.byProductHint} icon={Activity}>
        <DataTable
          head={[t.product, t.model, t.calls, t.errorRate, t.p50, t.p95]}
          rows={data.products.map((p) => [
            p.product,
            p.model,
            p.calls,
            percent(p.error_rate),
            p.p50_ms ?? '–',
            p.p95_ms ?? '–',
          ])}
        />
      </SectionCard>
      <SectionCard title={t.callsPerDay} icon={TrendingUp}>
        <Trend data={data.per_day} label={t.calls} />
      </SectionCard>
      <SectionCard title={t.errors} icon={TriangleAlert}>
        <DataTable
          head={[t.error, t.page, t.count]}
          rows={data.errors.map((e) => [e.message, e.route, e.count])}
        />
      </SectionCard>
    </>
  )
}
