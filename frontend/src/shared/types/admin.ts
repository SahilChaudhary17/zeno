/** Mirrors backend/app/services/admin/service.py. */

export interface Count {
  label: string
  count: number
}

export interface DayCount {
  date: string
  count: number
}

export interface Retention {
  eligible: number
  retained: number
  rate: number | null
}

export interface Cohort {
  week: string
  size: number
  weeks: (number | null)[]
}

export interface Overview {
  users: number
  onboarded: number
  new_users: number
  dau: number
  wau: number
  mau: number
  stickiness: number | null
  d1: Retention
  d7: Retention
  signups: DayCount[]
  active: DayCount[]
  cohorts: Cohort[]
  countries: Count[]
}

export interface SourceRow {
  channel?: string
  source?: string
  medium?: string
  campaign?: string
  visits: number
  signups: number
  conversion: number | null
}

export interface TouchRow {
  channel: string
  first_accounts: number
  first_activated: number
  last_accounts: number
  last_activated: number
}

export interface Acquisition {
  visits: number
  signups: number
  conversion: number | null
  visits_per_day: DayCount[]
  signups_per_day: DayCount[]
  channels: SourceRow[]
  campaigns: SourceRow[]
  touches: TouchRow[]
}

export interface Product {
  funnel: Count[]
  consented_accounts: number
  tools: Count[]
  sources: Count[]
  pages: Count[]
}

export interface Companion {
  turns: number
  understood: number | null
  actions: number
  undo_rate: number | null
  rejected: number
  turns_per_day: DayCount[]
  outcomes: Count[]
  intents: Count[]
  tools: Count[]
  undone_tools: Count[]
  rejections: Count[]
}

export interface Health {
  calls: number
  error_rate: number | null
  app_errors: number
  reports: { date: string; kind: string; message: string }[]
  products: {
    product: string
    model: string
    calls: number
    error_rate: number | null
    p50_ms: number | null
    p95_ms: number | null
  }[]
  per_day: DayCount[]
  errors: { message: string; route: string; count: number }[]
}
