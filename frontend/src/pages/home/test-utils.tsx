import { render } from '@testing-library/react'
import App from '@/app'
import type { DaySnapshot, MeResponse } from '@/shared/types/api'

const me = {
  user: {
    id: 1,
    email: 'alex@example.com',
    role: 'user',
    display_name: 'Alex',
    country: 'US',
    timezone: 'America/New_York',
    locale: 'en-US',
    currency: 'USD',
    telemetry_consent: false,
    onboarded: true,
  },
} as MeResponse

export type Sent = { tool: string; args: Record<string, unknown> }

function snapshot(date: string, extra: Partial<DaySnapshot>): DaySnapshot {
  return {
    date,
    blocks: [],
    tomorrow: [],
    tasks: [],
    overdue_tasks: [],
    habits: [],
    water: { value: 0, target: 8 },
    steps: { value: 0, target: 8000 },
    focus: { minutes: 0, sessions: 0, timer: null },
    book: null,
    money: { currency: 'USD', budget_minor: null, spent_minor: 0 },
    bills: [],
    events: [],
    meetings: [],
    notes: [],
    mood: null,
    gratitude: [],
    closed: false,
    score: 0,
    streak: { current: 0, longest: 0 },
    history: [],
    ...extra,
  }
}

/** Serves the home page for today with `build`'s parts, and records every tool call sent. */
export function serveHome(build: (date: string) => Partial<DaySnapshot> = () => ({})) {
  const sent: Sent[] = []
  let today = ''
  vi.stubGlobal('fetch', async (path: string, init?: RequestInit) => {
    if (path.endsWith('/notifications')) {
      return Response.json({ items: [], unread: 0, next_at: null, prefs: {} })
    }
    if (path.endsWith('/voice-config')) {
      return Response.json({ wake_word_enabled: false, keywords: [], pause_ms: 2500 })
    }
    if (path.endsWith('/tools/execute')) {
      sent.push(JSON.parse(String(init?.body)) as Sent)
      return Response.json({
        request_id: 'r',
        outcome: 'executed',
        reply_text: 'Done.',
        executed: [{ execution_id: '1', tool: 'x', summary: 'Done' }],
        rejected: [],
        batch_id: 'b1',
      })
    }
    if (path.endsWith('/me')) return Response.json(me)
    today = path.split('/').pop()!
    return Response.json(snapshot(today, build(today)))
  })
  return { sent, today: () => today }
}

export function openHome() {
  window.history.pushState({}, '', '/')
  render(<App />)
}
