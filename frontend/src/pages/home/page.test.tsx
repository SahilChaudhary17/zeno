import { render, screen } from '@testing-library/react'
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

function emptyDay(date: string): DaySnapshot {
  return {
    date,
    blocks: [],
    tomorrow: [],
    tasks: [
      {
        id: 1,
        date,
        title: 'Book flights',
        top_three: true,
        done: false,
        estimate_minutes: null,
        category: null,
      },
    ],
    overdue_tasks: [],
    habits: [],
    water: { value: 3, target: 8 },
    steps: { value: 0, target: 8000 },
    focus: { minutes: 0, sessions: 0, timer: null },
    book: null,
    money: { currency: 'USD', budget_minor: 6000, spent_minor: 1800 },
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
  }
}

afterEach(() => vi.unstubAllGlobals())

test('Home shows the day from the API with live controls', async () => {
  const inbox = { items: [], unread: 0, next_at: null, prefs: {} }
  vi.stubGlobal('fetch', async (path: string) => {
    if (path.endsWith('/notifications')) return Response.json(inbox)
    if (path.endsWith('/voice-config')) {
      return Response.json({ wake_word_enabled: false, keywords: [], pause_ms: 2500 })
    }
    return Response.json(path.endsWith('/me') ? me : emptyDay(path.split('/').pop()!))
  })
  window.history.pushState({}, '', '/')
  render(<App />)

  expect(await screen.findByRole('heading', { name: /Alex\./ })).toBeInTheDocument()
  expect(screen.getByText('$42.00')).toBeInTheDocument()
  expect(screen.getByRole('checkbox', { name: 'Book flights' })).toBeEnabled()
  expect(screen.getByRole('button', { name: 'Close the day' })).toBeEnabled()
})
