import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { openHome, serveHome } from '@/pages/home/test-utils'
import { addDays, formatDate } from '@/shared/lib/format'
import type { DaySnapshot, Mood } from '@/shared/types/api'

type HistoryDay = DaySnapshot['history'][number]

/** Today's mood, and moods for earlier days counted back from today (1 = yesterday). */
function serve(today: Mood | null, earlier: Record<number, Mood> = {}) {
  return serveHome((date) => ({
    mood: today,
    history: Array.from({ length: 7 }, (_, i): HistoryDay => {
      const back = 6 - i
      return {
        date: addDays(date, -back),
        focus_minutes: 0,
        mood: back === 0 ? today : (earlier[back] ?? null),
      }
    }),
  }))
}

const weekday = (date: string) => formatDate(date, 'en-US', { weekday: 'long' })

async function moodCard() {
  const heading = await screen.findByText(/How (are you today|was \w+)\?/)
  return within(heading.closest('[data-slot="card"]') as HTMLElement)
}

afterEach(() => vi.unstubAllGlobals())

test('today’s mood is shown as chosen', async () => {
  serve('okay')
  openHome()
  const card = await moodCard()
  expect(card.getByText('How are you today?')).toBeInTheDocument()
  expect(card.getByRole('radio', { name: 'Okay' })).toHaveAttribute('aria-checked', 'true')
  expect(card.getByRole('radio', { name: 'Good' })).toHaveAttribute('aria-checked', 'false')
})

test('choosing a mood sets it for today', async () => {
  const user = userEvent.setup()
  const api = serve(null)
  openHome()
  const card = await moodCard()
  await user.click(card.getByRole('radio', { name: 'Good' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0].tool).toBe('mood.set')
  expect(api.sent[0].args).toEqual({ value: 'good', date: api.today() })
})

test('a different mood replaces today’s', async () => {
  const user = userEvent.setup()
  const api = serve('low')
  openHome()
  await user.click((await moodCard()).getByRole('radio', { name: 'Rough' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0].args).toEqual({ value: 'rough', date: api.today() })
})

test('picking the chosen mood again clears it', async () => {
  const user = userEvent.setup()
  const api = serve('good')
  openHome()
  await user.click((await moodCard()).getByRole('radio', { name: 'Good' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0]).toMatchObject({ tool: 'mood.clear', args: { date: api.today() } })
})

test('the last seven days read out their moods', async () => {
  const api = serve('good', { 1: 'rough', 3: 'okay' })
  openHome()
  const card = await moodCard()
  const today = api.today()
  const days = card.getAllByRole('button', { name: /: / })
  expect(days).toHaveLength(7)
  expect(days.map((d) => d.getAttribute('aria-label'))).toEqual(
    Array.from({ length: 7 }, (_, i) => {
      const date = addDays(today, i - 6)
      const mood = { 0: 'Good', 1: 'Rough', 3: 'Okay' }[6 - i]
      return `${weekday(date)}: ${mood ?? 'no mood'}`
    }),
  )
  expect(days[6]).toHaveAttribute('aria-pressed', 'true')
})

test('an earlier day can be picked, marked, cleared, and left for today', async () => {
  const user = userEvent.setup()
  const api = serve('good', { 1: 'rough' })
  openHome()
  const card = await moodCard()
  const yesterday = addDays(api.today(), -1)
  const name = weekday(yesterday)

  await user.click(card.getByRole('button', { name: `${name}: Rough` }))
  expect(card.getByText(`How was ${name}?`)).toBeInTheDocument()
  expect(card.getByRole('radio', { name: 'Rough' })).toHaveAttribute('aria-checked', 'true')

  await user.click(card.getByRole('radio', { name: 'Low' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0]).toMatchObject({ tool: 'mood.set', args: { value: 'low', date: yesterday } })

  await user.click(card.getByRole('radio', { name: 'Rough' }))
  await waitFor(() => expect(api.sent).toHaveLength(2))
  expect(api.sent[1]).toMatchObject({ tool: 'mood.clear', args: { date: yesterday } })

  await user.click(card.getByRole('button', { name: 'Back to today' }))
  expect(card.getByText('How are you today?')).toBeInTheDocument()
  expect(card.getByRole('radio', { name: 'Good' })).toHaveAttribute('aria-checked', 'true')
  expect(card.queryByRole('button', { name: 'Back to today' })).not.toBeInTheDocument()
})

test('a day with no mood shows nothing chosen', async () => {
  const user = userEvent.setup()
  const api = serve('good')
  openHome()
  const card = await moodCard()
  const twoAgo = addDays(api.today(), -2)
  await user.click(card.getByRole('button', { name: `${weekday(twoAgo)}: no mood` }))
  for (const mood of ['Rough', 'Low', 'Okay', 'Good']) {
    expect(card.getByRole('radio', { name: mood })).toHaveAttribute('aria-checked', 'false')
  }
  expect(api.sent).toHaveLength(0) // looking at a day changes nothing
})
